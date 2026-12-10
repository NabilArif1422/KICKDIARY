import os
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks, status
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db, SessionLocal
from app.models import User, PlayerCache, PlayerCustomStat
from app.schemas import (
    PlayerSearchResponse,
    PlayerSearchItem,
    PlayerManualCreate,
    PlayerSeasonStatItem,
    PlayerCustomStatCreate,
    PlayerCustomStatResponse,
    PlayerProfileDetailResponse,
)
from app.security import get_current_user
from app.services.scraper_service import search_players_external, enrich_player_stats_live, ScrapingTimeoutError
from app.services.football_validator import validate_and_resolve_football_metric

router = APIRouter(prefix="/api/players", tags=["Players"])


def _save_players_to_cache(db: Session, scraped_items: list[dict]) -> list[PlayerCache]:
    """Menyimpan hasil scraping ke tabel players_cache tanpa duplikasi nama."""
    saved_players: list[PlayerCache] = []
    for item in scraped_items:
        existing = (
            db.query(PlayerCache)
            .filter(PlayerCache.name.ilike(item["name"]))
            .first()
        )
        if existing:
            saved_players.append(existing)
            continue

        new_player = PlayerCache(
            name=item["name"],
            club=item.get("club"),
            position=item.get("position"),
            nationality=item.get("nationality"),
            age=item.get("age"),
            market_value=item.get("market_value"),
            photo_url=item.get("photo_url"),
            transfermarkt_url=item.get("transfermarkt_url"),
            fbref_url=item.get("fbref_url"),
            stats_json=item.get("stats_json") or {},
        )
        db.add(new_player)
        saved_players.append(new_player)

    db.commit()
    for p in saved_players:
        db.refresh(p)
    return saved_players


def _background_scrape_and_cache(keyword: str) -> None:
    """Job background jika scraping awal terkena timeout."""
    db = SessionLocal()
    try:
        scraped, _ = search_players_external(keyword, timeout_sec=15.0)
        if scraped:
            _save_players_to_cache(db, scraped)
    except Exception:
        pass
    finally:
        db.close()


@router.get("/search", response_model=PlayerSearchResponse)
def search_players(
    background_tasks: BackgroundTasks,
    q: str = Query(..., description="Nama pemain yang dicari"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    keyword = q.strip()
    if len(keyword) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Masukkan minimal 2 karakter nama pemain.",
        )

    # 1. Cek database cache lokal terlebih dahulu (Alur Alternatif 4.1a)
    cached_players = (
        db.query(PlayerCache)
        .filter(PlayerCache.name.ilike(f"%{keyword}%"))
        .order_by(PlayerCache.name.asc())
        .limit(20)
        .all()
    )

    if cached_players:
        items = [
            PlayerSearchItem(
                id=p.id,
                name=p.name,
                club=p.club,
                position=p.position,
                nationality=p.nationality,
                age=p.age,
                market_value=p.market_value,
                photo_url=p.photo_url,
                source="cache",
            )
            for p in cached_players
        ]
        return PlayerSearchResponse(
            query=keyword,
            source="cache",
            message=None,
            results=items,
        )

    # 2. Jika belum ada di cache, jalankan scraping ke Transfermarkt & FBRef
    try:
        scraped_players, _ = search_players_external(keyword, timeout_sec=5.0)
    except ScrapingTimeoutError:
        background_tasks.add_task(_background_scrape_and_cache, keyword)
        return PlayerSearchResponse(
            query=keyword,
            source="timeout",
            message="Data sedang diproses di background, silakan cek lagi dalam 1 menit",
            results=[],
        )

    if not scraped_players:
        return PlayerSearchResponse(
            query=keyword,
            source="empty",
            message="Pemain tidak ditemukan, coba nama lain",
            results=[],
        )

    # 3. Simpan hasil scraping ke database cache lokal lalu tampilkan ke user
    saved = _save_players_to_cache(db, scraped_players)
    items = [
        PlayerSearchItem(
            id=p.id,
            name=p.name,
            club=p.club,
            position=p.position,
            nationality=p.nationality,
            age=p.age,
            market_value=p.market_value,
            photo_url=p.photo_url,
            source="scraping",
        )
        for p in saved
    ]
    return PlayerSearchResponse(
        query=keyword,
        source="scraping",
        message=None,
        results=items,
    )
@router.post("/manual", response_model=PlayerSearchItem, status_code=status.HTTP_201_CREATED)
def create_player_manual_fallback(
    payload: PlayerManualCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    clean_name = payload.name.strip()
    existing = (
        db.query(PlayerCache)
        .filter(PlayerCache.name.ilike(clean_name))
        .first()
    )
    if existing:
        return PlayerSearchItem(
            id=existing.id,
            name=existing.name,
            club=existing.club,
            position=existing.position,
            nationality=existing.nationality,
            age=existing.age,
            market_value=existing.market_value,
            photo_url=existing.photo_url,
            source="cache",
        )

    new_player = PlayerCache(
        name=clean_name,
        club=payload.club or "Free Agent",
        position=payload.position or "Forward",
        nationality=payload.nationality or "Indonesia",
        age=payload.age,
        market_value=payload.market_value or "-",
        stats_json={},
    )
    db.add(new_player)
    db.commit()
    db.refresh(new_player)

    return PlayerSearchItem(
        id=new_player.id,
        name=new_player.name,
        club=new_player.club,
        position=new_player.position,
        nationality=new_player.nationality,
        age=new_player.age,
        market_value=new_player.market_value,
        photo_url=new_player.photo_url,
        source="cache",
    )


@router.get("/{player_id}", response_model=PlayerProfileDetailResponse)
def get_player_profile_detail(
    player_id: int,
    season: Optional[str] = Query(default=None, description="Filter statistik berdasarkan musim, mis. 2022/2023"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    UC-010 Melihat Profil Pemain (SRS Hal. 26-27, FR-009, SDD Hal. 43).
    Menggabungkan data identitas pemain (Transfermarkt/Cache) dan statistik performa per musim (FBRef/Cache)
    beserta filter musim dinamis dan data tambahan manual milik user (D8).
    """
    player = db.query(PlayerCache).filter(PlayerCache.id == player_id).first()
    if not player:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profil pemain tidak ditemukan.",
        )

    stats_data = dict(player.stats_json) if isinstance(player.stats_json, dict) else {}
    raw_seasons = stats_data.get("seasons", [])
    if not isinstance(raw_seasons, list):
        raw_seasons = []

    # Auto-enrich on-demand jika pemain ada di cache tapi belum punya statistik musim (misal cache lama TheSportsDB)
    if len(raw_seasons) == 0 and not os.environ.get("PYTEST_CURRENT_TEST"):
        enriched = enrich_player_stats_live(
            player_name=player.name,
            tm_player_id=stats_data.get("tm_player_id"),
            default_club=player.club,
        )
        if enriched.get("seasons"):
            raw_seasons = enriched["seasons"]
            stats_data["seasons"] = raw_seasons
            stats_data["source_api"] = "Transfermarkt API"
            if enriched.get("tm_player_id"):
                stats_data["tm_player_id"] = enriched["tm_player_id"]
            player.stats_json = stats_data
            if enriched.get("market_value") and enriched["market_value"] != "-":
                player.market_value = enriched["market_value"]
            if enriched.get("club") and not player.club:
                player.club = enriched["club"]
            if enriched.get("age") and not player.age:
                player.age = enriched["age"]
            if enriched.get("transfermarkt_url") and not player.transfermarkt_url:
                player.transfermarkt_url = enriched["transfermarkt_url"]
            db.commit()
            db.refresh(player)

    all_season_items: list[PlayerSeasonStatItem] = []
    for s in raw_seasons:
        if isinstance(s, dict) and s.get("season"):
            all_season_items.append(
                PlayerSeasonStatItem(
                    season=str(s.get("season")),
                    club=s.get("club") or player.club,
                    appearances=int(s.get("appearances") or 0),
                    goals=int(s.get("goals") or 0),
                    assists=int(s.get("assists") or 0),
                    minutes=int(s.get("minutes") or 0),
                    xg=float(s["xg"]) if s.get("xg") is not None else None,
                    xa=float(s["xa"]) if s.get("xa") is not None else None,
                    rating=float(s["rating"]) if s.get("rating") is not None else None,
                )
            )

    available_seasons = sorted(
        list({item.season for item in all_season_items}),
        reverse=True,
    )

    selected_season = "all"
    filtered_stats = all_season_items
    if season and season.strip() and season.strip().lower() != "all":
        selected_season = season.strip()
        filtered_stats = [
            item for item in all_season_items if item.season.lower() == selected_season.lower()
        ]

    # Ambil data statistik tambahan manual (D8 - UC-011)
    custom_stats_query = db.query(PlayerCustomStat).filter(
        PlayerCustomStat.player_id == player.id,
        PlayerCustomStat.user_id == current_user.id,
    )
    if selected_season != "all":
        custom_stats_query = custom_stats_query.filter(
            PlayerCustomStat.season.in_([selected_season, "Semua Musim"])
        )
    custom_stats = custom_stats_query.order_by(PlayerCustomStat.created_at.desc()).all()

    # Penanganan graceful jika Transfermarkt / FBRef parsial (UC-010 Exc Flow 1.1a & 2.1a)
    transfermarkt_available = bool(player.market_value and player.market_value.strip() not in ("", "-"))
    fbref_available = len(all_season_items) > 0

    return PlayerProfileDetailResponse(
        id=player.id,
        name=player.name,
        club=player.club,
        position=player.position,
        nationality=player.nationality,
        age=player.age,
        market_value=player.market_value if transfermarkt_available else None,
        photo_url=player.photo_url,
        transfermarkt_available=transfermarkt_available,
        fbref_available=fbref_available,
        selected_season=selected_season,
        available_seasons=available_seasons,
        season_stats=filtered_stats,
        custom_stats=custom_stats,
    )


@router.post("/{player_id}/custom-stats", response_model=PlayerCustomStatResponse, status_code=status.HTTP_201_CREATED)
def add_player_custom_stat(
    player_id: int,
    payload: PlayerCustomStatCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    UC-011 Menambahkan Data Tambahan Pemain Real (SRS Hal. 28, FR-010, SDD Hal. 44).
    Menyimpan data statistik manual secara inline ke Data Store D8 (player_custom_stats).
    """
    player = db.query(PlayerCache).filter(PlayerCache.id == player_id).first()
    if not player:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profil pemain tidak ditemukan.",
        )

    # Validasi Exc Flow 5.1a: Nama metrik kosong
    clean_metric = (payload.metric_name or "").strip()
    if not clean_metric:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nama metrik wajib diisi",
        )

    # Validasi AI + Deteksi Typo + Penentuan Parameter/Satuan Otomatis
    validation = validate_and_resolve_football_metric(clean_metric)
    if not validation["valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=validation["reason"] or "Nama metrik harus berupa statistik sepakbola yang valid tanpa typo.",
        )

    # Validasi Exc Flow 5.1b: Nilai bukan angka
    raw_value = str(payload.metric_value if payload.metric_value is not None else "").strip()
    try:
        numeric_value = float(raw_value.replace(",", "."))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nilai harus berupa angka",
        )

    clean_season = (payload.season or "Semua Musim").strip() or "Semua Musim"
    if clean_season.lower() == "all":
        clean_season = "Semua Musim"

    new_stat = PlayerCustomStat(
        player_id=player.id,
        user_id=current_user.id,
        season=clean_season,
        metric_name=validation["canonical_name"],
        metric_value=numeric_value,
        unit=validation["unit"],
    )
    db.add(new_stat)
    db.commit()
    db.refresh(new_stat)
    return new_stat
    