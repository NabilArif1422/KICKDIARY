import pytest
from app.models import User, ClubCache
from app.security import hash_password, create_access_token


def _make_headers(db_session, email: str, tier: str):
    user = User(
        email=email,
        password_hash=hash_password("password123"),
        full_name=f"User {tier}",
        role="User",
        tier=tier,
        status="Active",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    token = create_access_token(data={"sub": str(user.id), "role": "User"})
    return {"Authorization": f"Bearer {token}"}


def test_uc013_club_story_exclusive_for_tim_tier(client, db_session):
    """UC-013: Pengguna Free dan Premium individu ditolak (403); hanya paket Tim yang diizinkan."""
    club = ClubCache(
        name="FC Barcelona",
        league="La Liga",
        country="Spain",
        history_summary="Raksasa Catalunya dengan filosofi Tiki-Taka.",
        trophies="27x La Liga, 5x UCL",
        season_record="38 Laga | 28M 5S 5K",
    )
    db_session.add(club)
    db_session.commit()
    db_session.refresh(club)

    free_h = _make_headers(db_session, "free_club@test.com", "Free")
    prem_h = _make_headers(db_session, "prem_club@test.com", "Premium")

    res_free = client.post("/api/stories/club-story", json={"club_id": club.id}, headers=free_h)
    assert res_free.status_code == 403
    assert "paket Tim" in res_free.json()["detail"]

    res_prem = client.post("/api/stories/club-story", json={"club_id": club.id}, headers=prem_h)
    assert res_prem.status_code == 403
    assert "paket Tim" in res_prem.json()["detail"]


def test_uc013_club_story_happy_ending_and_match_aggregation(client, db_session):
    """UC-013 [Happy Ending & Alt Flow 3.1a Formal]: Paket Tim generate Club Story + agregasi match 1 musim."""
    tim_h = _make_headers(db_session, "barca_admin@test.com", "Tim")

    # Tambahkan klub manual via API khusus paket Tim
    create_res = client.post(
        "/api/clubs",
        json={
            "name": "FC Barcelona",
            "league": "La Liga",
            "country": "Spain",
            "history_summary": "Klub legendaris Catalunya.",
            "trophies": "27x La Liga",
            "season_record": "38 Laga | 28 Menang",
        },
        headers=tim_h,
    )
    assert create_res.status_code == 201
    club_id = create_res.json()["id"]

    # Tambahkan 1 pertandingan AMATIR pribadi (TIDAK BOLEH bocor ke Club Story!)
    client.post(
        "/api/matches",
        json={
            "match_date": "2026-05-09",
            "team_name": "Tim Tarkam Pribadi",
            "opponent": "Lawan Amatir Pribadi FC",
            "score_home": 2,
            "score_away": 0,
            "position": "ST - Striker",
            "goals": 2,
        },
        headers=tim_h,
    )

    # Tambahkan 1 pertandingan khusus KLUB (terisolasi di club_matches)
    cm_res = client.post(
        f"/api/clubs/{club_id}/matches",
        json={
            "match_date": "2026-05-10",
            "opponent": "Real Madrid",
            "score_home": 4,
            "score_away": 1,
            "competition": "La Liga",
        },
        headers=tim_h,
    )
    assert cm_res.status_code == 201

    res = client.post(
        "/api/stories/club-story",
        json={
            "club_id": club_id,
            "season_name": "Musim 2025/2026",
            "include_match_aggregation": True,
            "narrative_style": "Formal",
            "language": "Indonesia",
        },
        headers=tim_h,
    )
    assert res.status_code == 201
    data = res.json()
    assert data["story_type"] == "Club Story"
    assert "FC Barcelona" in data["title"]
    assert "Real Madrid" in data["content"]
    assert "Lawan Amatir Pribadi FC" not in data["content"]


def test_uc013_club_story_incomplete_data_and_llm_error(client, db_session, monkeypatch):
    """UC-013 Exc Flow 2.1a ('Data klub tidak cukup untuk generate story') & 5.1a ('Gagal generate story')."""
    tim_h = _make_headers(db_session, "media_tim@test.com", "Tim")

    empty_club = ClubCache(name="Klub Kosong FC")
    db_session.add(empty_club)
    db_session.commit()
    db_session.refresh(empty_club)

    res_empty = client.post(
        "/api/stories/club-story",
        json={"club_id": empty_club.id, "include_match_aggregation": False},
        headers=tim_h,
    )
    assert res_empty.status_code == 400
    assert res_empty.json()["detail"] == "Data klub tidak cukup untuk generate story"

    valid_club = ClubCache(name="Persib Bandung", trophies="3x Liga 1")
    db_session.add(valid_club)
    db_session.commit()
    db_session.refresh(valid_club)

    def mock_llm_err(*args, **kwargs):
        raise RuntimeError("LLM Error")

    monkeypatch.setattr("app.routers.story_router.generate_club_story_narrative", mock_llm_err)
    res_err = client.post(
        "/api/stories/club-story",
        json={"club_id": valid_club.id},
        headers=tim_h,
    )
    assert res_err.status_code == 503
    assert res_err.json()["detail"] == "Gagal generate story"
