from datetime import datetime
from typing import Annotated, Any, Dict, List, Optional
from pydantic import BaseModel, Field

ValidEmail = Annotated[str, Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=255)]


class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: ValidEmail
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: ValidEmail
    password: str


class ForgotPasswordRequest(BaseModel):
    email: ValidEmail


class ResetPasswordRequest(BaseModel):
    email: ValidEmail
    reset_token: str
    new_password: str = Field(..., min_length=6, max_length=128)


class UserOut(BaseModel):
    user_id: int
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ItemCreate(BaseModel):
    item_type: str = Field(..., pattern="^(lost|found)$")
    item_name: str = Field(..., min_length=2, max_length=160)
    category: str = Field(..., min_length=2, max_length=80)
    description: str = Field(..., min_length=8, max_length=4000)
    image_url: Optional[str] = None
    brand: Optional[str] = None
    color: Optional[str] = None
    distinctive_features: Optional[str] = None
    private_verification_notes: Optional[str] = None
    location: str = Field(..., min_length=2, max_length=255)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_preference: str = "in_app_relay"
    item_date: Optional[datetime] = None


class ItemOut(BaseModel):
    item_id: int
    user_id: int
    reporter_name: Optional[str] = None
    item_type: str
    item_name: str
    category: str
    description: str
    image_url: Optional[str] = None
    brand: Optional[str] = None
    color: Optional[str] = None
    distinctive_features: Optional[str] = None
    location: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_preference: str
    reported_at: datetime
    item_date: datetime
    status: str
    ai_attributes: Optional[Dict[str, Any]] = None
    is_flagged: bool = False
    flag_reason: Optional[str] = None


class MatchItemBrief(BaseModel):
    item_id: int
    user_id: int
    reporter_name: str
    item_type: str
    item_name: str
    category: str
    description: str
    image_url: Optional[str] = None
    brand: Optional[str] = None
    color: Optional[str] = None
    distinctive_features: Optional[str] = None
    location: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    item_date: datetime
    status: str


class MatchOut(BaseModel):
    match_id: int
    lost_item_id: int
    found_item_id: int
    image_similarity: float
    description_similarity: float
    location_similarity: float
    timestamp_similarity: float
    overall_score: float
    confidence_label: str
    match_status: str
    ai_explanation: Optional[str] = None
    ai_mode: str = "simulated"
    created_at: datetime
    lost_item: MatchItemBrief
    found_item: MatchItemBrief
    verification_status: Optional[str] = None
    recovery_status: Optional[str] = None


class VerificationQuestion(BaseModel):
    id: str
    question: str
    hint: Optional[str] = None


class VerificationAnswerItem(BaseModel):
    id: str
    answer: str = Field(..., min_length=1, max_length=500)


class VerificationSubmit(BaseModel):
    answers: List[VerificationAnswerItem]


class VerificationOut(BaseModel):
    verification_id: int
    match_id: int
    claimant_user_id: int
    questions: List[VerificationQuestion]
    verification_status: str
    evaluation_score: Optional[float] = None
    attempts: int
    ai_reasoning: Optional[str] = None
    admin_notes: Optional[str] = None
    created_at: datetime


class NotificationOut(BaseModel):
    notification_id: int
    user_id: int
    title: str
    message: str
    notification_type: str
    related_match_id: Optional[int] = None
    read_status: bool
    channel: str
    created_at: datetime


class RecoveryScheduleRequest(BaseModel):
    suggested_location: str = Field(..., min_length=3, max_length=255)
    scheduled_at: datetime


class RecoveryMessageCreate(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)


class RecoveryConsentRequest(BaseModel):
    consent_contact: bool


class RecoveryOut(BaseModel):
    recovery_id: int
    match_id: int
    recovery_status: str
    suggested_location: Optional[str] = None
    meeting_spot_options: List[str] = []
    scheduled_at: Optional[datetime] = None
    owner_consent_contact: bool
    finder_consent_contact: bool
    owner_confirmed: bool
    finder_confirmed: bool
    confirmation_status: str
    messages: List[Dict[str, Any]] = []
    shared_contacts: Optional[Dict[str, str]] = None
    completed_at: Optional[datetime] = None
    lost_item: Optional[MatchItemBrief] = None
    found_item: Optional[MatchItemBrief] = None


class SystemConfigUpdate(BaseModel):
    image_weight: float = Field(..., ge=0.0, le=1.0)
    description_weight: float = Field(..., ge=0.0, le=1.0)
    location_weight: float = Field(..., ge=0.0, le=1.0)
    time_weight: float = Field(..., ge=0.0, le=1.0)
    very_strong_threshold: float = Field(..., ge=50.0, le=100.0)
    high_threshold: float = Field(..., ge=30.0, le=99.0)
    possible_threshold: float = Field(..., ge=10.0, le=90.0)


class AdminResolveDispute(BaseModel):
    decision: str = Field(..., pattern="^(approve|reject)$")
    admin_notes: str = Field(..., min_length=3, max_length=1000)
