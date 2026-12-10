from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")
    phone_masked = Column(String(40), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    reset_token = Column(String(128), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    items = relationship("Item", back_populates="owner", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user")

    __table_args__ = (
        CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
    )


class Item(Base):
    __tablename__ = "items"

    item_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    item_type = Column(String(10), nullable=False, index=True)  # 'lost' or 'found'
    item_name = Column(String(160), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    description = Column(Text, nullable=False)
    image_url = Column(String(500), nullable=True)
    brand = Column(String(80), nullable=True)
    color = Column(String(60), nullable=True)
    distinctive_features = Column(Text, nullable=True)
    private_verification_notes = Column(Text, nullable=True)  # Encrypted/hidden from claimants
    location = Column(String(255), nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    contact_preference = Column(String(80), nullable=False, default="in_app_relay")
    reported_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    item_date = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    status = Column(String(30), nullable=False, default="active", index=True)

    # AI-extracted structured metadata and embeddings
    ai_attributes_json = Column(Text, nullable=True)
    embedding_json = Column(Text, nullable=True)
    image_signature_json = Column(Text, nullable=True)
    is_flagged = Column(Boolean, nullable=False, default=False)
    flag_reason = Column(Text, nullable=True)

    owner = relationship("User", back_populates="items")
    lost_matches = relationship(
        "Match", foreign_keys="Match.lost_item_id", back_populates="lost_item", cascade="all, delete-orphan"
    )
    found_matches = relationship(
        "Match", foreign_keys="Match.found_item_id", back_populates="found_item", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("item_type IN ('lost', 'found')", name="ck_items_type"),
        Index("ix_items_type_status", "item_type", "status"),
    )


class Match(Base):
    __tablename__ = "matches"

    match_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    lost_item_id = Column(Integer, ForeignKey("items.item_id", ondelete="CASCADE"), nullable=False, index=True)
    found_item_id = Column(Integer, ForeignKey("items.item_id", ondelete="CASCADE"), nullable=False, index=True)
    image_similarity = Column(Float, nullable=False, default=0.0)
    description_similarity = Column(Float, nullable=False, default=0.0)
    location_similarity = Column(Float, nullable=False, default=0.0)
    timestamp_similarity = Column(Float, nullable=False, default=0.0)
    overall_score = Column(Float, nullable=False, default=0.0, index=True)
    confidence_label = Column(String(50), nullable=False, default="Low Confidence")
    match_status = Column(String(40), nullable=False, default="pending", index=True)
    ai_explanation = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    lost_item = relationship("Item", foreign_keys=[lost_item_id], back_populates="lost_matches")
    found_item = relationship("Item", foreign_keys=[found_item_id], back_populates="found_matches")
    verifications = relationship("Verification", back_populates="match", cascade="all, delete-orphan")
    recovery = relationship("Recovery", back_populates="match", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("lost_item_id", "found_item_id", name="uq_match_lost_found"),
    )


class Verification(Base):
    __tablename__ = "verifications"

    verification_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.match_id", ondelete="CASCADE"), nullable=False, index=True)
    claimant_user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    questions = Column(Text, nullable=False)  # JSON list of {id, question, hint}
    encrypted_answers = Column(Text, nullable=False)  # Fernet-encrypted JSON
    submitted_answers = Column(Text, nullable=True)  # JSON list
    evaluation_score = Column(Float, nullable=True)
    verification_status = Column(String(30), nullable=False, default="pending", index=True)
    attempts = Column(Integer, nullable=False, default=0)
    ai_reasoning = Column(Text, nullable=True)
    admin_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    match = relationship("Match", back_populates="verifications")


class Notification(Base):
    __tablename__ = "notifications"

    notification_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False, default="FindIt AI Update")
    message = Column(Text, nullable=False)
    notification_type = Column(String(40), nullable=False, default="info", index=True)
    related_match_id = Column(Integer, nullable=True)
    read_status = Column(Boolean, nullable=False, default=False, index=True)
    channel = Column(String(40), nullable=False, default="in_app")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    user = relationship("User", back_populates="notifications")


class Recovery(Base):
    __tablename__ = "recoveries"

    recovery_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.match_id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    recovery_status = Column(String(40), nullable=False, default="match_identified", index=True)
    suggested_location = Column(String(255), nullable=True)
    meeting_spot_options_json = Column(Text, nullable=True)
    scheduled_at = Column(DateTime(timezone=True), nullable=True)
    owner_consent_contact = Column(Boolean, nullable=False, default=False)
    finder_consent_contact = Column(Boolean, nullable=False, default=False)
    owner_confirmed = Column(Boolean, nullable=False, default=False)
    finder_confirmed = Column(Boolean, nullable=False, default=False)
    confirmation_status = Column(String(40), nullable=False, default="pending")
    messages_json = Column(Text, nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    match = relationship("Match", back_populates="recovery")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    log_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(120), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    details = Column(Text, nullable=True)
    severity = Column(String(20), nullable=False, default="info")

    user = relationship("User", back_populates="audit_logs")


class StoredFile(Base):
    """Uploaded images kept in the database so they survive on stateless serverless instances."""

    __tablename__ = "stored_files"

    file_id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), unique=True, nullable=False, index=True)
    content_type = Column(String(100), nullable=False, default="image/png")
    data = Column(LargeBinary, nullable=False)
    size_bytes = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class SystemConfig(Base):
    __tablename__ = "system_config"

    config_id = Column(Integer, primary_key=True, autoincrement=True)
    image_weight = Column(Float, nullable=False, default=0.35)
    description_weight = Column(Float, nullable=False, default=0.30)
    location_weight = Column(Float, nullable=False, default=0.20)
    time_weight = Column(Float, nullable=False, default=0.15)
    very_strong_threshold = Column(Float, nullable=False, default=90.0)
    high_threshold = Column(Float, nullable=False, default=75.0)
    possible_threshold = Column(Float, nullable=False, default=50.0)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class AgentEvent(Base):
    __tablename__ = "agent_events"

    event_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    agent_name = Column(String(80), nullable=False, index=True)
    event_type = Column(String(60), nullable=False)
    summary = Column(String(255), nullable=False)
    details_json = Column(Text, nullable=True)
    related_item_id = Column(Integer, nullable=True)
    related_match_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
