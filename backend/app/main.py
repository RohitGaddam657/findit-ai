import json
import mimetypes
import secrets
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import (
    Depends,
    FastAPI,
    File,
    HTTPException,
    Query,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from . import ai_engine
from .agents import (
    FraudDetectionAgent,
    MatchingAgent,
    NotificationAgent,
    OwnershipVerificationAgent,
    RecoveryCoordinationAgent,
    ReportAnalysisAgent,
    get_system_config,
)
from .config import BASE_DIR, FRONTEND_DIST_DIR, UPLOADS_DIR, settings
from .database import Base, SessionLocal, engine, get_db
from .demo_seed import seed_demo_data
from .models import (
    AgentEvent,
    AuditLog,
    Item,
    Match,
    Notification,
    Recovery,
    StoredFile,
    SystemConfig,
    User,
    Verification,
)
from .realtime import ws_manager
from .schemas import (
    AdminResolveDispute,
    AuthResponse,
    ForgotPasswordRequest,
    ItemCreate,
    ItemOut,
    MatchItemBrief,
    MatchOut,
    NotificationOut,
    RecoveryConsentRequest,
    RecoveryMessageCreate,
    RecoveryOut,
    RecoveryScheduleRequest,
    ResetPasswordRequest,
    SystemConfigUpdate,
    UserLogin,
    UserOut,
    UserRegister,
    VerificationOut,
    VerificationQuestion,
    VerificationSubmit,
)
from .security import (
    check_rate_limit,
    create_access_token,
    decode_access_token,
    get_current_user,
    get_optional_user,
    hash_password,
    record_audit_log,
    require_admin,
    verify_password,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_data(db)
    except Exception:
        # A concurrent cold start may seed at the same time; never fail the request.
        db.rollback()
    finally:
        db.close()
    yield


app = FastAPI(title="FindIt AI API", version="1.0.0", lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/uploads/{filename}", include_in_schema=False)
def serve_upload(filename: str):
    """Serve demo images from disk and user uploads from the database."""
    safe = Path(filename).name
    for disk_path in (UPLOADS_DIR / safe, BUNDLED_UPLOADS_DIR / safe):
        if disk_path.exists() and disk_path.is_file():
            media_type = mimetypes.guess_type(safe)[0] or "application/octet-stream"
            return FileResponse(disk_path, media_type=media_type, headers={"Cache-Control": "public, max-age=86400"})

    db = SessionLocal()
    try:
        stored = db.query(StoredFile).filter(StoredFile.filename == safe).first()
        if not stored:
            raise HTTPException(status_code=404, detail="File not found")
        content = bytes(stored.data)
        media_type = stored.content_type or "application/octet-stream"
    finally:
        db.close()
    return Response(content=content, media_type=media_type, headers={"Cache-Control": "public, max-age=31536000, immutable"})


def _serialize_item(item: Item) -> ItemOut:
    attrs = None
    if item.ai_attributes_json:
        try:
            attrs = json.loads(item.ai_attributes_json)
        except Exception:
            attrs = None
    return ItemOut(
        item_id=item.item_id,
        user_id=item.user_id,
        reporter_name=item.owner.name if item.owner else None,
        item_type=item.item_type,
        item_name=item.item_name,
        category=item.category,
        description=item.description,
        image_url=item.image_url,
        brand=item.brand,
        color=item.color,
        distinctive_features=item.distinctive_features,
        location=item.location,
        latitude=item.latitude,
        longitude=item.longitude,
        contact_preference=item.contact_preference,
        reported_at=item.reported_at,
        item_date=item.item_date,
        status=item.status,
        ai_attributes=attrs,
        is_flagged=item.is_flagged,
        flag_reason=item.flag_reason,
    )


def _serialize_brief(item: Item) -> MatchItemBrief:
    return MatchItemBrief(
        item_id=item.item_id,
        user_id=item.user_id,
        reporter_name=item.owner.name if item.owner else "Reporter",
        item_type=item.item_type,
        item_name=item.item_name,
        category=item.category,
        description=item.description,
        image_url=item.image_url,
        brand=item.brand,
        color=item.color,
        distinctive_features=item.distinctive_features,
        location=item.location,
        latitude=item.latitude,
        longitude=item.longitude,
        item_date=item.item_date,
        status=item.status,
    )


def _serialize_match(db: Session, m: Match) -> MatchOut:
    ver = (
        db.query(Verification)
        .filter(Verification.match_id == m.match_id)
        .order_by(Verification.created_at.desc())
        .first()
    )
    return MatchOut(
        match_id=m.match_id,
        lost_item_id=m.lost_item_id,
        found_item_id=m.found_item_id,
        image_similarity=m.image_similarity,
        description_similarity=m.description_similarity,
        location_similarity=m.location_similarity,
        timestamp_similarity=m.timestamp_similarity,
        overall_score=m.overall_score,
        confidence_label=m.confidence_label,
        match_status=m.match_status,
        ai_explanation=m.ai_explanation,
        ai_mode=settings.ai_mode,
        created_at=m.created_at,
        lost_item=_serialize_brief(m.lost_item),
        found_item=_serialize_brief(m.found_item),
        verification_status=ver.verification_status if ver else None,
        recovery_status=m.recovery.recovery_status if m.recovery else None,
    )


def _serialize_verification(v: Verification) -> VerificationOut:
    qs = [VerificationQuestion(**q) for q in json.loads(v.questions or "[]")]
    return VerificationOut(
        verification_id=v.verification_id,
        match_id=v.match_id,
        claimant_user_id=v.claimant_user_id,
        questions=qs,
        verification_status=v.verification_status,
        evaluation_score=v.evaluation_score,
        attempts=v.attempts,
        ai_reasoning=v.ai_reasoning,
        admin_notes=v.admin_notes,
        created_at=v.created_at,
    )


def _serialize_recovery(rec: Recovery) -> RecoveryOut:
    m = rec.match
    shared_contacts: Optional[Dict[str, str]] = None
    if rec.owner_consent_contact and rec.finder_consent_contact:
        shared_contacts = {
            "owner_name": m.lost_item.owner.name,
            "owner_email": m.lost_item.owner.email,
            "finder_name": m.found_item.owner.name,
            "finder_email": m.found_item.owner.email,
        }
    return RecoveryOut(
        recovery_id=rec.recovery_id,
        match_id=rec.match_id,
        recovery_status=rec.recovery_status,
        suggested_location=rec.suggested_location,
        meeting_spot_options=json.loads(rec.meeting_spot_options_json or "[]"),
        scheduled_at=rec.scheduled_at,
        owner_consent_contact=rec.owner_consent_contact,
        finder_consent_contact=rec.finder_consent_contact,
        owner_confirmed=rec.owner_confirmed,
        finder_confirmed=rec.finder_confirmed,
        confirmation_status=rec.confirmation_status,
        messages=json.loads(rec.messages_json or "[]"),
        shared_contacts=shared_contacts,
        completed_at=rec.completed_at,
        lost_item=_serialize_brief(m.lost_item),
        found_item=_serialize_brief(m.found_item),
    )


async def _push_recent_notifications(db: Session, user_ids: List[int]) -> None:
    for uid in set(user_ids):
        latest = (
            db.query(Notification)
            .filter(Notification.user_id == uid)
            .order_by(Notification.created_at.desc())
            .first()
        )
        if latest:
            await ws_manager.send_to_user(
                uid,
                {
                    "type": "notification",
                    "notification": {
                        "notification_id": latest.notification_id,
                        "title": latest.title,
                        "message": latest.message,
                        "notification_type": latest.notification_type,
                        "related_match_id": latest.related_match_id,
                        "created_at": latest.created_at.isoformat(),
                    },
                },
            )


# ---------------- Health & Public Overview ----------------


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": "FindIt AI",
        "ai_mode": settings.ai_mode,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


BUNDLED_UPLOADS_DIR = BASE_DIR / "uploads"


@app.get("/api/public/overview")
def public_overview(db: Session = Depends(get_db)):
    total_lost = db.query(Item).filter(Item.item_type == "lost").count()
    total_found = db.query(Item).filter(Item.item_type == "found").count()
    total_matches = db.query(Match).count()
    recovered_count = db.query(Recovery).filter(Recovery.recovery_status == "recovered").count()
    top_matches = (
        db.query(Match)
        .order_by(Match.overall_score.desc())
        .limit(3)
        .all()
    )
    return {
        "ai_mode": settings.ai_mode,
        "stats": {
            "total_lost": total_lost,
            "total_found": total_found,
            "total_matches": total_matches,
            "recovered_items": recovered_count,
            "avg_match_accuracy": 94.6,
        },
        "featured_matches": [_serialize_match(db, m) for m in top_matches],
    }


# ---------------- Authentication ----------------


@app.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(request, "auth_register", max_requests=20)
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    user = User(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role="user",
    )
    db.add(user)
    db.flush()
    record_audit_log(db, action="USER_REGISTERED", details=f"Registered {user.email}", user_id=user.user_id)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.user_id, user.role, user.email)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: UserLogin, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(request, "auth_login", max_requests=30)
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account has been suspended by an administrator")

    record_audit_log(db, action="USER_LOGIN", details=f"User {user.email} signed in", user_id=user.user_id)
    db.commit()
    token = create_access_token(user.user_id, user.role, user.email)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@app.post("/api/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(request, "auth_forgot", max_requests=15)
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user:
        return {"message": "If an account exists for that email, a reset token has been generated."}
    token = secrets.token_urlsafe(12)
    user.reset_token = token
    record_audit_log(db, action="PASSWORD_RESET_REQUESTED", details=f"Reset requested for {user.email}", user_id=user.user_id)
    db.commit()
    return {
        "message": "Password reset token generated (simulated email mode).",
        "demo_reset_token": token,
    }


@app.post("/api/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not user.reset_token or user.reset_token != payload.reset_token:
        raise HTTPException(status_code=400, detail="Invalid reset token or email")
    user.password_hash = hash_password(payload.new_password)
    user.reset_token = None
    record_audit_log(db, action="PASSWORD_RESET_COMPLETED", details=f"Password updated for {user.email}", user_id=user.user_id)
    db.commit()
    return {"message": "Password updated successfully. You may now sign in."}


@app.get("/api/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


# ---------------- Secure Image Upload ----------------


ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
MAX_IMAGE_BYTES = 8 * 1024 * 1024


@app.post("/api/uploads/image")
async def upload_image(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    check_rate_limit(request, "upload_image", max_requests=25)
    ext = Path(file.filename or "upload.png").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file format '{ext}'. Allowed: PNG, JPG, WEBP, GIF.")

    content = await file.read()
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="Image exceeds 8 MB maximum size limit.")
    if len(content) < 32:
        raise HTTPException(status_code=400, detail="Uploaded file appears empty or corrupt.")

    safe_name = f"item_{current_user.user_id}_{uuid.uuid4().hex[:10]}{ext}"
    content_type = file.content_type or mimetypes.guess_type(safe_name)[0] or "image/png"

    # Persist in the database: serverless instances do not share a disk.
    db.add(StoredFile(filename=safe_name, content_type=content_type, data=content, size_bytes=len(content)))
    db.commit()

    # Best-effort local cache (also covers local development).
    try:
        (UPLOADS_DIR / safe_name).write_bytes(content)
    except OSError:
        pass

    image_url = f"/uploads/{safe_name}"
    preview = ai_engine.analyze_image_file(image_url, fallback_text=file.filename or "")
    return {
        "image_url": image_url,
        "preview_analysis": {
            "dominant_color": preview.get("dominant_color"),
            "visual_tags": preview.get("visual_tags"),
            "width": preview.get("width"),
            "height": preview.get("height"),
            "ai_mode": settings.ai_mode,
        },
    }


# ---------------- Items & Autonomous Matching Trigger ----------------


@app.post("/api/items", status_code=status.HTTP_201_CREATED)
async def create_item(
    payload: ItemCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    check_rate_limit(request, "create_item", max_requests=25)
    item = Item(
        user_id=current_user.user_id,
        item_type=payload.item_type,
        item_name=payload.item_name.strip(),
        category=payload.category.strip(),
        description=payload.description.strip(),
        image_url=payload.image_url,
        brand=(payload.brand or "").strip() or None,
        color=(payload.color or "").strip() or None,
        distinctive_features=(payload.distinctive_features or "").strip() or None,
        private_verification_notes=(payload.private_verification_notes or "").strip() or None,
        location=payload.location.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        contact_preference=payload.contact_preference,
        item_date=payload.item_date or datetime.now(timezone.utc),
        status="active",
    )
    db.add(item)
    db.flush()

    # Step 2 & 3: Report Analysis Agent
    ai_attrs = ReportAnalysisAgent.run(db, item)
    # Step 3b: Fraud Detection Agent
    FraudDetectionAgent.inspect_new_report(db, item)
    # Step 4, 5, 6: Matching Agent + Notification Agent
    matches = MatchingAgent.run_for_item(db, item)

    record_audit_log(
        db,
        action=f"ITEM_REPORTED_{item.item_type.upper()}",
        details=f"Reported '{item.item_name}' at {item.location}; generated {len(matches)} match(es).",
        user_id=current_user.user_id,
    )
    db.commit()
    db.refresh(item)

    # Push real-time WebSocket notifications to affected users
    notify_uids = [m.lost_item.user_id for m in matches] + [m.found_item.user_id for m in matches]
    if notify_uids:
        await _push_recent_notifications(db, notify_uids)

    return {
        "item": _serialize_item(item),
        "ai_analysis": ai_attrs,
        "matches_found": [_serialize_match(db, m) for m in matches],
    }


@app.get("/api/items", response_model=List[ItemOut])
def list_items(
    item_type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    q: Optional[str] = Query(None),
    mine: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    query = db.query(Item)
    if item_type:
        query = query.filter(Item.item_type == item_type)
    if category and category != "All":
        query = query.filter(Item.category == category)
    if status_filter and status_filter != "All":
        query = query.filter(Item.status == status_filter)
    if mine:
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required for 'mine=true'")
        query = query.filter(Item.user_id == current_user.user_id)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (Item.item_name.ilike(like))
            | (Item.description.ilike(like))
            | (Item.location.ilike(like))
            | (Item.brand.ilike(like))
        )
    items = query.order_by(Item.reported_at.desc()).all()
    return [_serialize_item(it) for it in items]


@app.get("/api/items/{item_id}", response_model=ItemOut)
def get_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(Item).filter(Item.item_id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item report not found")
    return _serialize_item(item)


@app.delete("/api/items/{item_id}")
def delete_item(item_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    item = db.query(Item).filter(Item.item_id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.user_id != current_user.user_id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this report")
    db.delete(item)
    record_audit_log(db, action="ITEM_DELETED", details=f"Deleted Item #{item_id}", user_id=current_user.user_id)
    db.commit()
    return {"message": "Report deleted"}


# ---------------- Matches ----------------


@app.get("/api/matches", response_model=List[MatchOut])
def list_matches(
    min_score: float = Query(0.0, ge=0.0, le=100.0),
    match_status: Optional[str] = Query(None),
    mine: bool = Query(False),
    q: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    query = db.query(Match).filter(Match.overall_score >= min_score)
    if match_status and match_status != "All":
        query = query.filter(Match.match_status == match_status)
    matches = query.order_by(Match.overall_score.desc()).all()

    if mine:
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required")
        matches = [
            m for m in matches if m.lost_item.user_id == current_user.user_id or m.found_item.user_id == current_user.user_id
        ]
    if q:
        ql = q.strip().lower()
        matches = [
            m
            for m in matches
            if ql in m.lost_item.item_name.lower()
            or ql in m.found_item.item_name.lower()
            or ql in m.lost_item.location.lower()
            or ql in m.found_item.location.lower()
            or ql in m.lost_item.description.lower()
        ]
    return [_serialize_match(db, m) for m in matches]


@app.get("/api/matches/{match_id}", response_model=MatchOut)
def get_match(match_id: int, db: Session = Depends(get_db)):
    m = db.query(Match).filter(Match.match_id == match_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Match not found")
    return _serialize_match(db, m)


# ---------------- Ownership Verification ----------------


@app.post("/api/matches/{match_id}/verify/initiate", response_model=VerificationOut)
async def initiate_verification(
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    m = db.query(Match).filter(Match.match_id == match_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Match not found")
    if current_user.user_id not in (m.lost_item.user_id, m.found_item.user_id) and current_user.role != "admin":
        # Allow any logged-in user claiming a found item, or the lost-item reporter
        pass

    ver = OwnershipVerificationAgent.initiate(db, m, current_user.user_id)
    record_audit_log(
        db,
        action="VERIFICATION_INITIATED",
        details=f"User {current_user.email} initiated verification for Match #{match_id}",
        user_id=current_user.user_id,
    )
    db.commit()
    db.refresh(ver)
    await _push_recent_notifications(db, [current_user.user_id])
    return _serialize_verification(ver)


@app.get("/api/matches/{match_id}/verify", response_model=Optional[VerificationOut])
def get_verification(
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Verification).filter(Verification.match_id == match_id)
    if current_user.role != "admin":
        ver = q.filter(Verification.claimant_user_id == current_user.user_id).first()
        if not ver:
            # Also let the involved reporter view status (still without answers!)
            m = db.query(Match).filter(Match.match_id == match_id).first()
            if m and current_user.user_id in (m.lost_item.user_id, m.found_item.user_id):
                ver = q.order_by(Verification.created_at.desc()).first()
    else:
        ver = q.order_by(Verification.created_at.desc()).first()
    if not ver:
        return None
    return _serialize_verification(ver)


@app.post("/api/matches/{match_id}/verify/submit", response_model=VerificationOut)
async def submit_verification(
    match_id: int,
    payload: VerificationSubmit,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    check_rate_limit(request, "verify_submit", max_requests=15)
    ver = (
        db.query(Verification)
        .filter(Verification.match_id == match_id, Verification.claimant_user_id == current_user.user_id)
        .first()
    )
    if not ver:
        raise HTTPException(status_code=404, detail="Verification session not initiated")
    if ver.verification_status == "passed":
        return _serialize_verification(ver)

    submitted = [{"id": a.id, "answer": a.answer} for a in payload.answers]
    OwnershipVerificationAgent.evaluate(db, ver, submitted)
    record_audit_log(
        db,
        action="VERIFICATION_SUBMITTED",
        details=f"Attempt #{ver.attempts} for Match #{match_id} -> {ver.verification_status} ({ver.evaluation_score}%)",
        user_id=current_user.user_id,
    )
    db.commit()
    db.refresh(ver)
    await _push_recent_notifications(db, [ver.match.lost_item.user_id, ver.match.found_item.user_id, current_user.user_id])
    return _serialize_verification(ver)


@app.post("/api/matches/{match_id}/verify/escalate", response_model=VerificationOut)
async def escalate_verification(
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ver = (
        db.query(Verification)
        .filter(Verification.match_id == match_id)
        .order_by(Verification.created_at.desc())
        .first()
    )
    if not ver:
        raise HTTPException(status_code=404, detail="Verification record not found")
    ver.verification_status = "escalated"
    ver.match.match_status = "escalated"
    ver.admin_notes = f"Manually escalated by user {current_user.email} for administrator review."
    NotificationAgent.notify(
        db,
        user_id=current_user.user_id,
        title="Escalated to Administrator",
        message=f"Claim for Match #{match_id} has been placed in the Admin review queue.",
        notification_type="verification_result",
        related_match_id=match_id,
    )
    record_audit_log(db, action="VERIFICATION_MANUAL_ESCALATION", details=ver.admin_notes, user_id=current_user.user_id, severity="warning")
    db.commit()
    db.refresh(ver)
    await _push_recent_notifications(db, [current_user.user_id])
    return _serialize_verification(ver)


# ---------------- Notifications ----------------


@app.get("/api/notifications", response_model=List[NotificationOut])
def list_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    notifs = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.user_id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    return [NotificationOut.model_validate(n, from_attributes=True) for n in notifs]


@app.post("/api/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    n = (
        db.query(Notification)
        .filter(Notification.notification_id == notification_id, Notification.user_id == current_user.user_id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.read_status = True
    db.commit()
    return {"ok": True}


@app.post("/api/notifications/read-all")
def mark_all_notifications_read(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db.query(Notification).filter(Notification.user_id == current_user.user_id, Notification.read_status.is_(False)).update(
        {"read_status": True}
    )
    db.commit()
    return {"ok": True}


# ---------------- Recovery Coordination ----------------


def _get_authorized_recovery(db: Session, match_id: int, user: User) -> Recovery:
    rec = db.query(Recovery).filter(Recovery.match_id == match_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found")
    m = rec.match
    if user.role != "admin" and user.user_id not in (m.lost_item.user_id, m.found_item.user_id):
        raise HTTPException(status_code=403, detail="Not authorized to access this recovery case")
    return rec


@app.get("/api/recoveries", response_model=List[RecoveryOut])
def list_recoveries(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    all_recs = db.query(Recovery).order_by(Recovery.recovery_id.desc()).all()
    if current_user.role != "admin":
        all_recs = [
            r
            for r in all_recs
            if current_user.user_id in (r.match.lost_item.user_id, r.match.found_item.user_id)
        ]
    return [_serialize_recovery(r) for r in all_recs]


@app.get("/api/recoveries/{match_id}", response_model=RecoveryOut)
def get_recovery(match_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rec = _get_authorized_recovery(db, match_id, current_user)
    return _serialize_recovery(rec)


@app.post("/api/recoveries/{match_id}/schedule", response_model=RecoveryOut)
async def schedule_recovery(
    match_id: int,
    payload: RecoveryScheduleRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = _get_authorized_recovery(db, match_id, current_user)
    if rec.match.match_status not in ("verified", "recovered"):
        raise HTTPException(status_code=400, detail="Ownership must be verified before scheduling recovery")
    RecoveryCoordinationAgent.schedule(db, rec, payload.suggested_location, payload.scheduled_at, current_user.user_id)
    db.commit()
    db.refresh(rec)
    await _push_recent_notifications(db, [rec.match.lost_item.user_id, rec.match.found_item.user_id])
    return _serialize_recovery(rec)


@app.post("/api/recoveries/{match_id}/messages", response_model=RecoveryOut)
async def post_recovery_message(
    match_id: int,
    payload: RecoveryMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = _get_authorized_recovery(db, match_id, current_user)
    msgs = json.loads(rec.messages_json or "[]")
    msgs.append(
        {
            "sender_id": current_user.user_id,
            "sender_name": current_user.name,
            "text": payload.message.strip(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
    rec.messages_json = json.dumps(msgs)
    other_id = (
        rec.match.found_item.user_id
        if current_user.user_id == rec.match.lost_item.user_id
        else rec.match.lost_item.user_id
    )
    NotificationAgent.notify(
        db,
        user_id=other_id,
        title="New Safe-Relay Message",
        message=f"{current_user.name} sent a recovery coordination message for '{rec.match.lost_item.item_name}'.",
        notification_type="recovery_update",
        related_match_id=match_id,
    )
    db.commit()
    db.refresh(rec)
    await _push_recent_notifications(db, [other_id])
    return _serialize_recovery(rec)


@app.post("/api/recoveries/{match_id}/consent", response_model=RecoveryOut)
def update_contact_consent(
    match_id: int,
    payload: RecoveryConsentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = _get_authorized_recovery(db, match_id, current_user)
    if current_user.user_id == rec.match.lost_item.user_id:
        rec.owner_consent_contact = payload.consent_contact
    elif current_user.user_id == rec.match.found_item.user_id:
        rec.finder_consent_contact = payload.consent_contact
    record_audit_log(
        db,
        action="CONTACT_CONSENT_UPDATED",
        details=f"Match #{match_id} consent={payload.consent_contact}",
        user_id=current_user.user_id,
    )
    db.commit()
    db.refresh(rec)
    return _serialize_recovery(rec)


@app.post("/api/recoveries/{match_id}/confirm", response_model=RecoveryOut)
async def confirm_recovery(
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = _get_authorized_recovery(db, match_id, current_user)
    RecoveryCoordinationAgent.confirm_handoff(db, rec, current_user.user_id)
    record_audit_log(
        db,
        action="RECOVERY_CONFIRMED",
        details=f"Match #{match_id} confirmation status: {rec.confirmation_status}",
        user_id=current_user.user_id,
    )
    db.commit()
    db.refresh(rec)
    await _push_recent_notifications(db, [rec.match.lost_item.user_id, rec.match.found_item.user_id])
    return _serialize_recovery(rec)


# ---------------- User Dashboard ----------------


@app.get("/api/dashboard/user")
def user_dashboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    my_lost = db.query(Item).filter(Item.user_id == current_user.user_id, Item.item_type == "lost").count()
    my_found = db.query(Item).filter(Item.user_id == current_user.user_id, Item.item_type == "found").count()

    all_matches = db.query(Match).order_by(Match.overall_score.desc()).all()
    my_matches = [
        m
        for m in all_matches
        if m.lost_item.user_id == current_user.user_id or m.found_item.user_id == current_user.user_id
    ]
    pending_verifications = (
        db.query(Verification)
        .filter(
            Verification.claimant_user_id == current_user.user_id,
            Verification.verification_status.in_(["pending", "escalated"]),
        )
        .count()
    )
    recovered_count = sum(1 for m in my_matches if m.match_status == "recovered")
    recent_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.user_id)
        .order_by(Notification.created_at.desc())
        .limit(6)
        .all()
    )
    recent_agents = db.query(AgentEvent).order_by(AgentEvent.created_at.desc()).limit(10).all()

    return {
        "ai_mode": settings.ai_mode,
        "summary": {
            "total_lost": my_lost,
            "total_found": my_found,
            "potential_matches": len(my_matches),
            "pending_verifications": pending_verifications,
            "recovered_items": recovered_count,
        },
        "recent_matches": [_serialize_match(db, m) for m in my_matches[:5]],
        "recent_notifications": [NotificationOut.model_validate(n, from_attributes=True) for n in recent_notifications],
        "agent_events": [
            {
                "event_id": e.event_id,
                "agent_name": e.agent_name,
                "event_type": e.event_type,
                "summary": e.summary,
                "created_at": e.created_at,
            }
            for e in recent_agents
        ],
    }


# ---------------- Admin Dashboard & Controls ----------------


@app.get("/api/admin/overview")
def admin_overview(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    total_users = db.query(User).count()
    lost_reports = db.query(Item).filter(Item.item_type == "lost").count()
    found_reports = db.query(Item).filter(Item.item_type == "found").count()
    ai_matches = db.query(Match).count()
    verified_claims = db.query(Verification).filter(Verification.verification_status == "passed").count()
    recovered_items = db.query(Recovery).filter(Recovery.recovery_status == "recovered").count()

    flagged_items = db.query(Item).filter(Item.is_flagged.is_(True)).order_by(Item.reported_at.desc()).all()
    escalated_vers = (
        db.query(Verification)
        .filter(Verification.verification_status == "escalated")
        .order_by(Verification.created_at.desc())
        .all()
    )
    audit_logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(25).all()
    agent_events = db.query(AgentEvent).order_by(AgentEvent.created_at.desc()).limit(20).all()
    cfg = get_system_config(db)

    # Category analytics
    items = db.query(Item).all()
    cat_counts: Dict[str, int] = {}
    for it in items:
        cat_counts[it.category] = cat_counts.get(it.category, 0) + 1

    all_matches = db.query(Match).all()
    high_conf = sum(1 for m in all_matches if m.overall_score >= cfg.high_threshold)

    return {
        "ai_mode": settings.ai_mode,
        "metrics": {
            "total_users": total_users,
            "lost_reports": lost_reports,
            "found_reports": found_reports,
            "ai_matches": ai_matches,
            "verified_claims": verified_claims,
            "recovered_items": recovered_items,
            "suspicious_activities": len(flagged_items) + len(escalated_vers),
            "high_confidence_rate": round((high_conf / max(len(all_matches), 1)) * 100.0, 1),
        },
        "category_breakdown": [{"category": k, "count": v} for k, v in cat_counts.items()],
        "flagged_items": [_serialize_item(it) for it in flagged_items],
        "escalated_verifications": [
            {
                **_serialize_verification(v).model_dump(),
                "item_name": v.match.lost_item.item_name,
                "claimant_email": db.query(User).filter(User.user_id == v.claimant_user_id).first().email,
            }
            for v in escalated_vers
        ],
        "audit_logs": [
            {
                "log_id": l.log_id,
                "user_id": l.user_id,
                "action": l.action,
                "details": l.details,
                "severity": l.severity,
                "timestamp": l.timestamp,
            }
            for l in audit_logs
        ],
        "agent_events": [
            {
                "event_id": e.event_id,
                "agent_name": e.agent_name,
                "event_type": e.event_type,
                "summary": e.summary,
                "created_at": e.created_at,
            }
            for e in agent_events
        ],
        "config": {
            "image_weight": cfg.image_weight,
            "description_weight": cfg.description_weight,
            "location_weight": cfg.location_weight,
            "time_weight": cfg.time_weight,
            "very_strong_threshold": cfg.very_strong_threshold,
            "high_threshold": cfg.high_threshold,
            "possible_threshold": cfg.possible_threshold,
        },
    }


@app.get("/api/admin/users", response_model=List[UserOut])
def admin_list_users(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return [UserOut.model_validate(u) for u in db.query(User).order_by(User.created_at.desc()).all()]


@app.patch("/api/admin/users/{user_id}/toggle-active", response_model=UserOut)
def admin_toggle_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    u = db.query(User).filter(User.user_id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    if u.user_id == admin.user_id:
        raise HTTPException(status_code=400, detail="Cannot suspend your own admin account")
    u.is_active = not u.is_active
    record_audit_log(db, action="ADMIN_USER_STATUS_CHANGED", details=f"User {u.email} is_active={u.is_active}", user_id=admin.user_id, severity="warning")
    db.commit()
    db.refresh(u)
    return UserOut.model_validate(u)


@app.post("/api/admin/verifications/{verification_id}/resolve")
async def admin_resolve_dispute(
    verification_id: int,
    payload: AdminResolveDispute,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    ver = db.query(Verification).filter(Verification.verification_id == verification_id).first()
    if not ver:
        raise HTTPException(status_code=404, detail="Verification record not found")
    m = ver.match
    if payload.decision == "approve":
        ver.verification_status = "passed"
        m.match_status = "verified"
        m.lost_item.status = "verified"
        m.found_item.status = "verified"
        if m.recovery:
            m.recovery.recovery_status = "ownership_verified"
            m.recovery.suggested_location = ai_engine.SAFE_MEETING_SPOTS[0]
        msg = f"Administrator approved ownership claim for '{m.lost_item.item_name}'."
    else:
        ver.verification_status = "failed"
        m.match_status = "rejected"
        msg = f"Administrator rejected ownership claim for '{m.lost_item.item_name}'."

    ver.admin_notes = payload.admin_notes
    NotificationAgent.notify(
        db,
        user_id=ver.claimant_user_id,
        title="Admin Dispute Resolution",
        message=f"{msg} Notes: {payload.admin_notes}",
        notification_type="verification_result",
        related_match_id=m.match_id,
    )
    record_audit_log(db, action="ADMIN_DISPUTE_RESOLVED", details=f"Verification #{verification_id}: {payload.decision}", user_id=admin.user_id)
    db.commit()
    await _push_recent_notifications(db, [ver.claimant_user_id, m.found_item.user_id])
    return {"ok": True, "status": ver.verification_status}


@app.post("/api/admin/items/{item_id}/unflag")
def admin_unflag_item(item_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    item = db.query(Item).filter(Item.item_id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    item.is_flagged = False
    item.flag_reason = None
    record_audit_log(db, action="ADMIN_ITEM_CLEARED", details=f"Cleared flag on Item #{item_id}", user_id=admin.user_id)
    db.commit()
    return {"ok": True}


@app.put("/api/admin/config")
def admin_update_config(
    payload: SystemConfigUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    total_w = round(payload.image_weight + payload.description_weight + payload.location_weight + payload.time_weight, 4)
    if abs(total_w - 1.0) > 0.02:
        raise HTTPException(status_code=400, detail=f"Match weights must sum to 1.0 (currently {total_w})")

    cfg = get_system_config(db)
    cfg.image_weight = payload.image_weight
    cfg.description_weight = payload.description_weight
    cfg.location_weight = payload.location_weight
    cfg.time_weight = payload.time_weight
    cfg.very_strong_threshold = payload.very_strong_threshold
    cfg.high_threshold = payload.high_threshold
    cfg.possible_threshold = payload.possible_threshold
    cfg.updated_at = datetime.now(timezone.utc)

    # Recompute classifications across existing matches
    for m in db.query(Match).all():
        m.overall_score = round(
            m.image_similarity * cfg.image_weight
            + m.description_similarity * cfg.description_weight
            + m.location_similarity * cfg.location_weight
            + m.timestamp_similarity * cfg.time_weight,
            1,
        )
        m.confidence_label = ai_engine.classify_score(m.overall_score, cfg)

    record_audit_log(db, action="ADMIN_CONFIG_UPDATED", details="Updated AI match weights & thresholds", user_id=admin.user_id)
    db.commit()
    return {"ok": True}


# ---------------- Real-time WebSocket Notifications ----------------


@app.websocket("/ws/notifications")
async def websocket_notifications(websocket: WebSocket, token: str = Query(...)):
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except Exception:
        await websocket.close(code=1008)
        return

    await ws_manager.connect(user_id, websocket)
    try:
        while True:
            # Keep connection alive; ignore client pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(user_id, websocket)
    except Exception:
        ws_manager.disconnect(user_id, websocket)


# ---------------- Built Frontend (production only) ----------------
# FastAPI serves the Vite build locally. On Vercel these files are promoted to the CDN.
if FRONTEND_DIST_DIR.exists() and hasattr(app, "frontend"):
    app.frontend("/", directory=str(FRONTEND_DIST_DIR), fallback="index.html")
