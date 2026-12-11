from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
import textwrap
from app.database import get_db
from app.models import User, Match, Story, ActivityLog, PlayerCache, PlayerCustomStat, ClubCache, ClubMatch, VideoScript
from app.schemas import (
    StoryGenerateRequest, SeasonReviewRequest, FootballDiaryGenerateRequest, ClubStoryGenerateRequest,
    StoryResponse, StoryShareResponse,
    VideoScriptGenerateRequest, VideoScriptResponse, VideoScriptListResponse, VideoSceneItem,
    PlayerMatchSpotlightRequest,
)
from app.security import get_current_user
from app.services.ai_story_service import (
    generate_match_story_narrative,
    generate_season_review_narrative,
    generate_football_diary_narrative,
    generate_club_story_narrative,
    generate_video_script_from_story,
    generate_player_match_spotlight_narrative,
    get_active_gemini_key,
    _call_gemini_flash
)
from app.services.storage_service import upload_raw_bytes_to_cloudinary
from app.services.football_validator import format_club_name, is_same_club, validate_football_moment

router = APIRouter(prefix="/api/stories", tags=["Stories"])

FREE_TIER_MONTHLY_STORY_LIMIT = 5


@router.get("/ai-status")
def check_ai_engine_status(current_user: User = Depends(get_current_user)):
    """
    Endpoint diagnostik khusus Administrator untuk memverifikasi status koneksi live AI engine.
    Dilindungi autentikasi Admin (Security Audit Fix: mencegah unauthenticated quota drain).
    """
    if current_user.role != "Admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses ditolak: hanya Administrator yang dapat memeriksa status mesin AI."
        )
    key = get_active_gemini_key()
    is_configured = bool(key and len(key) > 10)
    if not is_configured:
        return {
            "gemini_api_configured": False,
            "live_test_success": False,
            "active_engine": "Smart Narrative Fallback Engine"
        }
    try:
        reply, model_name = _call_gemini_flash("Balas 1 kata saja: SIAP")
        return {
            "gemini_api_configured": True,
            "live_test_success": True,
            "responding_model": model_name,
            "sample_reply": reply,
            "active_engine": f"Google Gemini AI Live ({model_name})"
        }
    except Exception:
        return {
            "gemini_api_configured": True,
            "live_test_success": False,
            "active_engine": "OpenRouter / Smart Narrative Fallback Aktif"
        }


@router.post("/generate", response_model=StoryResponse, status_code=status.HTTP_201_CREATED)

def generate_match_story(
    req: StoryGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-020 Generate Match Story.
    Memproses narasi personal menggunakan AI berdasarkan data pertandingan yang dipilih.
    Mematuhi NFR-007: Hasil generate HARUS disimpan ke database sebelum ditampilkan ke user.
    Mematuhi NFR-014: Pilihan gaya narasi (Dramatis/Formal/Santai) dan bahasa (Indonesia/English).
    """
    # Verifikasi data pertandingan
    match = db.query(Match).filter(
        Match.id == req.match_id,
        Match.user_id == current_user.id
    ).first()
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data pertandingan tidak ditemukan."
        )

    # Cek kuota generate bulanan untuk pengguna tier Free (SRS UC-020 Exc Flow 6.1b & FR-023)
    if current_user.tier == "Free":
        now = datetime.utcnow()
        start_of_month = datetime(now.year, now.month, 1)
        monthly_count = (
            db.query(Story)
            .filter(
                Story.user_id == current_user.id,
                Story.created_at >= start_of_month,
            )
            .count()
        )
        if monthly_count >= FREE_TIER_MONTHLY_STORY_LIMIT:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Batas generate bulanan tercapai, upgrade ke Premium",
            )


    # Susun payload data pertandingan
    match_data = {
        "team_name": getattr(match, "team_name", "Tim Anda") or "Tim Anda",
        "opponent": match.opponent,
        "match_date": match.match_date,
        "match_time": getattr(match, "match_time", "15:30") or "15:30",
        "score_home": match.score_home,
        "score_away": match.score_away,

        "position": match.position,
        "minutes_played": match.minutes_played,
        "goals": match.goals,
        "assists": match.assists,
        "yellow_cards": match.yellow_cards,
        "red_cards": match.red_cards,
        "memorable_moment": match.memorable_moment
    }

    # Susun data metrik kustom
    custom_metrics_data = []
    for mv in match.metric_values:
        if mv.metric:
            custom_metrics_data.append({
                "name": mv.metric.name,
                "value": mv.value,
                "unit": mv.metric.unit
            })

    # Panggil generator AI (Gemini API sesuai SRS UC-020; jika timeout/gagal -> Exc Flow 6.1a)
    try:
        ai_result = generate_match_story_narrative(
            player_name=current_user.full_name,
            match_data=match_data,
            custom_metrics_data=custom_metrics_data,
            narrative_style=req.narrative_style,
            language=req.language
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gagal generate story, silakan coba lagi"
        )

    # Simpan ke database sebelum dikembalikan ke user (NFR-007)
    story = Story(
        user_id=current_user.id,
        match_id=match.id,
        story_type="Match Story",
        title=ai_result["title"],
        content=ai_result["content"],
        narrative_style=req.narrative_style,
        language=req.language
    )
    db.add(story)

    # Catat ke log aktivitas beserta engine AI yang memproses (NFR-013)
    engine_used = ai_result.get("engine", "AI Engine")
    log = ActivityLog(
        user_id=current_user.id,
        activity_type="GENERATE_STORY",
        description=f"Generate Match Story #{match.id} [{engine_used}] (Gaya: {req.narrative_style}, Bahasa: {req.language})."
    )
    db.add(log)

    db.commit()
    db.refresh(story)

    return story


@router.post("/season-review", response_model=StoryResponse, status_code=status.HTTP_201_CREATED)
def generate_season_review(
    req: SeasonReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-021 Generate Season Review.
    Mengagregasi seluruh data pertandingan pengguna dalam rentang tanggal musim yang dipilih
    menjadi artikel rangkuman AI (FR-016, FR-023, NFR-007, SRS Hal. 39-40, SDD Hal. 54).
    """
    # Validasi pembatasan Tier: Hanya pengguna Premium dan Tim (UC-021 Precondition & FR-023)
    if current_user.tier not in ("Premium", "Tim"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Fitur Season Review khusus pengguna Premium/Tim"
        )

    query = db.query(Match).filter(Match.user_id == current_user.id)
    if req.start_date and req.start_date.strip():
        query = query.filter(Match.match_date >= req.start_date.strip())
    if req.end_date and req.end_date.strip():
        query = query.filter(Match.match_date <= req.end_date.strip())

    matches = query.order_by(Match.match_date.asc()).all()

    if not matches:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tidak ada data pertandingan di periode yang dipilih"
        )

    matches_payload = [
        {
            "team_name": m.team_name or "Tim Anda",
            "opponent": m.opponent,
            "score_home": m.score_home,
            "score_away": m.score_away,
            "position": m.position,
            "minutes_played": m.minutes_played,
            "goals": m.goals,
            "assists": m.assists,
            "memorable_moment": m.memorable_moment
        }
        for m in matches
    ]

    season_label = req.season_name or "Musim 2026"
    if req.start_date and req.end_date:
        season_label = f"{season_label} ({req.start_date} s.d. {req.end_date})"

    try:
        ai_result = generate_season_review_narrative(
            player_name=current_user.full_name,
            season_name=season_label,
            matches_list=matches_payload,
            narrative_style=req.narrative_style,
            language=req.language
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gagal generate review"
        )

    story = Story(
        user_id=current_user.id,
        match_id=None,
        story_type="Season Review",
        title=ai_result["title"],
        content=ai_result["content"],
        narrative_style=req.narrative_style,
        language=req.language
    )
    db.add(story)

    engine_used = ai_result.get("engine", "AI Engine")
    log = ActivityLog(
        user_id=current_user.id,
        activity_type="GENERATE_SEASON_REVIEW",
        description=f"Generate Season Review ({season_label}) [{engine_used}] dari {len(matches)} pertandingan."
    )
    db.add(log)
    db.commit()
    db.refresh(story)

    return story


@router.post("/football-diary", response_model=StoryResponse, status_code=status.HTTP_201_CREATED)
def generate_football_diary(
    req: FootballDiaryGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-012 Generate Football Diary Pemain (SRS Hal. 29-30, FR-011, FR-010, FR-023, NFR-007, SDD Hal. 45).
    Mengumpulkan data profil pemain (D6) + data statistik tambahan manual (D8), memvalidasi kuota Free,
    mengirim prompt ke Gemini API, menyimpan ke histori story (D2), lalu menampilkan hasilnya.
    """
    # Validasi kuota generate bulanan untuk pengguna tier Free (FR-023 & Activity Diagram UC-012)
    if current_user.tier == "Free":
        now = datetime.utcnow()
        start_of_month = datetime(now.year, now.month, 1)
        monthly_count = (
            db.query(Story)
            .filter(
                Story.user_id == current_user.id,
                Story.created_at >= start_of_month,
            )
            .count()
        )
        if monthly_count >= FREE_TIER_MONTHLY_STORY_LIMIT:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Batas generate bulanan tercapai, upgrade ke Premium",
            )

    player = db.query(PlayerCache).filter(PlayerCache.id == req.player_id).first()
    if not player:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profil pemain tidak ditemukan.",
        )

    stats_data = player.stats_json if isinstance(player.stats_json, dict) else {}
    raw_seasons = stats_data.get("seasons", []) if isinstance(stats_data.get("seasons"), list) else []

    season_label = "Semua Musim"
    if req.season and req.season.strip() and req.season.strip().lower() != "all":
        season_label = req.season.strip()
        filtered_seasons = [
            s for s in raw_seasons if isinstance(s, dict) and str(s.get("season", "")).lower() == season_label.lower()
        ]
    else:
        filtered_seasons = [s for s in raw_seasons if isinstance(s, dict)]

    # Sertakan data tambahan manual milik user dari D8 (FR-010)
    custom_query = db.query(PlayerCustomStat).filter(
        PlayerCustomStat.player_id == player.id,
        PlayerCustomStat.user_id == current_user.id,
    )
    if season_label != "Semua Musim":
        custom_query = custom_query.filter(PlayerCustomStat.season.in_([season_label, "Semua Musim"]))
    custom_stats_rows = custom_query.all()
    custom_stats_payload = [
        {"metric_name": cs.metric_name, "metric_value": cs.metric_value, "season": cs.season}
        for cs in custom_stats_rows
    ]

    player_profile_payload = {
        "name": player.name,
        "club": player.club,
        "position": player.position,
        "nationality": player.nationality,
        "age": player.age,
        "market_value": player.market_value,
    }

    try:
        ai_result = generate_football_diary_narrative(
            player_profile=player_profile_payload,
            season_stats=filtered_seasons,
            custom_stats=custom_stats_payload,
            season_label=season_label,
            narrative_style=req.narrative_style,
            language=req.language,
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gagal generate story, coba lagi",
        )

    # Simpan ke database sebelum ditampilkan ke user (NFR-007)
    story = Story(
        user_id=current_user.id,
        match_id=None,
        story_type="Football Diary",
        title=ai_result["title"],
        content=ai_result["content"],
        narrative_style=req.narrative_style,
        language=req.language,
    )
    db.add(story)

    engine_used = ai_result.get("engine", "AI Engine")
    log = ActivityLog(
        user_id=current_user.id,
        activity_type="GENERATE_FOOTBALL_DIARY",
        description=f"Generate Football Diary untuk {player.name} ({season_label}) [{engine_used}] (Gaya: {req.narrative_style}, Bahasa: {req.language}).",
    )
    db.add(log)
    db.commit()
    db.refresh(story)

    return story


@router.post("/club-story", response_model=StoryResponse, status_code=status.HTTP_201_CREATED)
def generate_club_story(
    req: ClubStoryGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-013 Generate Club Story (SRS Hal. 30-31, FR-012, SDD Hal. 46 — Eksklusif Paket Tim).
    Mendukung data klub dari Data Klub Cache (D7) maupun agregasi 1 musim penuh dari Match Router klub.
    """
    # Validasi eksklusif paket Tim (Klub & Media Massa)
    if current_user.tier != "Tim":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Fitur Club Story khusus pengguna paket Tim (Klub & Media Massa)",
        )

    club = db.query(ClubCache).filter(ClubCache.id == req.club_id).first()
    if not club:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data klub tidak ditemukan.",
        )

    aggregated_matches = []
    if req.include_match_aggregation:
        club_matches = (
            db.query(ClubMatch)
            .filter(
                ClubMatch.club_id == club.id,
                ClubMatch.user_id == current_user.id,
            )
            .order_by(ClubMatch.match_date.asc())
            .all()
        )
        aggregated_matches = [
            {
                "opponent": m.opponent,
                "score_home": m.score_home,
                "score_away": m.score_away,
                "match_date": m.match_date,
            }
            for m in club_matches
        ]

    # Exc Flow 2.1a: Data klub tidak cukup untuk generate story
    has_club_content = any([
        bool((club.history_summary or "").strip()),
        bool((club.trophies or "").strip()),
        bool((club.key_moments or "").strip()),
        bool((club.season_record or "").strip()),
        len(aggregated_matches) > 0,
    ])
    if not has_club_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Data klub tidak cukup untuk generate story",
        )

    club_payload = {
        "name": club.name,
        "league": club.league,
        "country": club.country,
        "stadium": club.stadium,
        "history_summary": club.history_summary,
        "trophies": club.trophies,
        "key_moments": club.key_moments,
        "key_squad": club.key_squad,
        "season_record": club.season_record,
    }

    try:
        ai_result = generate_club_story_narrative(
            club_data=club_payload,
            season_name=req.season_name or "Musim 2025/2026",
            aggregated_matches=aggregated_matches,
            narrative_style=req.narrative_style,
            language=req.language,
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gagal generate story",
        )

    story = Story(
        user_id=current_user.id,
        match_id=None,
        story_type="Club Story",
        title=ai_result["title"],
        content=ai_result["content"],
        narrative_style=req.narrative_style,
        language=req.language,
    )
    db.add(story)

    engine_used = ai_result.get("engine", "AI Engine")
    log = ActivityLog(
        user_id=current_user.id,
        activity_type="GENERATE_CLUB_STORY",
        description=f"Generate Club Story untuk {club.name} ({req.season_name}) [{engine_used}] (Gaya: {req.narrative_style}, Bahasa: {req.language}).",
    )
    db.add(log)
    db.commit()
    db.refresh(story)
    return story


@router.get("/public/{story_id}", response_model=StoryResponse)
def get_public_story(
    story_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Endpoint untuk membuka tautan hasil UC-025 Membagikan Story.
    Mencatat akses penerima link share story di log aktivitas sesuai NFR-015.
    """
    story = db.query(Story).filter(Story.id == story_id).first()
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story publik tidak ditemukan."
        )

    # Catat akses penerima link share story di log aktivitas (NFR-015)
    access_log = ActivityLog(
        user_id=story.user_id,
        activity_type="VIEW_SHARED_STORY",
        description=f"Akses penerima link share pada Story #{story.id} ({story.title})."
    )
    db.add(access_log)
    db.commit()

    accept_header = request.headers.get("accept", "")
    if "text/html" in accept_header:
        author_name = story.user.full_name if story.user else "Pemain KickDiary"
        author_pos = (story.user.position if story.user and story.user.position else "Striker")
        created_str = story.created_at.strftime("%d %B %Y") if story.created_at else "-"
        paragraphs_html = "".join(
            f"<p style='margin-bottom:18px;'>{p.strip()}</p>"
            for p in story.content.split("\n\n") if p.strip()
        )
        public_html = f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{story.title} — KICKDIARY 26 Shared Story</title>
  <link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Montserrat:wght@400;600;700&display=swap" rel="stylesheet" />
  <style>
    body {{
      margin: 0;
      min-height: 100vh;
      background-color: #0a0e17;
      background-image: radial-gradient(ellipse 80% 50% at 50% 0%, rgba(229,169,60,0.15), transparent 70%);
      color: #dfe2ef;
      font-family: 'Montserrat', sans-serif;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 40px 20px;
    }}
    .card {{
      max-width: 780px;
      width: 100%;
      background: rgba(24, 27, 37, 0.9);
      border: 1px solid rgba(229, 169, 60, 0.35);
      border-radius: 18px;
      padding: 36px 40px;
      box-shadow: 0 12px 40px rgba(0, 0, 0, 0.75);
    }}
    .brand-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid rgba(255,255,255,0.1);
      padding-bottom: 16px;
      margin-bottom: 24px;
    }}
    .brand {{
      font-family: 'Bebas Neue', sans-serif;
      font-size: 28px;
      letter-spacing: 2px;
      color: #ffffff;
    }}
    .brand span {{ color: #ffc665; }}
    .badge {{
      background: rgba(229, 169, 60, 0.2);
      color: #ffc665;
      border: 1px solid rgba(229, 169, 60, 0.4);
      padding: 4px 12px;
      border-radius: 6px;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 1px;
    }}
    h1 {{
      font-family: 'Bebas Neue', sans-serif;
      font-size: 42px;
      letter-spacing: 1.5px;
      color: #ffffff;
      margin: 0 0 14px 0;
      line-height: 1.15;
    }}
    .meta {{
      font-size: 12px;
      color: #d4c4b0;
      margin-bottom: 28px;
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
    }}
    .content {{
      font-size: 15px;
      line-height: 1.85;
      color: #e5e7eb;
      text-align: justify;
    }}
    .footer {{
      margin-top: 32px;
      padding-top: 18px;
      border-top: 1px solid rgba(255,255,255,0.1);
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12px;
      color: #9ca3af;
    }}
    .btn {{
      background: #e5a93c;
      color: #0a0e17;
      text-decoration: none;
      font-family: 'Bebas Neue', sans-serif;
      font-size: 18px;
      letter-spacing: 1px;
      padding: 8px 20px;
      border-radius: 6px;
      font-weight: 700;
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="brand-bar">
      <div class="brand">KICK<span>DIARY</span> 26 — SHARED STORY</div>
      <span class="badge">{story.story_type} • {story.narrative_style} ({story.language})</span>
    </div>
    <h1>{story.title}</h1>
    <div class="meta">
      <span><strong>Pemain:</strong> {author_name} ({author_pos})</span>
      <span>•</span>
      <span><strong>Diterbitkan:</strong> {created_str}</span>
    </div>
    <div class="content">
      {paragraphs_html}
    </div>
    <div class="footer">
      <span>Dibagikan melalui Tautan Resmi KickDiary</span>
      <a href="/?shared_story={story.id}" class="btn">BUKA DI APLIKASI KICKDIARY</a>
    </div>
  </div>
</body>
</html>"""
        return HTMLResponse(content=public_html, status_code=200)

    return story


def _get_storage_dir(subfolder: str) -> str:
    """Mendapatkan direktori bucket storage (aman untuk read-only filesystem Vercel dengan fallback /tmp)."""
    if os.environ.get("VERCEL"):
        base_dir = os.path.join("/tmp", "kickdiary_storage", subfolder)
        os.makedirs(base_dir, exist_ok=True)
        return base_dir
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static", "storage", subfolder))
    try:
        os.makedirs(base_dir, exist_ok=True)
        return base_dir
    except OSError:
        fallback_dir = os.path.join("/tmp", "kickdiary_storage", subfolder)
        os.makedirs(fallback_dir, exist_ok=True)
        return fallback_dir


def _upload_static_html_to_storage(story: Story, app_share_url: str, base_url: str) -> str:
    """
    Langkah 7-8 Sequence Diagram UC-025: uploadFileStatisHTML(data) -> return urlFile.
    Membuat file statis HTML di bucket storage lengkap dengan OpenGraph meta tags untuk
    preview cepat media sosial dan pengalihan otomatis ke gerbang autentikasi KICKDIARY (FR-020).
    """
    shares_dir = _get_storage_dir("shares")
    filename = f"story_{story.id}.html"
    file_path = os.path.join(shares_dir, filename)
    snippet = (story.content or "")[:180].replace('"', "&quot;").replace("\n", " ")
    safe_title = (story.title or "KickDiary Story").replace('"', "&quot;")

    static_html = f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="utf-8" />
  <title>KICKDIARY — {safe_title}</title>
  <meta property="og:title" content="KICKDIARY — {safe_title}" />
  <meta property="og:description" content="{snippet}..." />
  <meta property="og:type" content="article" />
  <meta http-equiv="refresh" content="0; url={app_share_url}" />
</head>
<body style="background:#0d1117;color:#f8fafc;font-family:sans-serif;text-align:center;padding:48px;">
  <h2>KICKDIARY — {safe_title}</h2>
  <p>Mengarahkan ke halaman KICKDIARY (Wajib Login untuk membaca narasi lengkap)...</p>
  <p><a href="{app_share_url}" style="color:#fbbf24;">Klik di sini jika belum dialihkan</a></p>
  <script>window.location.replace("{app_share_url}");</script>
</body>
</html>"""

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(static_html)

    cloud_url = upload_raw_bytes_to_cloudinary(
        static_html.encode("utf-8"),
        filename=filename,
        mime_type="text/html",
        folder="kickdiary/shares",
    )
    return cloud_url or f"{base_url}/static/storage/shares/{filename}"


def _upload_pdf_to_storage(story_id: int, pdf_bytes: bytes) -> str:
    """
    Langkah 8-9 Sequence Diagram UC-024: uploadPDFKeStorage(file) -> return urlPDF.
    Menyimpan file PDF terformat profesional ke Cloudinary (fallback lokal storage).
    """
    pdfs_dir = _get_storage_dir("pdfs")
    filename = f"KICKDIARY_Story_{story_id}.pdf"
    file_path = os.path.join(pdfs_dir, filename)
    with open(file_path, "wb") as f:
        f.write(pdf_bytes)

    cloud_url = upload_raw_bytes_to_cloudinary(
        pdf_bytes,
        filename=filename,
        mime_type="application/pdf",
        folder="kickdiary/pdfs",
    )
    return cloud_url or f"/static/storage/pdfs/{filename}"


@router.post("/{story_id}/share", response_model=StoryShareResponse)
def share_story_link(
    story_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-025 Membagikan Story.
    Menghasilkan tautan unik yang dapat dibagikan melalui salin link atau media sosial (FR-020, SDD Hal. 58).
    """
    story = db.query(Story).filter(
        Story.id == story_id,
        Story.user_id == current_user.id
    ).first()
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story tidak ditemukan."
        )

    base_url = str(request.base_url).rstrip("/")
    share_url = f"{base_url}/api/stories/public/{story.id}"
    app_share_url = f"{base_url}/?shared_story={story.id}"

    try:
        static_storage_url = _upload_static_html_to_storage(story, app_share_url, base_url)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Gagal membuat link share, coba lagi"
        )

    log = ActivityLog(
        user_id=current_user.id,
        activity_type="SHARE_STORY",
        description=f"Membuat tautan share untuk Story #{story.id} ({story.title})."
    )
    db.add(log)
    db.commit()

    return {
        "story_id": story.id,
        "title": story.title,
        "share_url": share_url,
        "app_share_url": app_share_url,
        "static_storage_url": static_storage_url,
        "message": "Tautan story berhasil dibuat dan siap dibagikan."
    }


def _pdf_escape(text: str) -> str:
    """Membersihkan karakter spesial untuk stream teks PDF standar."""
    safe = (
        (text or "")
        .replace("—", "-")
        .replace("–", "-")
        .replace("“", '"')
        .replace("”", '"')
        .replace("’", "'")
        .replace("‘", "'")
    )
    safe = safe.encode("latin-1", "replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _generate_story_pdf_bytes(
    story: Story,
    current_user: User,
    layout_badge: str,
    created_str: str,
    summary_line: str,
) -> bytes:
    """
    Generator PDF A4 standar (%PDF-1.4) untuk UC-024 Mengekspor Diary ke PDF.
    Menyusun kop KICKDIARY, badge layout (SEASON REVIEW OFFICIAL REPORT / MATCH STORY OFFICIAL REPORT),
    metadata pemain, kotak ringkasan statistik, judul, dan paragraf narasi.
    """
    stream_lines = [
        "BT",
        "/F2 18 Tf",
        "50 790 Td",
        f"(KICKDIARY - {_pdf_escape(layout_badge)}) Tj",
        "/F1 10 Tf",
        "0 -22 Td",
        f"(Pemain: {_pdf_escape(current_user.full_name)} ({_pdf_escape(current_user.position or 'Striker')}) | Tier: {_pdf_escape(current_user.tier)}) Tj",
        "0 -15 Td",
        f"(Kategori: {_pdf_escape(story.story_type)} | Gaya: {_pdf_escape(story.narrative_style)} ({_pdf_escape(story.language)}) | Tanggal: {_pdf_escape(created_str)}) Tj",
        "0 -18 Td",
        f"({_pdf_escape(summary_line)}) Tj",
        "/F2 14 Tf",
        "0 -26 Td",
        f"({_pdf_escape(story.title)}) Tj",
        "/F1 11 Tf",
        "0 -10 Td",
    ]

    y_cursor = 699
    paragraphs = [p.strip() for p in (story.content or "").split("\n") if p.strip()]
    for para in paragraphs:
        wrapped = textwrap.wrap(para, width=82) or [""]
        for line in wrapped:
            if y_cursor < 65:
                break
            stream_lines.append("0 -15 Td")
            stream_lines.append(f"({_pdf_escape(line)}) Tj")
            y_cursor -= 15
        if y_cursor >= 65:
            stream_lines.append("0 -8 Td")
            y_cursor -= 8

    stream_lines.append("0 -24 Td")
    stream_lines.append(f"(Arsip Catatan Pertandingan Resmi - KickDiary | Dokumen #{story.id:04d}) Tj")
    stream_lines.append("ET")

    content_stream = "\n".join(stream_lines).encode("latin-1", "replace")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
        f"6 0 obj\n<< /Length {len(content_stream)} >>\nstream\n".encode("latin-1")
        + content_stream
        + b"\nendstream\nendobj\n",
    ]

    pdf_buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf_buf))
        pdf_buf.extend(obj)

    xref_pos = len(pdf_buf)
    pdf_buf.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    pdf_buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf_buf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    pdf_buf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return bytes(pdf_buf)


@router.get("/{story_id}/export-pdf")
def export_story_pdf(
    story_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-024 Mengekspor Diary ke PDF.
    Menghasilkan dokumen resmi berformat A4 (.pdf) siap unduh untuk narasi story (FR-019, FR-023).
    Membedakan layout khusus Season Review dan layout Match Story sesuai SRS UC-024 Alt Flow 5.1a.
    """
    # Validasi Tier: Khusus pengguna Premium atau Tim (UC-024 Langkah 3 & Exc Flow 3.1a)
    if current_user.tier not in ("Premium", "Tim"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Fitur ekspor PDF khusus pengguna Premium/Tim"
        )

    story = db.query(Story).filter(
        Story.id == story_id,
        Story.user_id == current_user.id
    ).first()
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story tidak ditemukan."
        )

    is_season_review = (story.story_type == "Season Review")
    layout_badge = "SEASON REVIEW OFFICIAL REPORT" if is_season_review else "MATCH STORY OFFICIAL REPORT"
    created_str = story.created_at.strftime("%d %B %Y") if story.created_at else "-"

    if is_season_review:
        summary_line = "EVALUASI PERJALANAN MUSIM: Laporan rangkuman performa dan konsistensi pertandingan sepanjang musim."
    elif story.match:
        m = story.match
        m_time = getattr(m, "match_time", "15:30") or "15:30"
        summary_line = (
            f"Laga: {m.team_name or 'Tim Anda'} vs {m.opponent} ({m.score_home}-{m.score_away}) | "
            f"Kick-off: {m.match_date} {m_time} WIB | Statistik: {m.goals} Gol, {m.assists} Assist ({m.position})"
        )
    else:
        summary_line = f"Dokumen Narasi Resmi KickDiary ({story.story_type})"

    try:
        pdf_bytes = _generate_story_pdf_bytes(
            story=story,
            current_user=current_user,
            layout_badge=layout_badge,
            created_str=created_str,
            summary_line=summary_line,
        )
        pdf_storage_url = _upload_pdf_to_storage(story.id, pdf_bytes)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Gagal membuat PDF, coba lagi"
        )

    log = ActivityLog(
        user_id=current_user.id,
        activity_type="EXPORT_STORY_PDF",
        description=f"Mengekspor {story.story_type} #{story.id} ({story.title}) ke dokumen PDF."
    )
    db.add(log)
    db.commit()

    filename = f"KICKDIARY_Story_{story.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Storage-Url": pdf_storage_url,
        },
    )


@router.get("", response_model=List[StoryResponse])
def get_user_stories(
    story_type: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-022 Melihat Histori Story.
    Mengambil seluruh narasi cerita milik pengguna dalam urutan kronologis terbaru,
    mendukung filter berdasarkan jenis story (Match Story / Season Review) sesuai SRS Hal. 40-41 & SDD Hal. 55.
    """
    query = db.query(Story).filter(Story.user_id == current_user.id)
    if story_type and story_type.strip() and story_type.strip().upper() != "ALL":
        query = query.filter(Story.story_type == story_type.strip())
    return query.order_by(Story.created_at.desc()).all()


@router.get("/{story_id}", response_model=StoryResponse)
def get_single_story(
    story_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Membaca detail lengkap narasi story tertentu."""
    story = db.query(Story).filter(
        Story.id == story_id,
        Story.user_id == current_user.id
    ).first()
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story tidak ditemukan."
        )
    return story


@router.delete("/{story_id}")
def delete_story(
    story_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    UC-023 Menghapus Story.
    Menghapus narasi yang tidak diinginkan dari histori story (FR-018).
    """
    story = db.query(Story).filter(
        Story.id == story_id,
        Story.user_id == current_user.id
    ).first()
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story tidak ditemukan."
        )

    db.delete(story)
    db.commit()
    return {"message": "Story berhasil dihapus dari histori."}


# ==============================================================================
# STUDIO NASKAH VIDEO (NARASI -> STORYBOARD JSON SIAP-REMOTION, BAB 6.19)
# Kuota: Free maksimal 3x, Premium & Tim tanpa batas
# ==============================================================================

FREE_VIDEO_SCRIPT_LIMIT = 3


def _serialize_video_script(vs: VideoScript, used_quota: int, quota_limit: Optional[int]) -> VideoScriptResponse:
    raw_scenes = vs.scenes_json if isinstance(vs.scenes_json, list) else []
    scenes = [
        VideoSceneItem(
            scene_number=int(s.get("scene_number") or idx + 1),
            scene_title=str(s.get("scene_title") or f"SCENE {idx + 1}"),
            duration_sec=max(2, min(30, int(s.get("duration_sec") or 8))),
            on_screen_text=str(s.get("on_screen_text") or ""),
            voiceover=str(s.get("voiceover") or ""),
            visual_cue=str(s.get("visual_cue") or ""),
        )
        for idx, s in enumerate(raw_scenes)
        if isinstance(s, dict)
    ]
    return VideoScriptResponse(
        id=vs.id,
        story_id=vs.story_id,
        title=vs.title,
        aspect_ratio=vs.aspect_ratio,
        target_duration=vs.target_duration,
        video_style=vs.video_style,
        language=vs.language,
        scenes=scenes,
        used_quota=used_quota,
        quota_limit=quota_limit,
        created_at=vs.created_at,
    )


@router.get("/{story_id}/video-scripts", response_model=VideoScriptListResponse)
def list_story_video_scripts(
    story_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mengambil riwayat naskah video yang sudah pernah dibuat untuk story ini beserta info kuota."""
    story = db.query(Story).filter(
        Story.id == story_id,
        Story.user_id == current_user.id,
    ).first()
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story tidak ditemukan.",
        )

    used_quota = db.query(VideoScript).filter(VideoScript.user_id == current_user.id).count()
    quota_limit = FREE_VIDEO_SCRIPT_LIMIT if current_user.tier == "Free" else None

    rows = (
        db.query(VideoScript)
        .filter(VideoScript.story_id == story.id, VideoScript.user_id == current_user.id)
        .order_by(VideoScript.created_at.desc())
        .all()
    )
    return VideoScriptListResponse(
        used_quota=used_quota,
        quota_limit=quota_limit,
        scripts=[_serialize_video_script(r, used_quota, quota_limit) for r in rows],
    )


@router.post("/{story_id}/video-script", response_model=VideoScriptResponse, status_code=status.HTTP_201_CREATED)
def create_story_video_script(
    story_id: int,
    payload: VideoScriptGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Mengubah narasi Story menjadi Naskah Video Terstruktur (5 Scene JSON siap-Remotion).
    Paket Free dibatasi maksimal 3x generate; paket Premium & Tim tanpa batas.
    """
    story = db.query(Story).filter(
        Story.id == story_id,
        Story.user_id == current_user.id,
    ).first()
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story tidak ditemukan.",
        )

    used_quota = db.query(VideoScript).filter(VideoScript.user_id == current_user.id).count()
    quota_limit = FREE_VIDEO_SCRIPT_LIMIT if current_user.tier == "Free" else None
    if quota_limit is not None and used_quota >= quota_limit:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Kuota Naskah Video paket Free (maksimal {FREE_VIDEO_SCRIPT_LIMIT}x) telah habis. Upgrade ke Premium atau Tim untuk akses tanpa batas.",
        )

    aspect_ratio = "16:9" if (payload.aspect_ratio or "").strip() == "16:9" else "9:16"
    target_duration = max(15, min(120, int(payload.target_duration or 60)))
    video_style = (payload.video_style or "Dramatis").strip()

    result = generate_video_script_from_story(
        story_title=story.title,
        story_content=story.content,
        story_type=story.story_type,
        aspect_ratio=aspect_ratio,
        target_duration=target_duration,
        video_style=video_style,
        language=story.language,
    )

    new_vs = VideoScript(
        user_id=current_user.id,
        story_id=story.id,
        title=story.title,
        aspect_ratio=aspect_ratio,
        target_duration=target_duration,
        video_style=video_style,
        language=story.language,
        scenes_json=result["scenes"],
    )
    db.add(new_vs)
    db.add(
        ActivityLog(
            user_id=current_user.id,
            activity_type="GENERATE_VIDEO_SCRIPT",
            description=f"User {current_user.email} membuat Naskah Video ({aspect_ratio}, {target_duration}d) untuk story '{story.title}'.",
        )
    )
    db.commit()
    db.refresh(new_vs)

    return _serialize_video_script(new_vs, used_quota + 1, quota_limit)



@router.post("/player-match-spotlight", response_model=StoryResponse, status_code=status.HTTP_201_CREATED)
def generate_player_match_spotlight(
    req: PlayerMatchSpotlightRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Menghasilkan ulasan berita performa pemain profesional pada 1 laga spesifik (Player Spotlight)
    untuk media massa & konten kreator (Bab 6.20). Tidak mengubah statistik resmi per musim pemain.
    """
    ui_lang = (request.headers.get("X-App-Lang") or "id").lower()
    is_en = ui_lang.startswith("en")

    if req.goals > req.score_team:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Player goals cannot exceed the club's score."
                if is_en
                else "Jumlah gol pemain tidak boleh melebihi skor tim."
            ),
        )
    if req.assists > req.score_team:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Player assists cannot exceed the club's score."
                if is_en
                else "Jumlah assist pemain tidak boleh melebihi skor tim."
            ),
        )
    if req.goals + req.assists > req.score_team:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Total goals + assists cannot exceed the club's score."
                if is_en
                else "Total gol + assist pemain tidak boleh melebihi skor tim."
            ),
        )

    player = db.query(PlayerCache).filter(PlayerCache.id == req.player_id).first()
    if not player:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Player profile not found." if is_en else "Profil pemain tidak ditemukan.",
        )

    formatted_opponent = format_club_name(req.opponent)
    if is_same_club(player.club, formatted_opponent):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Opponent team cannot be the same as {player.name}'s current club ({player.club})."
                if is_en
                else f"Tim lawan tidak boleh sama dengan klub yang sedang dibela {player.name} ({player.club})."
            ),
        )

    moment_check = validate_football_moment(
        req.key_moment,
        target_language=req.language,
        ui_lang=ui_lang,
    )
    if not moment_check["valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=moment_check["reason"],
        )

    spotlight_payload = req.model_dump()
    spotlight_payload["opponent"] = formatted_opponent
    spotlight_payload["venue"] = "Away" if (req.venue or "").strip().lower() == "away" else "Home"

    result = generate_player_match_spotlight_narrative(
        player_profile={
            "name": player.name,
            "club": player.club,
            "position": player.position,
            "nationality": player.nationality,
        },
        spotlight_data=spotlight_payload,
        style=req.narrative_style,
        language=req.language,
    )

    new_story = Story(
        user_id=current_user.id,
        story_type="Player Spotlight",
        title=result["title"],
        content=result["content"],
        narrative_style=req.narrative_style,
        language=req.language,
    )
    db.add(new_story)
    db.add(
        ActivityLog(
            user_id=current_user.id,
            activity_type="GENERATE_PLAYER_SPOTLIGHT",
            description=f"User {current_user.email} membuat ulasan 1 laga ({player.name} vs {formatted_opponent}).",
        )
    )
    db.commit()
    db.refresh(new_story)
    return new_story
