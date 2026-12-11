from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "KICKDIARY API"
    VERSION: str = "1.0.0"
    
    # Database
    DATABASE_URL: str = "sqlite:///./kickdiary.db"
    
    # Keamanan & JWT
    SECRET_KEY: str = "kickdiary_secret_jwt_key_2026_ippl_secure_super_safe"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,http://127.0.0.1:8000"

    # Bootstrap Admin Awal via Environment Variable (SOP Produksi — tanpa password hardcoded di kode)
    INITIAL_ADMIN_EMAIL: Optional[str] = None
    INITIAL_ADMIN_PASSWORD: Optional[str] = None
    INITIAL_ADMIN_NAME: str = "Administrator KickDiary"

    # Cloud Object Storage (Cloudinary — SDD UC-006, UC-024, UC-025)
    CLOUDINARY_CLOUD_NAME: Optional[str] = None
    CLOUDINARY_API_KEY: Optional[str] = None
    CLOUDINARY_API_SECRET: Optional[str] = None
    
    # Google AI Gemini & OpenRouter Multi-Model Fallback
    GEMINI_API_KEY: Optional[str] = None
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_MODELS: str = "google/gemma-4-31b-it:free,google/gemma-4-26b-a4b-it:free,openrouter/free"

    # Midtrans Sandbox / Payment Gateway (UC-007 & UC-008)
    MIDTRANS_SERVER_KEY: Optional[str] = None
    MIDTRANS_CLIENT_KEY: Optional[str] = None
    MIDTRANS_IS_PRODUCTION: bool = False

    # Gmail SMTP & Resend API untuk Reset Password & Notifikasi Email (UC-004 & FR-007)
    RESEND_API_KEY: Optional[str] = None
    RESEND_FROM_EMAIL: str = "KICKDIARY <onboarding@resend.dev>"
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_EMAIL: Optional[str] = None
    SMTP_APP_PASSWORD: Optional[str] = None

    # API-Football (v3.football.api-sports.io — statistik taktis per posisi & fallback)
    API_FOOTBALL_KEY: Optional[str] = None
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
