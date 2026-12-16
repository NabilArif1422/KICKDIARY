from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from sqlalchemy import text
from sqlalchemy.orm import Session
from app.config import settings
from app.database import engine, Base
from app.models import User, PlayerCache, ClubCache, ClubMatch, SubscriptionTransaction, RevokedToken, PasswordResetToken, EmailVerificationToken, VideoScript
from app.security import hash_password
from app.routers import auth_router, match_router, story_router, admin_router, player_router, club_router, subscription_router

# Inisialisasi tabel database saat aplikasi dimulai
Base.metadata.create_all(bind=engine)

# Pastikan kolom tambahan tersedia pada database lama (khusus SQLite lokal; PostgreSQL baru sudah otomatis dari create_all)
if str(engine.url).startswith("sqlite"):
    for _alter_sql in [
        "ALTER TABLE custom_metrics ADD COLUMN is_active INTEGER DEFAULT 1 NOT NULL",
        "ALTER TABLE matches ADD COLUMN match_time VARCHAR(10) DEFAULT '15:30'",
        "ALTER TABLE users ADD COLUMN playstyle VARCHAR(80) DEFAULT 'Advanced Forward'",
        "ALTER TABLE users ADD COLUMN failed_login_attempts INTEGER DEFAULT 0 NOT NULL",
        "ALTER TABLE users ADD COLUMN locked_until DATETIME",
        "ALTER TABLE users ADD COLUMN subscription_expires_at DATETIME",
        "ALTER TABLE users ADD COLUMN last_paid_tier VARCHAR(20)",
        "ALTER TABLE users ADD COLUMN expiry_notified INTEGER DEFAULT 0 NOT NULL",
        "ALTER TABLE users ADD COLUMN is_verified INTEGER DEFAULT 1 NOT NULL",
        "ALTER TABLE player_custom_stats ADD COLUMN unit VARCHAR(30) DEFAULT 'kali'",
        "ALTER TABLE subscription_transactions ADD COLUMN snap_redirect_url VARCHAR(500)",
    ]:
        try:
            with engine.begin() as conn:
                conn.execute(text(_alter_sql))
        except Exception:
            pass
else:
    # Migrasi aman kolom baru pada PostgreSQL (Neon) agar akun lama tetap is_verified = 1
    for _pg_sql in [
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_verified INTEGER DEFAULT 1 NOT NULL",
        "ALTER TABLE player_custom_stats ADD COLUMN IF NOT EXISTS unit VARCHAR(30) DEFAULT 'kali'",
    ]:
        try:
            with engine.begin() as conn:
                conn.execute(text(_pg_sql))
        except Exception:
            pass

# Bootstrap akun administrator awal sesuai SOP (hanya dari .env INITIAL_ADMIN_EMAIL & INITIAL_ADMIN_PASSWORD,
# tanpa password hardcoded di kode sumber; atau dibuat manual oleh DevOps melalui CLI: python scripts/create_admin.py)
try:
    init_admin_email = (settings.INITIAL_ADMIN_EMAIL or os.environ.get("INITIAL_ADMIN_EMAIL") or "").strip()
    init_admin_pass = (settings.INITIAL_ADMIN_PASSWORD or os.environ.get("INITIAL_ADMIN_PASSWORD") or "").strip()
    if init_admin_email and init_admin_pass:
        with Session(bind=engine) as seed_session:
            admin_exists = seed_session.query(User).filter(User.role == "Admin").first()
            if not admin_exists:
                default_admin = User(
                    email=init_admin_email,
                    password_hash=hash_password(init_admin_pass),
                    full_name=settings.INITIAL_ADMIN_NAME or "Administrator KickDiary",
                    role="Admin",
                    tier="Premium",
                    status="Active",
                    position="System Administrator",
                    country="Indonesia",
                    bio="Akun Administrator resmi untuk monitoring sistem KICKDIARY."
                )
                seed_session.add(default_admin)
                seed_session.commit()
except Exception:
    pass
try:
    with Session(bind=engine) as seed_session:
        seeded_seasons_map = {
            "Lionel Messi": [
                {"season": "2024/2025", "club": "Inter Miami CF", "appearances": 25, "goals": 21, "assists": 11, "minutes": 2040, "xg": 16.4, "xa": 9.8, "rating": 8.42},
                {"season": "2023/2024", "club": "Inter Miami CF", "appearances": 22, "goals": 20, "assists": 16, "minutes": 1780, "xg": 15.1, "xa": 12.2, "rating": 8.51},
                {"season": "2022/2023", "club": "Paris Saint-Germain", "appearances": 41, "goals": 21, "assists": 20, "minutes": 3620, "xg": 19.3, "xa": 17.5, "rating": 8.28},
            ],
            "Cristiano Ronaldo": [
                {"season": "2024/2025", "club": "Al-Nassr FC", "appearances": 34, "goals": 30, "assists": 4, "minutes": 2980, "xg": 26.8, "xa": 4.9, "rating": 7.95},
                {"season": "2023/2024", "club": "Al-Nassr FC", "appearances": 45, "goals": 44, "assists": 13, "minutes": 3910, "xg": 36.2, "xa": 9.4, "rating": 8.12},
                {"season": "2022/2023", "club": "Al-Nassr FC", "appearances": 19, "goals": 14, "assists": 2, "minutes": 1700, "xg": 12.5, "xa": 2.8, "rating": 7.72},
            ],
            "Kylian Mbappé": [
                {"season": "2024/2025", "club": "Real Madrid", "appearances": 46, "goals": 33, "assists": 5, "minutes": 3890, "xg": 29.4, "xa": 6.8, "rating": 7.98},
                {"season": "2023/2024", "club": "Paris Saint-Germain", "appearances": 48, "goals": 44, "assists": 10, "minutes": 3869, "xg": 37.5, "xa": 9.1, "rating": 8.24},
                {"season": "2022/2023", "club": "Paris Saint-Germain", "appearances": 43, "goals": 41, "assists": 10, "minutes": 3564, "xg": 34.8, "xa": 8.6, "rating": 8.19},
            ],
            "Erling Haaland": [
                {"season": "2024/2025", "club": "Manchester City", "appearances": 40, "goals": 30, "assists": 4, "minutes": 3420, "xg": 28.9, "xa": 3.7, "rating": 7.82},
                {"season": "2023/2024", "club": "Manchester City", "appearances": 45, "goals": 38, "assists": 6, "minutes": 3745, "xg": 36.4, "xa": 5.2, "rating": 7.94},
                {"season": "2022/2023", "club": "Manchester City", "appearances": 53, "goals": 52, "assists": 9, "minutes": 4131, "xg": 42.7, "xa": 6.9, "rating": 8.15},
            ],
            "Jude Bellingham": [
                {"season": "2024/2025", "club": "Real Madrid", "appearances": 44, "goals": 13, "assists": 13, "minutes": 3710, "xg": 11.4, "xa": 10.5, "rating": 7.88},
                {"season": "2023/2024", "club": "Real Madrid", "appearances": 42, "goals": 23, "assists": 13, "minutes": 3644, "xg": 15.8, "xa": 9.7, "rating": 8.14},
                {"season": "2022/2023", "club": "Borussia Dortmund", "appearances": 42, "goals": 14, "assists": 7, "minutes": 3557, "xg": 10.6, "xa": 6.4, "rating": 7.85},
            ],
            "Vinicius Junior": [
                {"season": "2024/2025", "club": "Real Madrid", "appearances": 45, "goals": 20, "assists": 14, "minutes": 3680, "xg": 17.2, "xa": 12.1, "rating": 7.96},
                {"season": "2023/2024", "club": "Real Madrid", "appearances": 39, "goals": 24, "assists": 11, "minutes": 3084, "xg": 19.8, "xa": 10.3, "rating": 8.08},
                {"season": "2022/2023", "club": "Real Madrid", "appearances": 55, "goals": 23, "assists": 21, "minutes": 4759, "xg": 18.6, "xa": 16.4, "rating": 8.02},
            ],
            "Mohamed Salah": [
                {"season": "2024/2025", "club": "Liverpool FC", "appearances": 45, "goals": 32, "assists": 22, "minutes": 3870, "xg": 27.1, "xa": 17.8, "rating": 8.31},
                {"season": "2023/2024", "club": "Liverpool FC", "appearances": 44, "goals": 25, "assists": 14, "minutes": 3134, "xg": 23.4, "xa": 12.9, "rating": 7.89},
                {"season": "2022/2023", "club": "Liverpool FC", "appearances": 51, "goals": 30, "assists": 16, "minutes": 4296, "xg": 25.9, "xa": 13.4, "rating": 7.84},
            ],
            "Lamine Yamal": [
                {"season": "2024/2025", "club": "FC Barcelona", "appearances": 46, "goals": 14, "assists": 21, "minutes": 3690, "xg": 11.8, "xa": 16.9, "rating": 8.18},
                {"season": "2023/2024", "club": "FC Barcelona", "appearances": 50, "goals": 7, "assists": 9, "minutes": 2957, "xg": 7.4, "xa": 8.8, "rating": 7.56},
                {"season": "2022/2023", "club": "FC Barcelona", "appearances": 1, "goals": 0, "assists": 0, "minutes": 7, "xg": 0.1, "xa": 0.0, "rating": 6.80},
            ],
            "Jay Idzes": [
                {"season": "2024/2025", "club": "Venezia FC", "appearances": 32, "goals": 2, "assists": 0, "minutes": 2840, "xg": 1.6, "xa": 0.4, "rating": 7.12},
                {"season": "2023/2024", "club": "Venezia FC", "appearances": 30, "goals": 3, "assists": 0, "minutes": 2610, "xg": 2.1, "xa": 0.5, "rating": 7.25},
                {"season": "2022/2023", "club": "Go Ahead Eagles", "appearances": 35, "goals": 1, "assists": 1, "minutes": 3020, "xg": 1.2, "xa": 0.9, "rating": 7.05},
            ],
            "Marselino Ferdinan": [
                {"season": "2024/2025", "club": "Oxford United", "appearances": 8, "goals": 1, "assists": 1, "minutes": 410, "xg": 0.9, "xa": 0.8, "rating": 6.95},
                {"season": "2023/2024", "club": "KMSK Deinze", "appearances": 14, "goals": 2, "assists": 2, "minutes": 890, "xg": 1.8, "xa": 1.7, "rating": 7.10},
                {"season": "2022/2023", "club": "Persebaya Surabaya", "appearances": 18, "goals": 4, "assists": 4, "minutes": 1420, "xg": 3.2, "xa": 3.4, "rating": 7.38},
            ],
            "Rizky Ridho": [
                {"season": "2024/2025", "club": "Persija Jakarta", "appearances": 28, "goals": 1, "assists": 1, "minutes": 2490, "xg": 1.1, "xa": 0.7, "rating": 7.34},
                {"season": "2023/2024", "club": "Persija Jakarta", "appearances": 26, "goals": 1, "assists": 1, "minutes": 2280, "xg": 1.0, "xa": 0.6, "rating": 7.28},
                {"season": "2022/2023", "club": "Persebaya Surabaya", "appearances": 24, "goals": 3, "assists": 0, "minutes": 2110, "xg": 2.2, "xa": 0.4, "rating": 7.22},
            ],
            "Thom Haye": [
                {"season": "2024/2025", "club": "Almere City", "appearances": 27, "goals": 2, "assists": 4, "minutes": 2190, "xg": 2.1, "xa": 4.6, "rating": 7.21},
                {"season": "2023/2024", "club": "SC Heerenveen", "appearances": 34, "goals": 4, "assists": 5, "minutes": 2890, "xg": 3.5, "xa": 5.8, "rating": 7.42},
                {"season": "2022/2023", "club": "SC Heerenveen", "appearances": 36, "goals": 3, "assists": 4, "minutes": 3120, "xg": 3.1, "xa": 5.1, "rating": 7.31},
            ],
            "Neymar Jr": [
                {"season": "2024/2025", "club": "Santos FC", "appearances": 12, "goals": 5, "assists": 4, "minutes": 920, "xg": 4.2, "xa": 3.8, "rating": 7.76},
                {"season": "2022/2023", "club": "Paris Saint-Germain", "appearances": 29, "goals": 18, "assists": 17, "minutes": 2440, "xg": 15.1, "xa": 14.3, "rating": 8.12},
            ],
            "Kevin De Bruyne": [
                {"season": "2024/2025", "club": "Manchester City", "appearances": 30, "goals": 6, "assists": 11, "minutes": 2140, "xg": 5.4, "xa": 10.2, "rating": 7.81},
                {"season": "2023/2024", "club": "Manchester City", "appearances": 26, "goals": 6, "assists": 18, "minutes": 1745, "xg": 4.9, "xa": 14.6, "rating": 8.05},
            ],
            "Pedri": [
                {"season": "2024/2025", "club": "FC Barcelona", "appearances": 48, "goals": 6, "assists": 8, "minutes": 3910, "xg": 5.1, "xa": 8.9, "rating": 8.04},
                {"season": "2023/2024", "club": "FC Barcelona", "appearances": 34, "goals": 4, "assists": 5, "minutes": 2030, "xg": 3.6, "xa": 5.4, "rating": 7.55},
            ],
            "Raphinha": [
                {"season": "2024/2025", "club": "FC Barcelona", "appearances": 49, "goals": 31, "assists": 21, "minutes": 4010, "xg": 26.8, "xa": 18.2, "rating": 8.28},
                {"season": "2023/2024", "club": "FC Barcelona", "appearances": 37, "goals": 10, "assists": 13, "minutes": 1950, "xg": 9.4, "xa": 11.2, "rating": 7.64},
            ],
            "Robert Lewandowski": [
                {"season": "2024/2025", "club": "FC Barcelona", "appearances": 47, "goals": 40, "assists": 5, "minutes": 3740, "xg": 35.4, "xa": 4.8, "rating": 7.95},
                {"season": "2023/2024", "club": "FC Barcelona", "appearances": 49, "goals": 26, "assists": 9, "minutes": 3820, "xg": 25.1, "xa": 7.4, "rating": 7.68},
            ],
            "Bukayo Saka": [
                {"season": "2024/2025", "club": "Arsenal FC", "appearances": 34, "goals": 12, "assists": 15, "minutes": 2740, "xg": 10.6, "xa": 13.1, "rating": 7.98},
                {"season": "2023/2024", "club": "Arsenal FC", "appearances": 47, "goals": 20, "assists": 14, "minutes": 3860, "xg": 18.9, "xa": 12.7, "rating": 7.91},
            ],
            "Cole Palmer": [
                {"season": "2024/2025", "club": "Chelsea FC", "appearances": 42, "goals": 18, "assists": 11, "minutes": 3590, "xg": 16.4, "xa": 10.8, "rating": 7.89},
                {"season": "2023/2024", "club": "Chelsea FC", "appearances": 45, "goals": 25, "assists": 15, "minutes": 3570, "xg": 21.8, "xa": 13.5, "rating": 8.06},
            ],
            "Harry Kane": [
                {"season": "2024/2025", "club": "Bayern Munich", "appearances": 44, "goals": 36, "assists": 12, "minutes": 3710, "xg": 32.1, "xa": 9.8, "rating": 8.15},
                {"season": "2023/2024", "club": "Bayern Munich", "appearances": 45, "goals": 44, "assists": 12, "minutes": 3930, "xg": 38.9, "xa": 10.1, "rating": 8.21},
            ],
            "Jamal Musiala": [
                {"season": "2024/2025", "club": "Bayern Munich", "appearances": 40, "goals": 18, "assists": 8, "minutes": 3180, "xg": 14.9, "xa": 7.6, "rating": 7.94},
                {"season": "2023/2024", "club": "Bayern Munich", "appearances": 38, "goals": 12, "assists": 8, "minutes": 2920, "xg": 11.2, "xa": 7.1, "rating": 7.78},
            ],
            "Florian Wirtz": [
                {"season": "2024/2025", "club": "Bayer Leverkusen", "appearances": 43, "goals": 16, "assists": 14, "minutes": 3420, "xg": 13.7, "xa": 12.4, "rating": 8.02},
                {"season": "2023/2024", "club": "Bayer Leverkusen", "appearances": 49, "goals": 18, "assists": 20, "minutes": 3680, "xg": 15.2, "xa": 17.5, "rating": 8.14},
            ],
            "Lautaro Martinez": [
                {"season": "2024/2025", "club": "Inter Milan", "appearances": 45, "goals": 22, "assists": 6, "minutes": 3480, "xg": 19.6, "xa": 5.5, "rating": 7.79},
                {"season": "2023/2024", "club": "Inter Milan", "appearances": 44, "goals": 27, "assists": 7, "minutes": 3450, "xg": 23.8, "xa": 6.2, "rating": 7.92},
            ],
            "Rodri": [
                {"season": "2023/2024", "club": "Manchester City", "appearances": 50, "goals": 9, "assists": 14, "minutes": 4320, "xg": 6.8, "xa": 10.4, "rating": 8.19},
                {"season": "2022/2023", "club": "Manchester City", "appearances": 56, "goals": 4, "assists": 7, "minutes": 4470, "xg": 4.2, "xa": 6.5, "rating": 7.94},
            ],
            "Virgil van Dijk": [
                {"season": "2024/2025", "club": "Liverpool FC", "appearances": 46, "goals": 4, "assists": 1, "minutes": 4120, "xg": 3.4, "xa": 1.2, "rating": 7.78},
                {"season": "2023/2024", "club": "Liverpool FC", "appearances": 48, "goals": 4, "assists": 2, "minutes": 4090, "xg": 3.6, "xa": 1.5, "rating": 7.69},
            ],
            "Son Heung-min": [
                {"season": "2024/2025", "club": "Tottenham Hotspur", "appearances": 42, "goals": 11, "assists": 12, "minutes": 3210, "xg": 10.4, "xa": 10.8, "rating": 7.56},
                {"season": "2023/2024", "club": "Tottenham Hotspur", "appearances": 36, "goals": 17, "assists": 10, "minutes": 2990, "xg": 14.8, "xa": 9.3, "rating": 7.72},
            ],
            "Bruno Fernandes": [
                {"season": "2024/2025", "club": "Manchester United", "appearances": 51, "goals": 19, "assists": 18, "minutes": 4380, "xg": 16.2, "xa": 16.9, "rating": 7.88},
                {"season": "2023/2024", "club": "Manchester United", "appearances": 48, "goals": 15, "assists": 13, "minutes": 4290, "xg": 14.1, "xa": 12.6, "rating": 7.74},
            ],
            "Federico Valverde": [
                {"season": "2024/2025", "club": "Real Madrid", "appearances": 53, "goals": 9, "assists": 8, "minutes": 4560, "xg": 6.4, "xa": 7.2, "rating": 7.82},
                {"season": "2023/2024", "club": "Real Madrid", "appearances": 54, "goals": 3, "assists": 8, "minutes": 4280, "xg": 4.1, "xa": 6.9, "rating": 7.68},
            ],
            "Maarten Paes": [
                {"season": "2024/2025", "club": "FC Dallas", "appearances": 32, "goals": 0, "assists": 0, "minutes": 2880, "xg": 0.0, "xa": 0.1, "rating": 7.36},
                {"season": "2023/2024", "club": "FC Dallas", "appearances": 33, "goals": 0, "assists": 0, "minutes": 2970, "xg": 0.0, "xa": 0.0, "rating": 7.28},
            ],
            "Calvin Verdonk": [
                {"season": "2024/2025", "club": "NEC Nijmegen", "appearances": 33, "goals": 1, "assists": 3, "minutes": 2910, "xg": 1.2, "xa": 3.4, "rating": 7.26},
                {"season": "2023/2024", "club": "NEC Nijmegen", "appearances": 35, "goals": 2, "assists": 3, "minutes": 3040, "xg": 1.6, "xa": 3.1, "rating": 7.22},
            ],
            "Ole Romeny": [
                {"season": "2024/2025", "club": "Oxford United", "appearances": 28, "goals": 6, "assists": 2, "minutes": 1980, "xg": 5.8, "xa": 2.1, "rating": 7.14},
                {"season": "2023/2024", "club": "FC Utrecht", "appearances": 22, "goals": 4, "assists": 1, "minutes": 1410, "xg": 4.2, "xa": 1.4, "rating": 7.02},
            ],
            "Asnawi Mangkualam": [
                {"season": "2024/2025", "club": "Port FC", "appearances": 30, "goals": 2, "assists": 5, "minutes": 2540, "xg": 1.7, "xa": 4.2, "rating": 7.19},
                {"season": "2023/2024", "club": "Port FC", "appearances": 26, "goals": 1, "assists": 4, "minutes": 2120, "xg": 1.1, "xa": 3.6, "rating": 7.12},
            ],
        }

        initial_players_specs = [
            ("Lionel Messi", "Inter Miami CF", "RW - Right Winger", "Argentina", 38, "€20.00m"),
            ("Cristiano Ronaldo", "Al-Nassr FC", "ST - Striker", "Portugal", 40, "€15.00m"),
            ("Kylian Mbappé", "Real Madrid", "ST - Striker", "France", 27, "€180.00m"),
            ("Erling Haaland", "Manchester City", "ST - Striker", "Norway", 25, "€200.00m"),
            ("Jude Bellingham", "Real Madrid", "CAM - Attacking Midfielder", "England", 22, "€180.00m"),
            ("Vinicius Junior", "Real Madrid", "LW - Left Winger", "Brazil", 25, "€200.00m"),
            ("Mohamed Salah", "Liverpool FC", "RW - Right Winger", "Egypt", 33, "€55.00m"),
            ("Lamine Yamal", "FC Barcelona", "RW - Right Winger", "Spain", 18, "€180.00m"),
            ("Jay Idzes", "Venezia FC", "CB - Center Back", "Indonesia", 25, "€5.00m"),
            ("Marselino Ferdinan", "Oxford United", "CAM - Attacking Midfielder", "Indonesia", 21, "€350k"),
            ("Rizky Ridho", "Persija Jakarta", "CB - Center Back", "Indonesia", 24, "€550k"),
            ("Thom Haye", "Almere City", "CDM - Defensive Midfielder", "Indonesia", 30, "€1.50m"),
            ("Neymar Jr", "Santos FC", "LW - Left Winger", "Brazil", 33, "€15.00m"),
            ("Kevin De Bruyne", "Manchester City", "CAM - Attacking Midfielder", "Belgium", 34, "€35.00m"),
            ("Pedri", "FC Barcelona", "CM - Central Midfielder", "Spain", 22, "€120.00m"),
            ("Raphinha", "FC Barcelona", "LW - Left Winger", "Brazil", 28, "€80.00m"),
            ("Robert Lewandowski", "FC Barcelona", "ST - Striker", "Poland", 36, "€15.00m"),
            ("Bukayo Saka", "Arsenal FC", "RW - Right Winger", "England", 24, "€150.00m"),
            ("Cole Palmer", "Chelsea FC", "CAM - Attacking Midfielder", "England", 23, "€130.00m"),
            ("Harry Kane", "Bayern Munich", "ST - Striker", "England", 32, "€90.00m"),
            ("Jamal Musiala", "Bayern Munich", "CAM - Attacking Midfielder", "Germany", 22, "€140.00m"),
            ("Florian Wirtz", "Bayer Leverkusen", "CAM - Attacking Midfielder", "Germany", 22, "€140.00m"),
            ("Lautaro Martinez", "Inter Milan", "ST - Striker", "Argentina", 28, "€100.00m"),
            ("Rodri", "Manchester City", "CDM - Defensive Midfielder", "Spain", 29, "€130.00m"),
            ("Virgil van Dijk", "Liverpool FC", "CB - Center Back", "Netherlands", 34, "€28.00m"),
            ("Son Heung-min", "Tottenham Hotspur", "LW - Left Winger", "South Korea", 33, "€38.00m"),
            ("Bruno Fernandes", "Manchester United", "CAM - Attacking Midfielder", "Portugal", 31, "€55.00m"),
            ("Federico Valverde", "Real Madrid", "CM - Central Midfielder", "Uruguay", 27, "€130.00m"),
            ("Maarten Paes", "FC Dallas", "GK - Goalkeeper", "Indonesia", 27, "€1.80m"),
            ("Calvin Verdonk", "NEC Nijmegen", "LB - Left Back", "Indonesia", 28, "€2.50m"),
            ("Ole Romeny", "Oxford United", "ST - Striker", "Indonesia", 25, "€1.30m"),
            ("Asnawi Mangkualam", "Port FC", "RB - Right Back", "Indonesia", 26, "€450k"),
        ]

        updated_any = False
        for pname, club, pos, nat, age, mv in initial_players_specs:
            existing_p = seed_session.query(PlayerCache).filter(PlayerCache.name == pname).first()
            seasons_data = seeded_seasons_map.get(pname, [])
            if not existing_p:
                seed_session.add(
                    PlayerCache(
                        name=pname,
                        club=club,
                        position=pos,
                        nationality=nat,
                        age=age,
                        market_value=mv,
                        stats_json={"seasons": seasons_data},
                    )
                )
                updated_any = True
            elif not existing_p.stats_json or not existing_p.stats_json.get("seasons"):
                existing_p.stats_json = {"seasons": seasons_data}
                updated_any = True
        if updated_any:
            seed_session.commit()

        # Seed Data Klub Cache (D7) untuk UC-013 Generate Club Story (Paket Tim)
        if seed_session.query(ClubCache).count() == 0:
            initial_clubs = [
                ClubCache(
                    name="FC Barcelona",
                    league="La Liga",
                    country="Spain",
                    founded_year=1899,
                    stadium="Spotify Camp Nou",
                    history_summary="Raksasa Catalunya dengan filosofi permainan Tiki-Taka dan akademi La Masia yang melahirkan legenda dunia.",
                    trophies="27x La Liga, 5x UEFA Champions League, 31x Copa del Rey",
                    key_moments="Kebangkitan generasi emas La Masia bersama Lamine Yamal dan kemenangan meyakinkan di El Clasico.",
                    key_squad="Lamine Yamal, Pedri, Raphinha, Robert Lewandowski, Pau Cubarsi",
                    season_record="38 Laga | 28 Menang, 5 Seri, 5 Kalah | 89 Gol",
                ),
                ClubCache(
                    name="Real Madrid",
                    league="La Liga",
                    country="Spain",
                    founded_year=1902,
                    stadium="Santiago Bernabeu",
                    history_summary="Klub tersukses sepanjang sejarah Liga Champions Eropa dengan mentalitas juara Los Blancos.",
                    trophies="36x La Liga, 15x UEFA Champions League, 20x Copa del Rey",
                    key_moments="Kedatangan Kylian Mbappe melengkapi trio lini serang bersama Vinicius Junior dan Jude Bellingham.",
                    key_squad="Kylian Mbappe, Vinicius Junior, Jude Bellingham, Federico Valverde, Thibaut Courtois",
                    season_record="38 Laga | 29 Menang, 6 Seri, 3 Kalah | 92 Gol",
                ),
                ClubCache(
                    name="Manchester City",
                    league="Premier League",
                    country="England",
                    founded_year=1880,
                    stadium="Etihad Stadium",
                    history_summary="Kekuatan dominan sepakbola modern Inggris dengan penguasaan bola presisi dan rekor gelar beruntun.",
                    trophies="10x Premier League, 1x UEFA Champions League, 7x FA Cup",
                    key_moments="Ketajaman Erling Haaland memecahkan berbagai rekor gol di kompetisi domestik dan Eropa.",
                    key_squad="Erling Haaland, Phil Foden, Rodri, Kevin De Bruyne, Josko Gvardiol",
                    season_record="38 Laga | 27 Menang, 7 Seri, 4 Kalah | 91 Gol",
                ),
                ClubCache(
                    name="Persib Bandung",
                    league="BRI Liga 1",
                    country="Indonesia",
                    founded_year=1933,
                    stadium="Gelora Bandung Lautan Api",
                    history_summary="Maung Bandung, klub legendaris kebanggaan Jawa Barat dengan basis suporter Bobotoh yang sangat fanatik.",
                    trophies="3x Liga Indonesia / Liga 1, 5x Perserikatan",
                    key_moments="Dominasi serangan balik cepat dan konsistensi kemenangan di kandang GBLA sepanjang musim.",
                    key_squad="Marc Klok, Ciro Alves, David da Silva, Nick Kuipers, Beckham Putra",
                    season_record="34 Laga | 21 Menang, 8 Seri, 5 Kalah | 68 Gol",
                ),
                ClubCache(
                    name="Persija Jakarta",
                    league="BRI Liga 1",
                    country="Indonesia",
                    founded_year=1928,
                    stadium="Jakarta International Stadium",
                    history_summary="Macan Kemayoran, klub bersejarah ibu kota Indonesia dengan tradisi prestasi sejak era Perserikatan.",
                    trophies="2x Liga Indonesia / Liga 1, 9x Perserikatan",
                    key_moments="Kepemimpinan lini belakang Rizky Ridho menjaga stabilitas pertahanan di laga-laga besar.",
                    key_squad="Rizky Ridho, Gustavo Almeida, Ryo Matsumura, Witan Sulaeman, Andritany Ardhiyasa",
                    season_record="34 Laga | 18 Menang, 9 Seri, 7 Kalah | 56 Gol",
                ),
            ]
            seed_session.add_all(initial_clubs)
            seed_session.commit()
except Exception:
    pass

_is_production = bool(os.environ.get("VERCEL") or os.environ.get("APP_ENV", "").lower() == "production")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Backend API resmi KICKDIARY - Football Story Studio",
    docs_url=None if _is_production else "/docs",
    redoc_url=None if _is_production else "/redoc",
    openapi_url=None if _is_production else "/openapi.json",
)

# CORS Middleware terbatas pada ALLOWED_ORIGINS di .env (NFR-003 Hardening)
allowed_origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    """Menambahkan Security Headers standar produksi pada setiap respons HTTP (NFR-003)."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    return response

# Registrasi Router
app.include_router(auth_router.router)
app.include_router(match_router.router)
app.include_router(story_router.router)
app.include_router(admin_router.router)
app.include_router(player_router.router)
app.include_router(club_router.router)
app.include_router(subscription_router.router)


# Endpoint Healthcheck
@app.get("/api/health")
def healthcheck():
    return {
        "status": "healthy",
        "platform": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "database": "connected"
    }

# Siapkan folder static untuk UI web jika belum ada (aman untuk read-only filesystem di Vercel)
static_dir = os.path.join(os.path.dirname(__file__), "app", "static")
try:
    os.makedirs(static_dir, exist_ok=True)
except OSError:
    pass

if os.path.isdir(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
def serve_index():
    return {
        "status": "online",
        "platform": settings.PROJECT_NAME,
        "frontend": "https://kickdiary-web.vercel.app",
        "health": "/api/health",
    }
