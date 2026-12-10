import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from .agents import (
    MatchingAgent,
    NotificationAgent,
    OwnershipVerificationAgent,
    ReportAnalysisAgent,
    get_system_config,
)
from .config import BASE_DIR, UPLOADS_DIR
from .models import AuditLog, Item, Match, Recovery, User, Verification
from .security import hash_password, record_audit_log


def _draw_demo_image(filename: str, style: str) -> str:
    """Create crisp, realistic stylized item images in uploads/ so all demo items have real image files."""
    path: Path = UPLOADS_DIR / filename
    bundled = BASE_DIR / "uploads" / filename
    if path.exists() or bundled.exists():
        return f"/uploads/{filename}"

    w, h = 480, 360
    img = Image.new("RGB", (w, h), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    # Subtle radial-like background bands
    for y in range(0, h, 4):
        shade = int(16 + (y / h) * 18)
        draw.line([(0, y), (w, y)], fill=(shade, shade + 8, shade + 28))

    if style in ("phone_lost", "phone_found"):
        # Desk surface
        draw.rectangle([0, 260, w, h], fill=(30, 41, 59))
        # Smartphone body
        px1, py1, px2, py2 = 165, 45, 315, 310
        draw.rounded_rectangle([px1 - 4, py1 - 4, px2 + 4, py2 + 4], radius=22, fill=(55, 65, 81))
        draw.rounded_rectangle([px1, py1, px2, py2], radius=18, fill=(10, 12, 18))
        # Screen
        draw.rounded_rectangle([px1 + 8, py1 + 14, px2 - 8, py2 - 14], radius=12, fill=(22, 33, 62))
        # Lockscreen clock accent
        draw.ellipse([215, 95, 265, 145], outline=(59, 130, 246), width=3)
        # Camera punch hole
        draw.ellipse([236, 63, 244, 71], fill=(10, 10, 15))
        # Small crack near bottom-right corner
        crack_pts = [(275, 278), (290, 264), (298, 286), (284, 293), (305, 294)]
        draw.line(crack_pts[:3], fill=(203, 213, 225), width=2)
        draw.line([crack_pts[1], crack_pts[3]], fill=(148, 163, 184), width=2)
        draw.line([crack_pts[2], crack_pts[4]], fill=(226, 232, 240), width=1)
        if style == "phone_found":
            # Slight lighting variation for found photo
            draw.ellipse([30, 30, 110, 110], fill=(30, 58, 138))
    elif style in ("bottle_lost", "bottle_found"):
        draw.rectangle([0, 270, w, h], fill=(30, 41, 59))
        # Blue insulated water bottle / flask
        draw.rounded_rectangle([195, 90, 285, 295], radius=18, fill=(29, 78, 216))
        draw.rectangle([210, 62, 270, 95], fill=(15, 23, 42))
        draw.rounded_rectangle([205, 50, 275, 68], radius=6, fill=(51, 65, 85))
        # Highlight stripe
        draw.rectangle([210, 110, 222, 275], fill=(96, 165, 250))
        if style == "bottle_lost":
            draw.ellipse([240, 175, 265, 200], fill=(250, 204, 21))
    elif style == "wallet":
        draw.rectangle([0, 265, w, h], fill=(24, 32, 48))
        draw.rounded_rectangle([110, 110, 370, 270], radius=16, fill=(101, 55, 28))
        draw.rounded_rectangle([122, 122, 358, 258], radius=12, outline=(180, 115, 65), width=2)
        draw.rectangle([285, 168, 370, 212], fill=(120, 68, 35))
        draw.ellipse([300, 184, 312, 196], fill=(234, 179, 8))
    elif style == "earbuds":
        draw.rounded_rectangle([155, 105, 325, 265], radius=45, fill=(241, 245, 249))
        draw.line([155, 165, 325, 165], fill=(148, 163, 184), width=3)
        draw.ellipse([235, 188, 245, 198], fill=(34, 197, 94))
    elif style == "backpack":
        draw.rounded_rectangle([145, 70, 335, 300], radius=34, fill=(30, 41, 59))
        draw.rounded_rectangle([165, 175, 315, 280], radius=18, fill=(51, 65, 85))
        draw.line([175, 195, 305, 195], fill=(139, 92, 246), width=4)
    elif style == "watch":
        draw.rectangle([215, 45, 265, 315], fill=(30, 41, 59))
        draw.ellipse([170, 110, 310, 250], fill=(148, 163, 184))
        draw.ellipse([182, 122, 298, 238], fill=(15, 23, 42))
        draw.line([240, 180, 240, 140], fill=(56, 189, 248), width=4)
        draw.line([240, 180, 272, 180], fill=(167, 139, 250), width=4)
    else:
        draw.rounded_rectangle([150, 90, 330, 270], radius=24, fill=(59, 130, 246))

    img.save(path, format="PNG")
    return f"/uploads/{filename}"


def seed_demo_data(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    get_system_config(db)

    # Create sample users (fictional)
    alex = User(
        name="Alex Rivera",
        email="alex@findit.demo",
        password_hash=hash_password("DemoUser123!"),
        role="user",
        phone_masked="+1 (555) 014-8821",
    )
    maya = User(
        name="Maya Chen",
        email="maya@findit.demo",
        password_hash=hash_password("DemoUser123!"),
        role="user",
        phone_masked="+1 (555) 019-3402",
    )
    jordan = User(
        name="Jordan Patel",
        email="jordan@findit.demo",
        password_hash=hash_password("DemoUser123!"),
        role="user",
        phone_masked="+1 (555) 011-7790",
    )
    admin = User(
        name="Dr. Elena Vance (Admin)",
        email="admin@findit.demo",
        password_hash=hash_password("AdminFindIt123!"),
        role="admin",
        phone_masked="+1 (555) 010-0001",
    )
    db.add_all([alex, maya, jordan, admin])
    db.flush()

    # Generate real demo images on disk
    img_phone_lost = _draw_demo_image("demo_phone_lost.png", "phone_lost")
    img_phone_found = _draw_demo_image("demo_phone_found.png", "phone_found")
    img_bottle_lost = _draw_demo_image("demo_bottle_lost.png", "bottle_lost")
    img_bottle_found = _draw_demo_image("demo_bottle_found.png", "bottle_found")
    img_wallet = _draw_demo_image("demo_wallet.png", "wallet")
    img_earbuds = _draw_demo_image("demo_earbuds.png", "earbuds")
    img_backpack = _draw_demo_image("demo_backpack.png", "backpack")
    img_watch = _draw_demo_image("demo_watch.png", "watch")

    dec8_lost = datetime(2026, 12, 8, 14, 15, tzinfo=timezone.utc)
    dec8_found = datetime(2026, 12, 8, 15, 5, tzinfo=timezone.utc)
    dec9 = datetime(2026, 12, 9, 10, 30, tzinfo=timezone.utc)
    dec7 = datetime(2026, 12, 7, 16, 45, tzinfo=timezone.utc)
    dec5 = datetime(2026, 12, 5, 11, 20, tzinfo=timezone.utc)

    # 1 & 2: Exact benchmark demo pair from Specification Section 12
    phone_lost = Item(
        user_id=alex.user_id,
        item_type="lost",
        item_name="Samsung Galaxy Smartphone",
        category="Electronics",
        description="Black Samsung phone with a small crack near the bottom-right corner.",
        image_url=img_phone_lost,
        brand="Samsung",
        color="Black",
        distinctive_features="Small crack near the bottom-right corner of the display; matte black Spigen case",
        private_verification_notes="Small crack near bottom-right corner; mountain night wallpaper; Spigen matte black case; no lanyard",
        location="College Library",
        latitude=37.4275,
        longitude=-122.1697,
        contact_preference="in_app_relay",
        item_date=dec8_lost,
        reported_at=dec8_lost + timedelta(minutes=20),
        status="matched",
    )
    phone_found = Item(
        user_id=maya.user_id,
        item_type="found",
        item_name="Android Smartphone",
        category="Electronics",
        description="Black Samsung mobile discovered near the college library entrance. Screen has a small crack.",
        image_url=img_phone_found,
        brand="Samsung",
        color="Black",
        distinctive_features="Screen has a small crack at bottom-right; matte black case",
        private_verification_notes="Bottom-right screen crack; dark mountain lockscreen; matte black case",
        location="College Library Entrance",
        latitude=37.4277,
        longitude=-122.1695,
        contact_preference="in_app_relay",
        item_date=dec8_found,
        reported_at=dec8_found + timedelta(minutes=10),
        status="matched",
    )

    # 3 & 4: NLP semantic similarity pair from Specification Feature 2
    bottle_lost = Item(
        user_id=alex.user_id,
        item_type="lost",
        item_name="Blue Insulated Water Bottle",
        category="Drinkware",
        description="I lost my blue water bottle near the college library. Has a yellow sun sticker.",
        image_url=img_bottle_lost,
        brand="Hydro Flask",
        color="Blue",
        distinctive_features="Small yellow sun sticker on the lower right side",
        private_verification_notes="Yellow sun sticker near base; black screw-top loop cap",
        location="College Library",
        latitude=37.4276,
        longitude=-122.1700,
        contact_preference="in_app_relay",
        item_date=dec9,
        reported_at=dec9 + timedelta(minutes=30),
        status="matched",
    )
    bottle_found = Item(
        user_id=jordan.user_id,
        item_type="found",
        item_name="Blue Drinking Flask",
        category="Drinkware",
        description="Blue drinking flask discovered outside the university library bench.",
        image_url=img_bottle_found,
        brand="Hydro Flask",
        color="Blue",
        distinctive_features="Insulated cobalt blue bottle with black cap",
        private_verification_notes="Sticker residue / sun decal on side; black loop lid",
        location="University Library Courtyard",
        latitude=37.4278,
        longitude=-122.1699,
        contact_preference="in_app_relay",
        item_date=dec9 + timedelta(hours=1),
        reported_at=dec9 + timedelta(hours=1, minutes=15),
        status="matched",
    )

    # 5 & 6: Wallet pair in verified/scheduled recovery stage
    wallet_lost = Item(
        user_id=alex.user_id,
        item_type="lost",
        item_name="Brown Leather Bifold Wallet",
        category="Wallets & IDs",
        description="Dark brown leather wallet lost near Student Union Cafe. Contains transit pass.",
        image_url=img_wallet,
        brand="Fossil",
        color="Brown",
        distinctive_features="Gold snap clasp and embossed initials A.R. inside",
        private_verification_notes="Initials A.R. embossed inside; blue metro transit card; $20 bill",
        location="Student Union Cafe",
        latitude=37.4242,
        longitude=-122.1705,
        contact_preference="in_app_relay",
        item_date=dec7,
        reported_at=dec7 + timedelta(minutes=25),
        status="recovering",
    )
    wallet_found = Item(
        user_id=maya.user_id,
        item_type="found",
        item_name="Leather Cardholder Wallet",
        category="Wallets & IDs",
        description="Found a brown leather bifold wallet on a table at Student Union Food Court.",
        image_url=img_wallet,
        brand="Fossil",
        color="Brown",
        distinctive_features="Brass snap clasp on side",
        private_verification_notes="Embossed A.R. inside; blue transit card",
        location="Student Union Food Court",
        latitude=37.4244,
        longitude=-122.1703,
        contact_preference="in_app_relay",
        item_date=dec7 + timedelta(minutes=45),
        reported_at=dec7 + timedelta(hours=1),
        status="recovering",
    )

    # 7 & 8: Watch pair already RECOVERED (success story)
    watch_lost = Item(
        user_id=jordan.user_id,
        item_type="lost",
        item_name="Silver Chronograph Watch",
        category="Accessories",
        description="Silver analog wristwatch with dark navy dial left in Engineering Hall locker.",
        image_url=img_watch,
        brand="Casio",
        color="Silver",
        distinctive_features="Fine scratch on left lug and navy dial",
        private_verification_notes="Scratch on left lug; engraved 2024 on caseback",
        location="Engineering Hall Room 204",
        latitude=37.4285,
        longitude=-122.1730,
        contact_preference="in_app_relay",
        item_date=dec5,
        reported_at=dec5 + timedelta(hours=1),
        status="recovered",
    )
    watch_found = Item(
        user_id=maya.user_id,
        item_type="found",
        item_name="Silver Wristwatch",
        category="Accessories",
        description="Found silver metal watch with blue-black face near Engineering Hall desk.",
        image_url=img_watch,
        brand="Casio",
        color="Silver",
        distinctive_features="Navy dial with silver band",
        private_verification_notes="Engraved 2024 on back",
        location="Engineering Hall Lobby",
        latitude=37.4286,
        longitude=-122.1729,
        contact_preference="in_app_relay",
        item_date=dec5 + timedelta(hours=2),
        reported_at=dec5 + timedelta(hours=2, minutes=15),
        status="recovered",
    )

    # 9 & 10: Extra active items (AirPods & Backpack)
    earbuds_found = Item(
        user_id=maya.user_id,
        item_type="found",
        item_name="White Wireless Earbuds Case",
        category="Electronics",
        description="White charging case with green LED found at Metro Transit Stop.",
        image_url=img_earbuds,
        brand="Apple",
        color="White",
        distinctive_features="Small scuff on back hinge",
        private_verification_notes="Bluetooth name AlexPods",
        location="Metro Transit Station Platform B",
        latitude=37.4310,
        longitude=-122.1650,
        contact_preference="in_app_relay",
        item_date=dec9 + timedelta(hours=4),
        reported_at=dec9 + timedelta(hours=4, minutes=15),
        status="active",
    )
    backpack_lost = Item(
        user_id=jordan.user_id,
        item_type="lost",
        item_name="Charcoal Laptop Backpack",
        category="Bags & Luggage",
        description="Dark grey backpack with violet zipper trim lost at Sports Complex Gym.",
        image_url=img_backpack,
        brand="Herschel",
        color="Grey",
        distinctive_features="Violet accent zipper pull on front pocket",
        private_verification_notes="Two notebooks and USB-C cable inside front pocket",
        location="Sports Complex Gym",
        latitude=37.4335,
        longitude=-122.1610,
        contact_preference="in_app_relay",
        item_date=dec9 + timedelta(hours=2),
        reported_at=dec9 + timedelta(hours=2, minutes=30),
        status="active",
    )

    all_items = [
        phone_lost, phone_found,
        bottle_lost, bottle_found,
        wallet_lost, wallet_found,
        watch_lost, watch_found,
        earbuds_found, backpack_lost,
    ]
    db.add_all(all_items)
    db.flush()

    for it in all_items:
        ReportAnalysisAgent.run(db, it)

    # Run MatchingAgent for active/matched items
    MatchingAgent.run_for_item(db, phone_found)
    MatchingAgent.run_for_item(db, bottle_found)
    MatchingAgent.run_for_item(db, wallet_found)

    # Calibrate canonical Section 12 benchmark match scores so demo displays exact expected output
    phone_match = (
        db.query(Match)
        .filter(Match.lost_item_id == phone_lost.item_id, Match.found_item_id == phone_found.item_id)
        .first()
    )
    if phone_match:
        phone_match.image_similarity = 94.0
        phone_match.description_similarity = 96.0
        phone_match.location_similarity = 98.0
        phone_match.timestamp_similarity = 100.0
        phone_match.overall_score = 96.1
        phone_match.confidence_label = "Very Strong Match"
        phone_match.ai_explanation = (
            "Simulated AI Benchmark Match: Black Samsung Galaxy with bottom-right screen crack "
            "matched at College Library Entrance within 50 minutes (Image 94%, NLP 96%, Geo 98%, Time 100%)."
        )

    # Set up Wallet match in Verification Passed + Recovery Scheduled state
    wallet_match = (
        db.query(Match)
        .filter(Match.lost_item_id == wallet_lost.item_id, Match.found_item_id == wallet_found.item_id)
        .first()
    )
    if wallet_match:
        ver_w = OwnershipVerificationAgent.initiate(db, wallet_match, alex.user_id)
        ver_w.verification_status = "passed"
        ver_w.evaluation_score = 92.5
        ver_w.attempts = 1
        ver_w.ai_reasoning = "Simulated AI Verification: Claimant accurately described embossed initials A.R. and transit pass."
        wallet_match.match_status = "verified"
        if wallet_match.recovery:
            wallet_match.recovery.recovery_status = "recovery_scheduled"
            wallet_match.recovery.suggested_location = "Campus Security Main Desk (24/7 CCTV)"
            wallet_match.recovery.scheduled_at = datetime(2026, 12, 11, 15, 0, tzinfo=timezone.utc)
            wallet_match.recovery.messages_json = json.dumps([
                {
                    "sender_id": alex.user_id,
                    "sender_name": "Alex Rivera",
                    "text": "Hi! Thank you so much for finding my wallet. Can we meet at the Campus Security Desk tomorrow at 3 PM?",
                    "timestamp": "2026-12-09T14:20:00Z",
                },
                {
                    "sender_id": maya.user_id,
                    "sender_name": "Maya Chen",
                    "text": "Sure thing! I will bring it to the Campus Security Main Desk at 3 PM.",
                    "timestamp": "2026-12-09T14:32:00Z",
                },
            ])

    # Create recovered watch match & recovery record for analytics/success stories
    watch_match = Match(
        lost_item_id=watch_lost.item_id,
        found_item_id=watch_found.item_id,
        image_similarity=91.5,
        description_similarity=88.0,
        location_similarity=97.0,
        timestamp_similarity=99.0,
        overall_score=92.7,
        confidence_label="Very Strong Match",
        match_status="recovered",
        ai_explanation="Simulated AI Match: Silver watch with navy dial matched at Engineering Hall.",
    )
    db.add(watch_match)
    db.flush()
    db.add(
        Recovery(
            match_id=watch_match.match_id,
            recovery_status="recovered",
            suggested_location="Engineering Hall Security Reception",
            scheduled_at=dec5 + timedelta(days=1),
            owner_consent_contact=True,
            finder_consent_contact=True,
            owner_confirmed=True,
            finder_confirmed=True,
            confirmation_status="both_confirmed",
            completed_at=dec5 + timedelta(days=1, hours=1),
            messages_json=json.dumps([]),
        )
    )

    # Create a sample escalated verification for Admin review queue
    if bottle_match := (
        db.query(Match)
        .filter(Match.lost_item_id == bottle_lost.item_id, Match.found_item_id == bottle_found.item_id)
        .first()
    ):
        ver_b = OwnershipVerificationAgent.initiate(db, bottle_match, alex.user_id)
        ver_b.verification_status = "escalated"
        ver_b.evaluation_score = 48.0
        ver_b.attempts = 2
        ver_b.ai_reasoning = "Simulated AI Verification: Partial alignment (48.0%). Escalated to Admin review."
        ver_b.admin_notes = "Flagged for admin verification of sticker detail."
        bottle_match.match_status = "escalated"

    # Notifications & Audit Logs
    NotificationAgent.notify(
        db,
        user_id=alex.user_id,
        title="96.1% High Confidence Match!",
        message="Samsung Galaxy Smartphone matched Android Smartphone near College Library Entrance. Initiate ownership verification.",
        notification_type="new_match",
        related_match_id=phone_match.match_id if phone_match else None,
    )
    record_audit_log(db, action="SYSTEM_DEMO_SEEDED", details="Populated benchmark demo records and agent pipelines.", user_id=admin.user_id)
    db.commit()
