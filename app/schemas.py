from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from typing import Optional, List, Dict, Any

# ==============================================================================
# SKEMA PENGGUNA & AUTENTIKASI (UC-001, UC-002, UC-005, UC-006)
# ==============================================================================

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str = Field(..., min_length=2, max_length=100)
    position: Optional[str] = "ST - Striker"
    playstyle: Optional[str] = "Complete Forward"
    country: Optional[str] = "Indonesia"
    bio: Optional[str] = "Pemain sepakbola amatir bersemangat tinggi."

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    full_name: str
    role: str
    tier: str

class UserProfileResponse(BaseModel):
    id: int
    email: str
    full_name: str
    profile_picture: Optional[str]
    position: Optional[str]
    playstyle: Optional[str] = None
    country: Optional[str]
    bio: Optional[str]
    tier: str
    subscription_expires_at: Optional[datetime] = None
    last_paid_tier: Optional[str] = None
    subscription_expired_notice: Optional[str] = None
    recommended_tier: Optional[str] = None
    role: str
    is_verified: Optional[int] = 1
    requires_verification: Optional[bool] = False
    dev_verification_token: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class VerifyEmailRequest(BaseModel):
    email: EmailStr
    otp: str = Field(..., min_length=5, max_length=10)


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    position: Optional[str] = None
    playstyle: Optional[str] = None
    country: Optional[str] = None
    bio: Optional[str] = None
    profile_picture: Optional[str] = None


# ==============================================================================
# SKEMA METRIK KUSTOM (UC-018, UC-019, FR-014, FR-021)
# ==============================================================================

class CustomMetricCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    unit: Optional[str] = Field(default=None, max_length=30)

class CustomMetricResponse(BaseModel):
    id: int
    name: str
    unit: str
    created_at: datetime

    class Config:
        from_attributes = True



# ==============================================================================
# SKEMA DATA PERTANDINGAN (UC-014, UC-015, UC-016, UC-017)
# ==============================================================================

class MetricValueInput(BaseModel):
    metric_id: int
    value: float

class MetricValueResponse(BaseModel):
    metric_id: int
    metric_name: str
    unit: str
    value: float

class MatchCreate(BaseModel):
    match_date: str = Field(..., description="Format YYYY-MM-DD")
    match_time: Optional[str] = Field(default="15:30", description="Waktu kick-off format HH:MM")
    team_name: Optional[str] = Field(default="Tim Anda", description="Nama tim/klub Anda")
    opponent: str = Field(..., min_length=2, max_length=100)
    score_home: int = Field(default=0, ge=0)
    score_away: int = Field(default=0, ge=0)
    position: str = Field(..., min_length=2, max_length=50)
    minutes_played: int = Field(default=90, ge=1, le=120)
    goals: int = Field(default=0, ge=0)
    assists: int = Field(default=0, ge=0)
    yellow_cards: int = Field(default=0, ge=0, le=2)
    red_cards: int = Field(default=0, ge=0, le=1)
    memorable_moment: Optional[str] = ""
    narrative_language: Optional[str] = None
    custom_metrics: Optional[List[MetricValueInput]] = []

class MatchUpdate(BaseModel):
    match_date: Optional[str] = None
    match_time: Optional[str] = None
    team_name: Optional[str] = None
    opponent: Optional[str] = Field(default=None, min_length=2, max_length=100)
    score_home: Optional[int] = Field(default=None, ge=0)
    score_away: Optional[int] = Field(default=None, ge=0)
    position: Optional[str] = Field(default=None, min_length=2, max_length=50)
    minutes_played: Optional[int] = Field(default=None, ge=1, le=120)
    goals: Optional[int] = Field(default=None, ge=0)
    assists: Optional[int] = Field(default=None, ge=0)
    yellow_cards: Optional[int] = Field(default=None, ge=0, le=2)
    red_cards: Optional[int] = Field(default=None, ge=0, le=1)
    memorable_moment: Optional[str] = None
    narrative_language: Optional[str] = None
    custom_metrics: Optional[List[MetricValueInput]] = None

class MatchResponse(BaseModel):
    id: int
    match_date: str
    match_time: Optional[str] = "15:30"
    team_name: Optional[str]
    opponent: str
    score_home: int
    score_away: int
    position: str
    minutes_played: int
    goals: int
    assists: int
    yellow_cards: int
    red_cards: int
    memorable_moment: Optional[str]
    created_at: datetime
    custom_metrics: List[MetricValueResponse] = []

    class Config:
        from_attributes = True



# ==============================================================================
# SKEMA STORY & HISTORI (UC-020, UC-021, UC-022, UC-023, UC-024, UC-025)
# ==============================================================================

class StoryGenerateRequest(BaseModel):
    match_id: int
    narrative_style: str = "Dramatis"
    language: str = "Indonesia"

class SeasonReviewRequest(BaseModel):
    season_name: Optional[str] = "Musim 2026"
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    narrative_style: str = "Dramatis"
    language: str = "Indonesia"


class FootballDiaryGenerateRequest(BaseModel):
    player_id: int
    season: Optional[str] = "all"
    narrative_style: str = "Dramatis"
    language: str = "Indonesia"


class ClubStoryGenerateRequest(BaseModel):
    club_id: int
    season_name: Optional[str] = "Musim 2025/2026"
    include_match_aggregation: bool = False
    narrative_style: str = "Formal"
    language: str = "Indonesia"


class ClubCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    league: Optional[str] = ""
    country: Optional[str] = "Indonesia"
    founded_year: Optional[int] = None
    stadium: Optional[str] = ""
    history_summary: Optional[str] = ""
    trophies: Optional[str] = ""
    key_moments: Optional[str] = ""
    key_squad: Optional[str] = ""
    season_record: Optional[str] = ""


class ClubItemResponse(BaseModel):
    id: int
    name: str
    league: Optional[str] = None
    country: Optional[str] = None
    founded_year: Optional[int] = None
    stadium: Optional[str] = None
    history_summary: Optional[str] = None
    trophies: Optional[str] = None
    key_moments: Optional[str] = None
    key_squad: Optional[str] = None
    season_record: Optional[str] = None

    class Config:
        from_attributes = True


class ClubMatchCreateRequest(BaseModel):
    match_date: str
    opponent: str = Field(..., min_length=2, max_length=120)
    score_home: int = Field(default=0, ge=0)
    score_away: int = Field(default=0, ge=0)
    competition: Optional[str] = "Liga"
    notes: Optional[str] = ""


class ClubMatchResponse(BaseModel):
    id: int
    club_id: int
    match_date: str
    opponent: str
    score_home: int
    score_away: int
    competition: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class StoryShareResponse(BaseModel):
    story_id: int
    title: str
    share_url: str
    app_share_url: Optional[str] = None
    static_storage_url: Optional[str] = None
    message: str

class StoryResponse(BaseModel):
    id: int
    story_type: str
    title: str
    content: str
    narrative_style: str
    language: str
    match_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class VideoSceneItem(BaseModel):
    scene_number: int
    scene_title: str
    duration_sec: int = Field(default=8, ge=2, le=30)
    on_screen_text: str
    voiceover: str
    visual_cue: str


class VideoScriptGenerateRequest(BaseModel):
    aspect_ratio: str = Field(default="9:16")  # 9:16 atau 16:9
    target_duration: int = Field(default=60, ge=15, le=120)
    video_style: str = Field(default="Dramatis")  # Dramatis, Taktis, Santai


class VideoScriptResponse(BaseModel):
    id: int
    story_id: int
    title: str
    aspect_ratio: str
    target_duration: int
    video_style: str
    language: str
    scenes: List[VideoSceneItem]
    used_quota: int = 0
    quota_limit: Optional[int] = None
    created_at: datetime


class VideoScriptListResponse(BaseModel):
    used_quota: int
    quota_limit: Optional[int] = None
    scripts: List[VideoScriptResponse] = []



# ==============================================================================
# SKEMA ADMIN & MONITORING SISTEM (UC-026, UC-027, FR-022, NFR-004, NFR-013)
# ==============================================================================

class AdminUserResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    tier: str
    status: str
    position: Optional[str] = None
    country: Optional[str] = None
    bio: Optional[str] = None
    profile_picture: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True



class AdminActivityLogResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    user_email: Optional[str] = None
    user_name: Optional[str] = None
    activity_type: str
    description: str
    timestamp: datetime

# ==============================================================================
# SKEMA PENCARIAN PEMAIN PROFESIONAL
# ==============================================================================

class PlayerSearchItem(BaseModel):
    id: int
    name: str
    club: Optional[str] = None
    position: Optional[str] = None
    nationality: Optional[str] = None
    age: Optional[int] = None
    market_value: Optional[str] = None
    photo_url: Optional[str] = None
    source: str = "cache"  # "cache" atau "scraping"

    class Config:
        from_attributes = True



class PlayerSearchResponse(BaseModel):
    query: str
    source: str  # "cache", "scraping", "empty", atau "timeout"
    message: Optional[str] = None
    results: List[PlayerSearchItem] = []


    class Config:
        from_attributes = True


class PlayerManualCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    club: Optional[str] = "Free Agent"
    position: Optional[str] = "Forward"
    nationality: Optional[str] = "Indonesia"
    age: Optional[int] = Field(default=24, ge=14, le=55)
    market_value: Optional[str] = "-"


# ==============================================================================
# SKEMA PROFIL PEMAIN PROFESIONAL & DATA TAMBAHAN (UC-010 & UC-011)
# ==============================================================================

class PlayerSeasonStatItem(BaseModel):
    season: str
    club: Optional[str] = None
    appearances: int = 0
    goals: int = 0
    assists: int = 0
    minutes: int = 0
    yellow_cards: Optional[int] = None
    red_cards: Optional[int] = None
    clean_sheets: Optional[int] = None
    goals_conceded: Optional[int] = None
    key_passes: Optional[int] = None
    tackles: Optional[int] = None
    interceptions: Optional[int] = None
    shots_on_target: Optional[int] = None
    dribbles_success: Optional[int] = None
    saves: Optional[int] = None
    xg: Optional[float] = None
    xa: Optional[float] = None
    rating: Optional[float] = None


class PlayerCustomStatCreate(BaseModel):
    metric_name: str
    metric_value: str
    season: Optional[str] = "Semua Musim"


class PlayerCustomStatResponse(BaseModel):
    id: int
    player_id: int
    season: str
    metric_name: str
    metric_value: float
    unit: Optional[str] = "kali"
    created_at: datetime

    class Config:
        from_attributes = True


# ==============================================================================
# SKEMA LANGGANAN & PEMBAYARAN MIDTRANS SANDBOX (UC-007 & UC-008)
# ==============================================================================

class SubscriptionPlanItem(BaseModel):
    tier: str
    name: str
    price_idr: int
    price_usd: float
    target_audience: str
    features: List[str]


class SubscriptionCheckoutRequest(BaseModel):
    target_tier: str = Field(..., description="Premium atau Tim")
    payment_method: str = Field(default="qris", description="qris, virtual_account, gopay, atau credit_card")
    bank: Optional[str] = Field(default="bca", description="Bank untuk Virtual Account: bca, bni, bri")


class SubscriptionTransactionResponse(BaseModel):
    order_id: str
    target_tier: str
    amount_idr: int
    amount_usd: float
    payment_method: str
    payment_instruction: Optional[str] = None
    qr_code_url: Optional[str] = None
    va_number: Optional[str] = None
    snap_redirect_url: Optional[str] = None
    status: str
    midtrans_mode: str
    email_notified: bool = False
    message: str


class MidtransWebhookRequest(BaseModel):
    order_id: str
    transaction_status: str  # settlement, pending, expire, deny, cancel
    status_code: Optional[str] = None
    gross_amount: Optional[str] = None
    signature_key: Optional[str] = None


# ==============================================================================
# SKEMA RESET PASSWORD (UC-004 & FR-004)
# ==============================================================================

class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordConfirmRequest(BaseModel):
    token: str
    new_password: str


class PlayerProfileDetailResponse(BaseModel):
    id: int
    name: str
    club: Optional[str] = None
    position: Optional[str] = None
    nationality: Optional[str] = None
    age: Optional[int] = None
    market_value: Optional[str] = None
    photo_url: Optional[str] = None
    transfermarkt_available: bool = True
    fbref_available: bool = True
    selected_season: str = "all"
    available_seasons: List[str] = []
    season_stats: List[PlayerSeasonStatItem] = []
    custom_stats: List[PlayerCustomStatResponse] = []



class PlayerMatchSpotlightRequest(BaseModel):
    player_id: int
    opponent: str = Field(..., min_length=2, max_length=120)
    venue: str = "Home"  # Home (Kandang) atau Away (Tandang)
    competition: Optional[str] = "Liga"
    match_date: Optional[str] = None
    score_team: int = Field(default=0, ge=0)
    score_opponent: int = Field(default=0, ge=0)
    minutes_played: int = Field(default=90, ge=1, le=120)
    goals: int = Field(default=0, ge=0)
    assists: int = Field(default=0, ge=0)
    key_moment: Optional[str] = ""
    narrative_style: str = "Formal"
    language: str = "Indonesia"
