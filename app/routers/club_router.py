import os
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models import User, ClubCache, ClubMatch
from app.schemas import (
    ClubItemResponse,
    ClubCreateRequest,
    ClubMatchCreateRequest,
    ClubMatchResponse,
)
from app.security import get_current_user
from app.services.scraper_service import search_clubs_external
from app.services.football_validator import format_club_name, is_same_club

router = APIRouter(prefix="/api/clubs", tags=["Clubs (Tier Tim)"])


@router.get("", response_model=List[ClubItemResponse])
def list_or_search_clubs(
    q: Optional[str] = Query(default=None, description="Kata kunci nama klub atau liga"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Mengambil daftar klub populer dari Data Klub Cache (D7) untuk UC-013 Generate Club Story.
    Jika kata kunci pencarian (>= 2 karakter) belum ada di cache lokal, otomatis mencari live
    via Transfermarkt API dan menyimpannya ke Neon PostgreSQL (clubs_cache).
    """
    query = db.query(ClubCache)
    clean_q = (q or "").strip()
    if clean_q:
        term = f"%{clean_q}%"
        query = query.filter(ClubCache.name.ilike(term))
    results = query.order_by(ClubCache.name.asc()).limit(30).all()

    if not results and len(clean_q) >= 2 and not os.environ.get("PYTEST_CURRENT_TEST"):
        live_clubs = search_clubs_external(clean_q, timeout_sec=10.0)
        saved: List[ClubCache] = []
        for item in live_clubs:
            existing = db.query(ClubCache).filter(ClubCache.name.ilike(item["name"])).first()
            if existing:
                saved.append(existing)
                continue
            new_club = ClubCache(
                name=item["name"],
                league=item.get("league") or "Kompetisi Resmi",
                country=item.get("country") or "International",
                founded_year=item.get("founded_year"),
                stadium=item.get("stadium") or "-",
                history_summary=item.get("history_summary") or "",
                trophies=item.get("trophies") or "",
                key_moments=item.get("key_moments") or "",
                key_squad=item.get("key_squad") or "",
                season_record=item.get("season_record") or "",
            )
            db.add(new_club)
            saved.append(new_club)
        if saved:
            db.commit()
            for c in saved:
                db.refresh(c)
            return saved

    return results


@router.post("", response_model=ClubItemResponse, status_code=status.HTTP_201_CREATED)
def create_or_add_club_manual(
    payload: ClubCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Menambahkan data klub & statistik musim klub secara manual (khusus pengguna paket Tim — Klub & Media Massa).
    """
    if current_user.tier != "Tim":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Fitur Club Story khusus pengguna paket Tim (Klub & Media Massa)",
        )

    clean_name = format_club_name(payload.name)
    existing = db.query(ClubCache).filter(ClubCache.name.ilike(clean_name)).first()
    if existing:
        existing.league = payload.league or existing.league
        existing.country = payload.country or existing.country
        existing.founded_year = payload.founded_year or existing.founded_year
        existing.stadium = payload.stadium or existing.stadium
        existing.history_summary = payload.history_summary or existing.history_summary
        existing.trophies = payload.trophies or existing.trophies
        existing.key_moments = payload.key_moments or existing.key_moments
        existing.key_squad = payload.key_squad or existing.key_squad
        existing.season_record = payload.season_record or existing.season_record
        db.commit()
        db.refresh(existing)
        return existing

    new_club = ClubCache(
        name=clean_name,
        league=payload.league or "Kompetisi Resmi",
        country=payload.country or "Indonesia",
        founded_year=payload.founded_year,
        stadium=payload.stadium or "-",
        history_summary=payload.history_summary or "",
        trophies=payload.trophies or "",
        key_moments=payload.key_moments or "",
        key_squad=payload.key_squad or "",
        season_record=payload.season_record or "",
    )
    db.add(new_club)
    db.commit()
    db.refresh(new_club)
    return new_club


@router.get("/{club_id}/matches", response_model=List[ClubMatchResponse])
def list_club_matches(
    club_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Mengambil daftar pertandingan khusus klub (terisolasi dari karir amatir pribadi)."""
    return (
        db.query(ClubMatch)
        .filter(ClubMatch.club_id == club_id, ClubMatch.user_id == current_user.id)
        .order_by(ClubMatch.match_date.desc(), ClubMatch.created_at.desc())
        .all()
    )


@router.post("/{club_id}/matches", response_model=ClubMatchResponse, status_code=status.HTTP_201_CREATED)
def add_club_match(
    club_id: int,
    payload: ClubMatchCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Mencatat hasil pertandingan khusus klub (eksklusif paket Tim, terpisah dari karir amatir)."""
    is_en = (request.headers.get("X-App-Lang") or "id").lower().startswith("en")
    if current_user.tier != "Tim":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Club Story is exclusive to the Team tier."
                if is_en
                else "Fitur Club Story khusus pengguna paket Tim (Klub & Media Massa)"
            ),
        )
    club = db.query(ClubCache).filter(ClubCache.id == club_id).first()
    if not club:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Club not found." if is_en else "Data klub tidak ditemukan.",
        )

    formatted_opp = format_club_name(payload.opponent)
    if is_same_club(club.name, formatted_opp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Opponent team cannot be the same as the club itself."
                if is_en
                else "Tim lawan tidak boleh sama dengan klub yang sedang dipilih."
            ),
        )

    club_match = ClubMatch(
        club_id=club.id,
        user_id=current_user.id,
        match_date=payload.match_date,
        opponent=formatted_opp,
        score_home=payload.score_home,
        score_away=payload.score_away,
        competition=payload.competition or club.league or "Kompetisi Resmi",
        notes=payload.notes,
    )
    db.add(club_match)
    db.commit()
    db.refresh(club_match)
    return club_match
