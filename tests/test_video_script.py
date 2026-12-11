import pytest
from app.models import User, Story


def _setup_user_and_story(client, db_session, email: str, tier: str = "Free"):
    client.post("/api/auth/register", json={
        "full_name": "Creator Tester",
        "email": email,
        "password": "password123",
    })
    user = db_session.query(User).filter(User.email == email).first()
    user.tier = tier
    story = Story(
        user_id=user.id,
        story_type="Match Story",
        title="Kemenangan Dramatis di Stadion Gelora",
        content=(
            "Laga berjalan sengit sejak menit pertama. Striker utama mencetak dua gol indah "
            "dan satu assist krusial yang memastikan kemenangan 3-1. Sorak penonton menggema "
            "sepanjang stadion hingga peluit akhir dibunyikan."
        ),
        narrative_style="Dramatis",
        language="Indonesia",
    )
    db_session.add(story)
    db_session.commit()
    db_session.refresh(story)

    login = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, story.id


def test_video_script_free_tier_quota_3x_and_block_4th(client, db_session):
    """Paket Free maksimal 3x generate naskah video (9:16 & 16:9); percobaan ke-4 ditolak HTTP 403."""
    headers, story_id = _setup_user_and_story(client, db_session, "free_vid@test.com", tier="Free")

    for i, ratio in enumerate(["9:16", "16:9", "9:16"], 1):
        res = client.post(
            f"/api/stories/{story_id}/video-script",
            json={"aspect_ratio": ratio, "target_duration": 60, "video_style": "Dramatis"},
            headers=headers,
        )
        assert res.status_code == 201
        body = res.json()
        assert body["aspect_ratio"] == ratio
        assert body["used_quota"] == i
        assert body["quota_limit"] == 3
        assert len(body["scenes"]) == 5
        assert body["scenes"][0]["scene_title"] == "HOOK"

    # Percobaan ke-4 pada akun Free wajib ditolak (403)
    res_4 = client.post(
        f"/api/stories/{story_id}/video-script",
        json={"aspect_ratio": "9:16", "target_duration": 30, "video_style": "Santai"},
        headers=headers,
    )
    assert res_4.status_code == 403
    assert "3x" in res_4.json()["detail"]

    # Riwayat tersimpan dapat dibuka tanpa memotong kuota
    list_res = client.get(f"/api/stories/{story_id}/video-scripts", headers=headers)
    assert list_res.status_code == 200
    assert list_res.json()["used_quota"] == 3
    assert len(list_res.json()["scripts"]) == 3


def test_video_script_premium_unlimited_and_idor_blocked(client, db_session):
    """Paket Premium tanpa batas kuota (4x+ berhasil); user lain tidak bisa akses story milik orang lain (404)."""
    headers_prem, story_id = _setup_user_and_story(client, db_session, "prem_vid@test.com", tier="Premium")
    for _ in range(4):
        res = client.post(
            f"/api/stories/{story_id}/video-script",
            json={"aspect_ratio": "16:9", "target_duration": 45, "video_style": "Taktis"},
            headers=headers_prem,
        )
        assert res.status_code == 201
        assert res.json()["quota_limit"] is None

    # IDOR check: user lain tidak boleh generate naskah video dari story milik orang lain
    headers_other, _ = _setup_user_and_story(client, db_session, "other_vid@test.com", tier="Premium")
    bad = client.post(
        f"/api/stories/{story_id}/video-script",
        json={"aspect_ratio": "9:16", "target_duration": 60, "video_style": "Dramatis"},
        headers=headers_other,
    )
    assert bad.status_code == 404



def test_player_refresh_cooldown_and_single_match_spotlight(client, db_session):
    """Uji tombol Perbarui Statistik (cooldown 10 menit -> 429) & Ulasan 1 Laga Pemain Pro (Player Spotlight)."""
    from app.models import PlayerCache

    headers, _ = _setup_user_and_story(client, db_session, "media_spot@test.com", tier="Tim")
    player = PlayerCache(
        name="Frenkie de Jong",
        club="FC Barcelona",
        position="CM",
        nationality="Netherlands",
        stats_json={"seasons": [{"season": "2025/2026", "appearances": 38, "goals": 1, "assists": 8, "minutes": 2569}]},
    )
    db_session.add(player)
    db_session.commit()
    db_session.refresh(player)

    # Refresh ke-1 berhasil (200), refresh ke-2 dalam <10 menit ditolak cooldown (429)
    r1 = client.post(f"/api/players/{player.id}/refresh", headers=headers)
    assert r1.status_code == 200
    r2 = client.post(f"/api/players/{player.id}/refresh", headers=headers)
    assert r2.status_code == 429

    # Validasi skor spotlight: goals + assists > score_team ditolak (400)
    bad_spot = client.post(
        "/api/stories/player-match-spotlight",
        json={
            "player_id": player.id,
            "opponent": "Real Madrid",
            "competition": "LaLiga",
            "score_team": 2,
            "score_opponent": 1,
            "minutes_played": 90,
            "goals": 2,
            "assists": 1,
        },
        headers=headers,
    )
    assert bad_spot.status_code == 400

    # Spotlight valid berhasil disimpan sebagai Player Spotlight (201)
    ok_spot = client.post(
        "/api/stories/player-match-spotlight",
        json={
            "player_id": player.id,
            "opponent": "Real Madrid",
            "competition": "LaLiga",
            "score_team": 2,
            "score_opponent": 1,
            "minutes_played": 90,
            "goals": 1,
            "assists": 1,
            "key_moment": "Umpan terobosan penentu kemenangan menit 84",
            "narrative_style": "Formal",
            "language": "Indonesia",
        },
        headers=headers,
    )
    assert ok_spot.status_code == 201
    body = ok_spot.json()
    assert body["story_type"] == "Player Spotlight"
    assert "Frenkie de Jong" in body["content"]
    assert "Real Madrid" in body["content"]
