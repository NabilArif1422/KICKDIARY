from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, JSON

class User(Base):
    """
    Data Pengguna (D1) - Sesuai SDD Bab III Poin 3.3 & SRS FR-001 s.d. FR-005.
    Menyimpan profil pengguna, kredensial terenkripsi bcrypt, tier langganan, dan RBAC role.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    profile_picture = Column(String(500), nullable=True)
    position = Column(String(50), nullable=True, default="ST - Striker")
    playstyle = Column(String(80), nullable=True, default="Complete Forward")
    country = Column(String(50), nullable=True, default="Indonesia")
    bio = Column(Text, nullable=True, default="Pemain sepakbola amatir bersemangat tinggi.")
    tier = Column(String(20), default="Free", nullable=False)  # Free, Premium, Tim
    subscription_expires_at = Column(DateTime, nullable=True)  # Masa aktif 30 hari paket berbayar
    last_paid_tier = Column(String(20), nullable=True)  # Paket terakhir untuk rekomendasi perpanjangan
    expiry_notified = Column(Integer, default=0, nullable=False)  # 1 jika email & notif masa habis sudah dikirim
    failed_login_attempts = Column(Integer, default=0, nullable=False)  # Counter gagal login (maks 3x)
    locked_until = Column(DateTime, nullable=True)  # Batas waktu kunci 5 menit jika 3x gagal login
    role = Column(String(20), default="User", nullable=False)  # User, Admin (NFR-004 RBAC)
    is_verified = Column(Integer, default=1, nullable=False)  # 1=Terverifikasi, 0=Menunggu OTP email registrasi
    status = Column(String(20), default="Active", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    matches = relationship("Match", back_populates="user", cascade="all, delete-orphan")
    custom_metrics = relationship("CustomMetric", back_populates="user", cascade="all, delete-orphan")
    stories = relationship("Story", back_populates="user", cascade="all, delete-orphan")
    activity_logs = relationship("ActivityLog", back_populates="user")


class CustomMetric(Base):
    """
    Data Metrik Kustom (D4) - Sesuai SDD Bab III & SRS FR-014, FR-021.
    Menyimpan metrik buatan user (misal: Pelanggaran, Sprint, Akurasi Umpan).
    """
    __tablename__ = "custom_metrics"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    unit = Column(String(30), nullable=True, default="kali")
    is_active = Column(Integer, default=1, nullable=False)  # 1=Aktif di form baru, 0=Dihapus (histori tetap aman sesuai FR-021)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="custom_metrics")
    metric_values = relationship("MatchMetricValue", back_populates="metric", cascade="all, delete-orphan")


class Match(Base):
    """
    Data Pertandingan (D3) - Sesuai SDD Bab III & SRS FR-013, FR-014.
    Menyimpan data pertandingan Mode 2 Custom Player.
    """
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    match_date = Column(String(20), nullable=False)  # format: YYYY-MM-DD
    match_time = Column(String(10), nullable=True, default="15:30")  # format: HH:MM
    team_name = Column(String(100), default="Tim Anda", nullable=True)
    opponent = Column(String(100), nullable=False)
    score_home = Column(Integer, default=0, nullable=False)

    score_away = Column(Integer, default=0, nullable=False)
    position = Column(String(50), nullable=False)
    minutes_played = Column(Integer, default=90, nullable=False)
    goals = Column(Integer, default=0, nullable=False)
    assists = Column(Integer, default=0, nullable=False)
    yellow_cards = Column(Integer, default=0, nullable=False)
    red_cards = Column(Integer, default=0, nullable=False)
    memorable_moment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="matches")
    metric_values = relationship("MatchMetricValue", back_populates="match", cascade="all, delete-orphan")
    stories = relationship("Story", back_populates="match")


class MatchMetricValue(Base):
    """
    Data Nilai Metrik Pertandingan (D5) - Sesuai SDD Bab III Poin 3.3.
    Relasi many-to-many nilai metrik kustom per pertandingan.
    """
    __tablename__ = "match_metric_values"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("matches.id", ondelete="CASCADE"), nullable=False)
    metric_id = Column(Integer, ForeignKey("custom_metrics.id", ondelete="CASCADE"), nullable=False)
    value = Column(Float, nullable=False, default=0.0)

    # Relationships
    match = relationship("Match", back_populates="metric_values")
    metric = relationship("CustomMetric", back_populates="metric_values")


class Story(Base):
    """
    Data Story (D2) - Sesuai SDD Bab III & SRS FR-017, FR-020, NFR-007.
    Menyimpan hasil generate AI yang bersifat final.
    """
    __tablename__ = "stories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    story_type = Column(String(50), default="Match Story", nullable=False)  # Match Story, Football Diary, dll.
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    narrative_style = Column(String(30), default="Dramatis", nullable=False)  # Dramatis, Formal, Santai
    language = Column(String(20), default="Indonesia", nullable=False)  # Indonesia, English
    match_id = Column(Integer, ForeignKey("matches.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="stories")
    match = relationship("Match", back_populates="stories")


class ActivityLog(Base):
    """
    Data Log Aktivitas (D10) - Sesuai SDD Bab III Poin 3.3 & SRS FR-022, NFR-013.
    Mencatat histori aktivitas sistem untuk audit dan monitoring Admin.
    """
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    activity_type = Column(String(50), nullable=False)  # REGISTER, LOGIN, LOGOUT, GENERATE_STORY, dll.
    description = Column(String(255), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
 # Relationships
    user = relationship("User", back_populates="activity_logs")


class PlayerCache(Base):
    """
    Data Pemain Cache (D6) - Menyimpan hasil scraping identitas & statistik pemain
    dari Transfermarkt dan FBRef agar pencarian berikutnya lebih cepat.
    """
    __tablename__ = "players_cache"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), index=True, nullable=False)
    club = Column(String(150), nullable=True)
    position = Column(String(80), nullable=True)
    nationality = Column(String(80), nullable=True)
    age = Column(Integer, nullable=True)
    market_value = Column(String(80), nullable=True)
    photo_url = Column(String(500), nullable=True)
    transfermarkt_url = Column(String(500), nullable=True)
    fbref_url = Column(String(500), nullable=True)
    stats_json = Column(JSON, nullable=True)
    cached_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    custom_stats = relationship("PlayerCustomStat", back_populates="player", cascade="all, delete-orphan")


class PlayerCustomStat(Base):
    """
    Data Tambahan Pemain (D8) - Sesuai SDD Bab III Poin 3.3 & SRS UC-011, FR-010.
    Menyimpan data statistik manual yang ditambahkan pengguna secara inline pada profil pemain profesional.
    """
    __tablename__ = "player_custom_stats"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players_cache.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    season = Column(String(30), default="Semua Musim", nullable=False)
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, nullable=False)
    unit = Column(String(30), default="kali", nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    player = relationship("PlayerCache", back_populates="custom_stats")


class ClubCache(Base):
    """
    Data Klub Cache & Statistik Musim Klub (D7) - Sesuai SDD Bab III Poin 3.3 & SRS UC-013, FR-012.
    Menyimpan data klub resmi hasil cache/scraping (sejarah, trofi, momen penting, skuad, statistik musim)
    serta mendukung penambahan klub & statistik musim manual oleh pengguna paket Tim (Klub & Media Massa).
    """
    __tablename__ = "clubs_cache"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), index=True, nullable=False)
    league = Column(String(120), nullable=True)
    country = Column(String(80), nullable=True)
    founded_year = Column(Integer, nullable=True)
    stadium = Column(String(150), nullable=True)
    history_summary = Column(Text, nullable=True)
    trophies = Column(Text, nullable=True)
    key_moments = Column(Text, nullable=True)
    key_squad = Column(Text, nullable=True)
    season_record = Column(String(150), nullable=True)
    cached_at = Column(DateTime, default=datetime.utcnow)


class ClubMatch(Base):
    """
    Catatan Pertandingan Khusus Klub (Terpisah dari Karir Amatir 'matches') untuk Studio Klub Paket Tim (UC-013).
    """
    __tablename__ = "club_matches"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    club_id = Column(Integer, ForeignKey("clubs_cache.id", ondelete="CASCADE"), nullable=False)
    match_date = Column(String(20), nullable=False)
    opponent = Column(String(120), nullable=False)
    score_home = Column(Integer, default=0, nullable=False)
    score_away = Column(Integer, default=0, nullable=False)
    competition = Column(String(100), nullable=True, default="Liga")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class SubscriptionTransaction(Base):
    """
    Data Langganan dan Pembayaran (D9) - Sesuai SDD Bab III Poin 3.3 & SRS UC-007, UC-008, FR-006, FR-007.
    Menyimpan riwayat transaksi pembayaran Midtrans, metode pembayaran, instruksi QRIS/VA, status, dan log email.
    """
    __tablename__ = "subscription_transactions"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(100), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    target_tier = Column(String(20), nullable=False)  # Premium / Tim
    amount_idr = Column(Integer, nullable=False)
    amount_usd = Column(Float, nullable=False)
    payment_method = Column(String(40), nullable=False)  # qris / bank_transfer / gopay / credit_card
    payment_instruction = Column(Text, nullable=True)
    qr_code_url = Column(String(500), nullable=True)
    va_number = Column(String(80), nullable=True)
    snap_redirect_url = Column(String(500), nullable=True)
    status = Column(String(20), default="PENDING", nullable=False)  # PENDING, SETTLEMENT, EXPIRED, FAILED
    midtrans_mode = Column(String(30), default="sandbox_emulator", nullable=False)
    email_notified = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RevokedToken(Base):
    """
    Daftar Token JWT yang telah dicabut saat Logout (UC-003 & NFR-003).
    """
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(512), unique=True, index=True, nullable=False)
    revoked_at = Column(DateTime, default=datetime.utcnow)


class PasswordResetToken(Base):
    """
    Token Reset Password berbatas waktu (UC-004 & FR-004).
    """
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token = Column(String(128), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class EmailVerificationToken(Base):
    """
    Token OTP 5 digit Verifikasi Email saat Registrasi (SOP OWASP Auth & Penguatan UC-001).
    Disimpan sebagai hash SHA-256 dengan masa berlaku 15 menit.
    """
    __tablename__ = "email_verification_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token = Column(String(128), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class VideoScript(Base):
    """
    Naskah Video Terstruktur (Storyboard JSON siap-Remotion) hasil konversi dari Story (Bab 6.19).
    Kuota paket Free dibatasi maksimal 3x generate; paket Premium & Tim tanpa batas.
    """
    __tablename__ = "video_scripts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    story_id = Column(Integer, ForeignKey("stories.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    aspect_ratio = Column(String(16), default="9:16", nullable=False)  # 9:16 atau 16:9
    target_duration = Column(Integer, default=45, nullable=False)  # 30, 60, 90 detik
    video_style = Column(String(40), default="Dramatis", nullable=False)  # Dramatis, Taktis, Santai
    language = Column(String(20), default="Indonesia", nullable=False)
    scenes_json = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
