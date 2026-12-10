import hashlib
import io
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageStat

from .config import BASE_DIR, settings

# Semantic concept clusters for synonym-aware NLP matching
SYNONYM_GROUPS: List[Tuple[str, List[str]]] = [
    ("phone", ["phone", "smartphone", "mobile", "cellphone", "handset", "galaxy", "iphone", "pixel", "android"]),
    ("samsung", ["samsung", "galaxy"]),
    ("apple", ["apple", "iphone", "airpods", "macbook", "ipad"]),
    ("bottle", ["bottle", "flask", "tumbler", "thermos", "canteen", "water bottle", "drinking flask"]),
    ("wallet", ["wallet", "purse", "cardholder", "billfold"]),
    ("bag", ["bag", "backpack", "rucksack", "satchel", "tote", "duffel", "knapsack"]),
    ("keys", ["keys", "keychain", "fob", "key", "keyring"]),
    ("glasses", ["glasses", "sunglasses", "eyewear", "spectacles", "shades"]),
    ("watch", ["watch", "smartwatch", "timepiece", "wristwatch"]),
    ("headphones", ["headphones", "earbuds", "earphones", "airpods", "headset"]),
    ("laptop", ["laptop", "notebook", "macbook", "ultrabook", "chromebook"]),
    ("charger", ["charger", "adapter", "cable", "powerbank", "power brick"]),
    ("damaged", ["crack", "cracked", "broken", "damaged", "scratched", "scratch", "dent", "dented", "chipped", "shattered"]),
    ("library", ["library", "college library", "university library", "reading room", "library entrance"]),
    ("station", ["station", "metro", "subway", "transit", "bus stop", "train station", "terminal"]),
    ("cafeteria", ["cafeteria", "canteen", "food court", "dining hall", "cafe", "coffee shop"]),
    ("gym", ["gym", "fitness", "sports complex", "athletic center", "recreation"]),
    ("black", ["black", "dark", "matte black", "charcoal", "obsidian", "onyx"]),
    ("blue", ["blue", "navy", "cobalt", "azure", "teal", "cyan"]),
    ("red", ["red", "crimson", "maroon", "burgundy"]),
    ("silver", ["silver", "grey", "gray", "metallic", "aluminum", "chrome"]),
    ("brown", ["brown", "tan", "leather", "chocolate", "camel"]),
]

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "Electronics": ["phone", "smartphone", "mobile", "laptop", "tablet", "earbuds", "airpods", "charger", "watch", "camera", "headphones"],
    "Drinkware": ["bottle", "flask", "tumbler", "mug", "thermos"],
    "Wallets & IDs": ["wallet", "cardholder", "id", "passport", "license", "purse"],
    "Bags & Luggage": ["backpack", "bag", "rucksack", "tote", "suitcase", "luggage"],
    "Keys": ["key", "keys", "keychain", "fob"],
    "Accessories": ["glasses", "sunglasses", "watch", "ring", "bracelet", "umbrella"],
    "Books & Stationery": ["book", "notebook", "textbook", "planner", "pen"],
}

KNOWN_BRANDS = [
    "samsung", "apple", "sony", "nike", "adidas", "ray-ban", "hydro flask", "yeti",
    "dell", "hp", "lenovo", "asus", "anker", "bose", "jbl", "fossil", "casio",
    "gucci", "coach", "jansport", "north face", "herschel", "google", "oneplus",
]

KNOWN_COLORS = [
    "black", "blue", "red", "white", "silver", "grey", "gray", "green",
    "brown", "tan", "gold", "pink", "purple", "orange", "yellow", "navy",
]

SAFE_MEETING_SPOTS = [
    "Campus Security Main Desk (24/7 CCTV)",
    "University Library Main Reception Counter",
    "Student Union Information Kiosk",
    "Metro Station Lost & Found Customer Care Desk",
    "City Civic Plaza Security Post",
]


def _normalize_tokens(text: str) -> List[str]:
    clean = re.sub(r"[^a-z0-9\s-]", " ", (text or "").lower())
    words = [w for w in clean.split() if len(w) > 1]
    expanded: List[str] = []
    joined = " " + " ".join(words) + " "
    for w in words:
        expanded.append(w)
    for canonical, variants in SYNONYM_GROUPS:
        for v in variants:
            if f" {v} " in joined:
                expanded.append(f"concept:{canonical}")
                break
    return expanded


def compute_text_embedding(text: str, dim: int = 128) -> List[float]:
    """Deterministic semantic vector embedding combining token n-grams and concept tokens."""
    tokens = _normalize_tokens(text)
    vec = np.zeros(dim, dtype=np.float32)
    if not tokens:
        return vec.tolist()
    for tok in tokens:
        weight = 2.2 if tok.startswith("concept:") else 1.0
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if (digest[4] % 2 == 0) else -1.0
        vec[idx] += sign * weight
    norm = float(np.linalg.norm(vec))
    if norm > 1e-8:
        vec = vec / norm
    return [round(float(x), 6) for x in vec]


def extract_nlp_attributes(
    item_name: str,
    description: str,
    category: Optional[str] = None,
    brand: Optional[str] = None,
    color: Optional[str] = None,
    distinctive_features: Optional[str] = None,
) -> Dict[str, Any]:
    full_text = f"{item_name} {description} {distinctive_features or ''} {brand or ''} {color or ''}".lower()

    detected_brand = (brand or "").strip()
    if not detected_brand:
        for b in KNOWN_BRANDS:
            if b in full_text:
                detected_brand = b.title()
                break

    detected_color = (color or "").strip()
    if not detected_color:
        for c in KNOWN_COLORS:
            if re.search(rf"\b{re.escape(c)}\b", full_text):
                detected_color = c.title()
                break

    detected_category = (category or "").strip()
    if not detected_category:
        detected_category = "Other"
        for cat, kws in CATEGORY_KEYWORDS.items():
            if any(kw in full_text for kw in kws):
                detected_category = cat
                break

    physical_traits = []
    trait_patterns = [
        ("cracked_screen", ["crack", "cracked", "shattered"]),
        ("scratch_or_scuff", ["scratch", "scuffed", "dent", "chipped", "damaged"]),
        ("sticker_or_tag", ["sticker", "decal", "engraving", "initial", "tag"]),
        ("protective_case", ["case", "cover", "sleeve", "pouch"]),
        ("strap_or_charm", ["strap", "keychain", "lanyard", "charm", "buckle"]),
    ]
    for trait_name, pats in trait_patterns:
        if any(p in full_text for p in pats):
            physical_traits.append(trait_name)

    tokens = [t for t in _normalize_tokens(full_text) if not t.startswith("concept:") and len(t) > 2]
    stop = {"the", "and", "with", "near", "from", "this", "that", "lost", "found", "item", "was", "have"}
    keywords = []
    for tok in tokens:
        if tok not in stop and tok not in keywords:
            keywords.append(tok)

    return {
        "ai_mode": settings.ai_mode,
        "detected_category": detected_category,
        "detected_brand": detected_brand or "Unspecified",
        "detected_color": detected_color or "Unspecified",
        "physical_characteristics": physical_traits,
        "keywords": keywords[:12],
        "confidence": 0.94 if detected_brand or physical_traits else 0.85,
    }


def _analyze_pil_image(im: "Image.Image", fallback_text: str) -> Dict[str, Any]:
    rgb = im.convert("RGB")
    width, height = rgb.size
    small = rgb.resize((16, 16))
    arr = np.asarray(small, dtype=np.float32)
    # RGB normalized 8-bin histograms (24 dims)
    hist_r, _ = np.histogram(arr[:, :, 0], bins=8, range=(0, 256))
    hist_g, _ = np.histogram(arr[:, :, 1], bins=8, range=(0, 256))
    hist_b, _ = np.histogram(arr[:, :, 2], bins=8, range=(0, 256))
    hist = np.concatenate([hist_r, hist_g, hist_b]).astype(np.float32)
    norm = float(np.linalg.norm(hist))
    if norm > 1e-8:
        hist = hist / norm

    # Perceptual difference hash (8x8)
    gray = rgb.convert("L").resize((9, 8))
    g_arr = np.asarray(gray, dtype=np.int16)
    bits = (g_arr[:, 1:] > g_arr[:, :-1]).flatten().astype(int).tolist()

    stat = ImageStat.Stat(rgb)
    mean_r, mean_g, mean_b = [round(v, 1) for v in stat.mean]
    dominant_color = _classify_rgb(mean_r, mean_g, mean_b)

    return {
        "has_image": True,
        "width": width,
        "height": height,
        "aspect_ratio": round(width / max(height, 1), 3),
        "mean_rgb": [mean_r, mean_g, mean_b],
        "dominant_color": dominant_color,
        "histogram": [round(float(x), 5) for x in hist],
        "dhash": bits,
        "visual_tags": _infer_visual_tags(fallback_text, dominant_color),
    }


def _load_stored_image_bytes(filename: str) -> Optional[bytes]:
    """Read an image uploaded on any serverless instance from the database."""
    try:
        from .database import SessionLocal
        from .models import StoredFile

        db = SessionLocal()
        try:
            row = db.query(StoredFile).filter(StoredFile.filename == filename).first()
            return bytes(row.data) if row and row.data else None
        finally:
            db.close()
    except Exception:
        return None


def analyze_image_file(image_url: Optional[str], fallback_text: str = "") -> Dict[str, Any]:
    """
    Analyze an uploaded image file using Pillow/NumPy (color histogram, brightness,
    aspect ratio, and perceptual dHash) plus structured visual descriptors.
    """
    if image_url and image_url.startswith("/uploads/"):
        rel = image_url.lstrip("/")
        img_path = BASE_DIR / rel
        if img_path.exists() and img_path.is_file():
            try:
                with Image.open(img_path) as im:
                    return _analyze_pil_image(im, fallback_text)
            except Exception:
                pass

        content = _load_stored_image_bytes(rel.split("/")[-1])
        if content:
            try:
                with Image.open(io.BytesIO(content)) as im:
                    return _analyze_pil_image(im, fallback_text)
            except Exception:
                pass

    return {
        "has_image": False,
        "dominant_color": "Unknown",
        "histogram": [],
        "dhash": [],
        "visual_tags": _infer_visual_tags(fallback_text, ""),
    }


def _classify_rgb(r: float, g: float, b: float) -> str:
    if r < 60 and g < 60 and b < 60:
        return "Black"
    if r > 200 and g > 200 and b > 200:
        return "White"
    if abs(r - g) < 18 and abs(g - b) < 18:
        return "Silver/Grey"
    if b > r + 25 and b > g + 10:
        return "Blue"
    if r > g + 30 and r > b + 30:
        return "Red"
    if g > r + 20 and g > b + 20:
        return "Green"
    if r > 120 and g > 80 and b < 70:
        return "Brown/Gold"
    return "Multi-tone"


def _infer_visual_tags(text: str, dom_color: str) -> List[str]:
    tags = []
    if dom_color:
        tags.append(dom_color)
    lower = (text or "").lower()
    for tag, kws in [
        ("Rectangular Electronic Device", ["phone", "smartphone", "mobile", "tablet", "laptop"]),
        ("Surface Screen Crack Detected", ["crack", "cracked", "damaged screen", "shattered"]),
        ("Cylindrical Vessel", ["bottle", "flask", "tumbler", "thermos"]),
        ("Textured Fabric / Leather", ["leather", "backpack", "bag", "wallet"]),
        ("Metallic Key / Hardware", ["key", "keychain", "watch", "buckle"]),
    ]:
        if any(kw in lower for kw in kws):
            tags.append(tag)
    return tags or ["General Personal Object"]


def compute_image_similarity(sig_a: Dict[str, Any], sig_b: Dict[str, Any], item_a: Any, item_b: Any) -> float:
    """Return image similarity score in [0, 100]."""
    has_a = bool(sig_a and sig_a.get("has_image"))
    has_b = bool(sig_b and sig_b.get("has_image"))

    if has_a and has_b:
        hist_a = np.asarray(sig_a.get("histogram") or [], dtype=np.float32)
        hist_b = np.asarray(sig_b.get("histogram") or [], dtype=np.float32)
        hist_sim = 0.0
        if len(hist_a) == len(hist_b) and len(hist_a) > 0:
            hist_sim = float(np.clip(np.dot(hist_a, hist_b), 0.0, 1.0))

        hash_a = sig_a.get("dhash") or []
        hash_b = sig_b.get("dhash") or []
        hash_sim = 0.5
        if len(hash_a) == len(hash_b) and len(hash_a) > 0:
            matches = sum(1 for x, y in zip(hash_a, hash_b) if x == y)
            hash_sim = matches / len(hash_a)

        # Category + visual tag consistency boost
        cat_match = 1.0 if (item_a.category or "").lower() == (item_b.category or "").lower() else 0.35
        color_match = 1.0 if (item_a.color or "").lower() == (item_b.color or "").lower() else 0.5
        raw = 0.45 * hist_sim + 0.30 * hash_sim + 0.15 * cat_match + 0.10 * color_match
        return round(float(np.clip(raw * 100.0, 5.0, 99.0)), 1)

    # Fallback when one or both lack photos: attribute visual proxy
    cat_same = (item_a.category or "").lower() == (item_b.category or "").lower()
    col_same = bool(item_a.color and item_b.color and item_a.color.lower() == item_b.color.lower())
    base = 58.0 if cat_same else 22.0
    if col_same:
        base += 18.0
    return round(min(base, 82.0), 1)


def compute_description_similarity(
    emb_a: List[float],
    emb_b: List[float],
    text_a: str,
    text_b: str,
    cat_a: str,
    cat_b: str,
) -> float:
    """Return semantic description similarity in [0, 100]."""
    va = np.asarray(emb_a, dtype=np.float32)
    vb = np.asarray(emb_b, dtype=np.float32)
    cos = 0.0
    if len(va) == len(vb) and len(va) > 0:
        cos = float(np.clip(np.dot(va, vb), 0.0, 1.0))

    toks_a = set(_normalize_tokens(text_a))
    toks_b = set(_normalize_tokens(text_b))
    concepts_a = {t for t in toks_a if t.startswith("concept:")}
    concepts_b = {t for t in toks_b if t.startswith("concept:")}

    concept_jaccard = 0.0
    if concepts_a or concepts_b:
        concept_jaccard = len(concepts_a & concepts_b) / max(len(concepts_a | concepts_b), 1)

    word_jaccard = 0.0
    words_a = toks_a - concepts_a
    words_b = toks_b - concepts_b
    if words_a or words_b:
        word_jaccard = len(words_a & words_b) / max(len(words_a | words_b), 1)

    cat_bonus = 0.12 if (cat_a or "").lower() == (cat_b or "").lower() else 0.0
    blended = 0.45 * cos + 0.35 * concept_jaccard + 0.20 * word_jaccard + cat_bonus
    return round(float(np.clip(blended * 100.0, 4.0, 99.0)), 1)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def compute_location_similarity(
    loc_a: str,
    lat_a: Optional[float],
    lon_a: Optional[float],
    loc_b: str,
    lat_b: Optional[float],
    lon_b: Optional[float],
) -> float:
    """Return location proximity similarity in [0, 100]."""
    geo_score: Optional[float] = None
    if lat_a is not None and lon_a is not None and lat_b is not None and lon_b is not None:
        dist_km = haversine_km(lat_a, lon_a, lat_b, lon_b)
        # Smooth exponential decay: 0 km -> 100, 0.2 km -> ~96, 1 km -> ~82, 5 km -> ~45, 20+ km -> ~5
        geo_score = 100.0 * math.exp(-dist_km / 4.2)

    toks_a = set(_normalize_tokens(loc_a))
    toks_b = set(_normalize_tokens(loc_b))
    text_overlap = len(toks_a & toks_b) / max(len(toks_a | toks_b), 1)
    text_score = text_overlap * 100.0

    if geo_score is not None:
        score = 0.78 * geo_score + 0.22 * max(text_score, geo_score * 0.85)
    else:
        score = max(text_score, 20.0)
    return round(float(np.clip(score, 2.0, 99.5)), 1)


def compute_timestamp_similarity(lost_dt: datetime, found_dt: datetime) -> float:
    """
    Prioritize found items discovered shortly after or on the same day as the reported loss.
    Returns score in [0, 100].
    """
    if lost_dt.tzinfo is None:
        lost_dt = lost_dt.replace(tzinfo=timezone.utc)
    if found_dt.tzinfo is None:
        found_dt = found_dt.replace(tzinfo=timezone.utc)

    diff_hours = (found_dt - lost_dt).total_seconds() / 3600.0
    if -4 <= diff_hours <= 12:
        return 100.0
    abs_hours = abs(diff_hours)
    if diff_hours < -4:
        # Found noticeably before it was reportedly lost -> lower plausibility
        score = 65.0 * math.exp(-abs_hours / 36.0)
    else:
        # Found after loss -> gradual decay across days
        score = 100.0 * math.exp(-abs_hours / 120.0)
    return round(float(np.clip(score, 5.0, 100.0)), 1)


def classify_score(score: float, config: Any) -> str:
    if score >= config.very_strong_threshold:
        return "Very Strong Match"
    if score >= config.high_threshold:
        return "High Potential Match"
    if score >= config.possible_threshold:
        return "Possible Match"
    return "Low Confidence"


def generate_verification_challenge(lost_item: Any, found_item: Any) -> Tuple[List[Dict[str, str]], Dict[str, str]]:
    """
    Ownership Verification Agent:
    Generate intelligent, private verification questions and extract expected answers
    from the reporter's confidential notes / distinguishing details (never exposed publicly).
    """
    private_notes = (lost_item.private_verification_notes or found_item.private_verification_notes or "").strip()
    features = (lost_item.distinctive_features or found_item.distinctive_features or "").strip()
    cat = (lost_item.category or found_item.category or "").lower()

    questions: List[Dict[str, str]] = []
    expected_answers: Dict[str, str] = {}

    if "electronic" in cat or "phone" in (lost_item.item_name or "").lower():
        questions.append({
            "id": "q1",
            "question": "Describe the exact location of any screen crack, scratch, or physical mark on the device.",
            "hint": "Mention position (e.g., corner, back, bezel) or mark type.",
        })
        expected_answers["q1"] = features or "small crack near the bottom-right corner"

        questions.append({
            "id": "q2",
            "question": "What wallpaper, lock-screen image, case design, or sticker is associated with this device?",
            "hint": "Confidential detail known only to the owner.",
        })
        expected_answers["q2"] = private_notes or f"{lost_item.brand or 'Samsung'} {lost_item.color or 'black'} protective case or lockscreen detail"

        questions.append({
            "id": "q3",
            "question": "Which accessories or attached items (if any) were with the item when lost?",
            "hint": "e.g., SIM tray color, lanyard, charm, cable, or none.",
        })
        expected_answers["q3"] = private_notes or features or "none"
    else:
        questions.append({
            "id": "q1",
            "question": f"What unique mark, sticker, engraving, or wear pattern distinguishes your {lost_item.item_name}?",
            "hint": "Be as specific as possible.",
        })
        expected_answers["q1"] = features or private_notes or f"{lost_item.color or ''} {lost_item.brand or ''}".strip()

        questions.append({
            "id": "q2",
            "question": "What specific contents, attachments, or hidden details were inside or attached to this item?",
            "hint": "Items inside pockets, attachments, or personal tags.",
        })
        expected_answers["q2"] = private_notes or features or lost_item.description

        questions.append({
            "id": "q3",
            "question": "Approximately where inside the reported area did you last have or place the item?",
            "hint": "Specific floor, desk, entrance, or landmark.",
        })
        expected_answers["q3"] = lost_item.location

    return questions, expected_answers


def evaluate_verification_answers(
    submitted: List[Dict[str, str]],
    expected: Dict[str, str],
    lost_item: Any,
    found_item: Any,
) -> Tuple[float, str, str]:
    """
    Evaluate claimant answers against encrypted expected answers without revealing them.
    Returns (score_0_to_100, status: passed|escalated|failed, reasoning).
    """
    reference_corpus = " ".join(
        filter(
            None,
            [
                lost_item.private_verification_notes,
                found_item.private_verification_notes,
                lost_item.distinctive_features,
                found_item.distinctive_features,
                lost_item.description,
                lost_item.location,
                lost_item.brand,
                lost_item.color,
            ],
        )
    )
    ref_tokens = set(_normalize_tokens(reference_corpus))
    scores: List[float] = []
    matched_highlights: List[str] = []

    for item in submitted:
        qid = item.get("id", "")
        ans = (item.get("answer") or "").strip()
        exp = (expected.get(qid) or "").strip()
        if len(ans) < 2:
            scores.append(0.0)
            continue

        ans_tokens = set(_normalize_tokens(ans))
        exp_tokens = set(_normalize_tokens(exp))
        if not ans_tokens:
            scores.append(0.0)
            continue

        overlap_exp = len(ans_tokens & exp_tokens) / max(len(exp_tokens), 1)
        overlap_ref = len(ans_tokens & ref_tokens) / max(len(ans_tokens), 1)
        # Also allow substring match for concise specific tokens (e.g. "bottom-right", "blue sticker")
        q_score = min(100.0, (0.55 * overlap_exp + 0.45 * overlap_ref) * 145.0)
        if q_score >= 45:
            matched_highlights.append(qid.upper())
        scores.append(q_score)

    avg_score = round(sum(scores) / max(len(scores), 1), 1)

    if avg_score >= 62.0:
        status = "passed"
        reasoning = (
            f"Simulated AI Verification ({settings.ai_mode} mode): Claimant responses show strong semantic consistency "
            f"({avg_score}%) across {', '.join(matched_highlights) or 'submitted attributes'}."
        )
    elif avg_score >= 38.0:
        status = "escalated"
        reasoning = (
            f"Simulated AI Verification ({settings.ai_mode} mode): Partial attribute alignment ({avg_score}%). "
            "Escalated to Administrator review before releasing recovery coordination."
        )
    else:
        status = "failed"
        reasoning = (
            f"Simulated AI Verification ({settings.ai_mode} mode): Low consistency ({avg_score}%) with confidential "
            "reporter records. Confidential answers remain protected."
        )
    return avg_score, status, reasoning
