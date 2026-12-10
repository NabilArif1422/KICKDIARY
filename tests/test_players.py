import pytest
from unittest.mock import patch
from app.models import User, PlayerCache
from app.security import hash_password, create_access_token
from app.services.scraper_service import ScrapingTimeoutError


@pytest.fixture
def player_user_headers(db_session):
    """Menyediakan header otentikasi JWT untuk user biasa."""
    user = User(
        email="scout_player@kickdiary.com",
        password_hash=hash_password("password123"),
        full_name="Pemain Pencari",
        role="User",
        tier="Free",
        status="Active",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    token = create_access_token(data={"sub": str(user.id), "role": "User"})
    return {"Authorization": f"Bearer {token}"}


def test_search_player_from_local_cache(client, db_session, player_user_headers):
    """Jika pemain sudah ada di cache lokal, langsung kembalikan tanpa scraping ulang."""
    cached = PlayerCache(
        name="Lionel Messi",
        club="Inter Miami",
        position="Right Winger",
        nationality="Argentina",
        market_value="€25.00m",
    )
    db_session.add(cached)
    db_session.commit()

    with patch("app.routers.player_router.search_players_external") as mock_scrape:
        res = client.get("/api/players/search?q=Messi", headers=player_user_headers)

    assert res.status_code == 200
    data = res.json()
    assert data["source"] == "cache"
    assert len(data["results"]) == 1
    assert data["results"][0]["name"] == "Lionel Messi"
    mock_scrape.assert_not_called()


def test_search_player_via_scraping_and_saves_cache(client, db_session, player_user_headers):
    """Jika belum ada di cache, scraping dijalankan lalu hasilnya disimpan ke cache."""
    mocked_results = [
        {
            "name": "Kylian Mbappe",
            "club": "Real Madrid",
            "position": "Centre-Forward",
            "nationality": "France",
            "age": 26,
            "market_value": "€180.00m",
            "photo_url": None,
            "transfermarkt_url": "https://www.transfermarkt.com/kylian-mbappe/profil/spieler/342229",
            "fbref_url": "https://fbref.com/en/players/42fd9c7f/Kylian-Mbappe",
            "stats_json": {},
        }
    ]

    with patch(
        "app.routers.player_router.search_players_external",
        return_value=(mocked_results, False),
    ):
        res = client.get("/api/players/search?q=Mbappe", headers=player_user_headers)

    assert res.status_code == 200
    data = res.json()
    assert data["source"] == "scraping"
    assert len(data["results"]) == 1
    assert data["results"][0]["name"] == "Kylian Mbappe"

    # Pastikan tersimpan di database cache lokal
    saved = db_session.query(PlayerCache).filter(PlayerCache.name == "Kylian Mbappe").first()
    assert saved is not None


def test_search_player_not_found(client, player_user_headers):
    """Jika hasil kosong, tampilkan pesan sesuai spesifikasi."""
    with patch(
        "app.routers.player_router.search_players_external",
        return_value=([], False),
    ):
        res = client.get("/api/players/search?q=PemainFiktif999", headers=player_user_headers)

    assert res.status_code == 200
    data = res.json()
    assert data["source"] == "empty"
    assert data["results"] == []
    assert data["message"] == "Pemain tidak ditemukan, coba nama lain"


def test_search_player_scraping_timeout(client, player_user_headers):
    """Jika scraping timeout, kembalikan pesan proses background."""
    with patch(
        "app.routers.player_router.search_players_external",
        side_effect=ScrapingTimeoutError("timeout"),
    ):
        res = client.get("/api/players/search?q=Haaland", headers=player_user_headers)

    assert res.status_code == 200
    data = res.json()
    assert data["source"] == "timeout"
    assert data["results"] == []
    assert data["message"] == "Data sedang diproses di background, silakan cek lagi dalam 1 menit"


def test_search_player_requires_login(client):
    """Endpoint pencarian tidak boleh diakses tanpa login."""
    res = client.get("/api/players/search?q=Messi")
    assert res.status_code == 401


# ==============================================================================
# UC-010: MELIHAT PROFIL PEMAIN & FILTER MUSIM
# ==============================================================================

def test_uc010_view_player_profile_and_filter_season(client, db_session, player_user_headers):
    """UC-010 [Happy Ending & Alt Flow 4.1a]: Menampilkan profil lengkap dan memfilter musim '2022/2023'."""
    player = PlayerCache(
        name="Lionel Messi",
        club="Inter Miami CF",
        position="Right Winger",
        nationality="Argentina",
        age=38,
        market_value="€20.00m",
        stats_json={
            "seasons": [
                {"season": "2024/2025", "club": "Inter Miami CF", "appearances": 25, "goals": 21, "assists": 11, "minutes": 2040, "xg": 16.4, "xa": 9.8, "rating": 8.42},
                {"season": "2022/2023", "club": "Paris Saint-Germain", "appearances": 41, "goals": 21, "assists": 20, "minutes": 3620, "xg": 19.3, "xa": 17.5, "rating": 8.28},
            ]
        },
    )
    db_session.add(player)
    db_session.commit()
    db_session.refresh(player)

    # Semua musim
    res_all = client.get(f"/api/players/{player.id}", headers=player_user_headers)
    assert res_all.status_code == 200
    data_all = res_all.json()
    assert data_all["name"] == "Lionel Messi"
    assert data_all["transfermarkt_available"] is True
    assert data_all["fbref_available"] is True
    assert "2022/2023" in data_all["available_seasons"]
    assert len(data_all["season_stats"]) == 2

    # Filter musim 2022/2023 (SRS UC-010 Alt Flow 4.1a)
    res_filter = client.get(f"/api/players/{player.id}?season=2022/2023", headers=player_user_headers)
    assert res_filter.status_code == 200
    data_filter = res_filter.json()
    assert data_filter["selected_season"] == "2022/2023"
    assert len(data_filter["season_stats"]) == 1
    assert data_filter["season_stats"][0]["club"] == "Paris Saint-Germain"


def test_uc010_partial_data_graceful_fallback(client, db_session, player_user_headers):
    """UC-010 Exc Flow 1.1a & 2.1a: Jika market value atau statistik performa tidak tersedia, tetap tampilkan profil parsial."""
    player = PlayerCache(
        name="Pemain Parsial FC",
        club="Klub Lokal",
        position="Midfielder",
        nationality="Indonesia",
        market_value="-",
        stats_json={},
    )
    db_session.add(player)
    db_session.commit()
    db_session.refresh(player)

    res = client.get(f"/api/players/{player.id}", headers=player_user_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["transfermarkt_available"] is False
    assert data["market_value"] is None
    assert data["fbref_available"] is False
    assert data["season_stats"] == []


# ==============================================================================
# UC-011: MENAMBAHKAN DATA TAMBAHAN PEMAIN REAL (INLINE)
# ==============================================================================

def test_uc011_add_custom_stat_happy_ending_and_validations(client, db_session, player_user_headers):
    """UC-011: Simpan data tambahan valid & validasi Exc Flow 5.1a ('Nama metrik wajib diisi') & 5.1b ('Nilai harus berupa angka')."""
    player = PlayerCache(
        name="Jay Idzes",
        club="Venezia FC",
        position="Centre-Back",
        nationality="Indonesia",
        market_value="€3.00m",
        stats_json={},
    )
    db_session.add(player)
    db_session.commit()
    db_session.refresh(player)

    # Exc Flow 5.1a: Nama metrik kosong
    res_empty = client.post(
        f"/api/players/{player.id}/custom-stats",
        json={"metric_name": "   ", "metric_value": "10", "season": "2024/2025"},
        headers=player_user_headers,
    )
    assert res_empty.status_code == 400
    assert res_empty.json()["detail"] == "Nama metrik wajib diisi"

    # Exc Flow 5.1b: Nilai bukan angka
    res_nan = client.post(
        f"/api/players/{player.id}/custom-stats",
        json={"metric_name": "Tackles Won", "metric_value": "banyak", "season": "2024/2025"},
        headers=player_user_headers,
    )
    assert res_nan.status_code == 400
    assert res_nan.json()["detail"] == "Nilai harus berupa angka"

    # Happy Ending: Simpan data valid lalu verifikasi muncul di profil pemain
    res_ok = client.post(
        f"/api/players/{player.id}/custom-stats",
        json={"metric_name": "Interceptions", "metric_value": "42", "season": "2024/2025"},
        headers=player_user_headers,
    )
    assert res_ok.status_code == 201
    assert res_ok.json()["metric_name"] == "Interceptions"
    assert res_ok.json()["metric_value"] == 42.0

    profile_res = client.get(f"/api/players/{player.id}", headers=player_user_headers)
    assert profile_res.status_code == 200
    assert len(profile_res.json()["custom_stats"]) == 1
    assert profile_res.json()["custom_stats"][0]["metric_name"] == "Interceptions"


# ==============================================================================
# UC-012: GENERATE FOOTBALL DIARY PEMAIN
# ==============================================================================

def test_uc012_generate_football_diary_happy_ending_and_custom_stats(client, db_session, player_user_headers):
    """UC-012 [Happy Ending & Alt Flow 1.1a]: Generate Football Diary (English + Dramatis) menyertakan data tambahan UC-011."""
    player = PlayerCache(
        name="Lamine Yamal",
        club="FC Barcelona",
        position="Right Winger",
        nationality="Spain",
        age=18,
        market_value="€180.00m",
        stats_json={
            "seasons": [
                {"season": "2024/2025", "club": "FC Barcelona", "appearances": 46, "goals": 14, "assists": 21, "minutes": 3690, "xg": 11.8, "xa": 16.9, "rating": 8.18},
            ]
        },
    )
    db_session.add(player)
    db_session.commit()
    db_session.refresh(player)

    # Tambahkan data tambahan inline (UC-011 / FR-010)
    client.post(
        f"/api/players/{player.id}/custom-stats",
        json={"metric_name": "Euro Trophies", "metric_value": "1", "season": "2024/2025"},
        headers=player_user_headers,
    )

    res = client.post(
        "/api/stories/football-diary",
        json={
            "player_id": player.id,
            "season": "2024/2025",
            "narrative_style": "Dramatis",
            "language": "English",
        },
        headers=player_user_headers,
    )
    assert res.status_code == 201
    body = res.json()
    assert body["story_type"] == "Football Diary"
    assert body["language"] == "English"
    assert "Lamine Yamal" in body["title"]
    assert "Euro Trophies" in body["content"]


def test_uc012_generate_football_diary_llm_timeout(client, db_session, player_user_headers, monkeypatch):
    """UC-012 Exc Flow 4.1b: Jika LLM timeout, kembalikan 503 'Gagal generate story, coba lagi'."""
    player = PlayerCache(
        name="Erling Haaland",
        club="Manchester City",
        position="Centre-Forward",
        nationality="Norway",
        market_value="€200.00m",
        stats_json={},
    )
    db_session.add(player)
    db_session.commit()
    db_session.refresh(player)

    def mock_timeout(*args, **kwargs):
        raise RuntimeError("LLM Timeout")

    monkeypatch.setattr("app.routers.story_router.generate_football_diary_narrative", mock_timeout)
    res = client.post(
        "/api/stories/football-diary",
        json={"player_id": player.id, "narrative_style": "Formal", "language": "Indonesia"},
        headers=player_user_headers,
    )
    assert res.status_code == 503
    assert res.json()["detail"] == "Gagal generate story, coba lagi"