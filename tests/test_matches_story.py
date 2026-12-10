import pytest
from app.models import Story, ActivityLog


@pytest.fixture
def auth_header(client):
    """Fixture User A (Utama) untuk pengujian fitur."""
    client.post("/api/auth/register", json={
        "full_name": "Dimas Raharjo",
        "email": "dimas@test.com",
        "password": "password123",
        "position": "Striker"
    })
    login_res = client.post("/api/auth/login", json={
        "email": "dimas@test.com",
        "password": "password123"
    })
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def other_auth_header(client):
    """Fixture User B untuk menguji skenario Blocker (isolasi hak akses antar pengguna)."""
    client.post("/api/auth/register", json={
        "full_name": "Budi Santoso",
        "email": "budi@test.com",
        "password": "password123",
        "position": "Defender"
    })
    login_res = client.post("/api/auth/login", json={
        "email": "budi@test.com",
        "password": "password123"
    })
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ==============================================================================
# 6. UC-014: MENAMBAHKAN DATA PERTANDINGAN (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc014_case1_add_match_happy_ending(client, auth_header):
    """UC-014 [Happy Ending]: Mencatat data pertandingan lengkap beserta metrik kustom."""
    metric_res = client.post("/api/metrics", json={"name": "Akurasi Passing", "unit": "%"}, headers=auth_header)
    metric_id = metric_res.json()["id"]

    match_payload = {
        "match_date": "2026-10-20",
        "team_name": "Garuda FC",
        "opponent": "Tim Karet FC",
        "score_home": 3,
        "score_away": 2,
        "position": "Gelandang",
        "minutes_played": 90,
        "goals": 1,
        "assists": 2,
        "yellow_cards": 1,
        "red_cards": 0,
        "memorable_moment": "Gol salto menit ke-88 membalikkan kedudukan.",
        "custom_metrics": [{"metric_id": metric_id, "value": 87.5}]
    }
    response = client.post("/api/matches", json=match_payload, headers=auth_header)
    assert response.status_code == 201
    data = response.json()
    assert data["opponent"] == "Tim Karet FC"
    assert data["team_name"] == "Garuda FC"
    assert len(data["custom_metrics"]) == 1
    assert data["custom_metrics"][0]["value"] == 87.5


def test_uc014_case2_add_match_bad_ending_invalid_stats(client, auth_header):
    """UC-014 [Bad Ending]: Menolak input menit bermain > 120, kartu merah > 1 (422), atau gol pribadi > skor tim (400)."""
    response = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Lawan FC",
        "position": "Striker",
        "minutes_played": 180,
        "red_cards": 3
    }, headers=auth_header)
    assert response.status_code == 422

    res_goals = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Lawan FC",
        "position": "ST - Striker",
        "score_home": 2,
        "score_away": 1,
        "goals": 4
    }, headers=auth_header)
    assert res_goals.status_code == 400
    assert "tidak boleh melebihi skor tim" in res_goals.json()["detail"]

    res_ga = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Lawan FC",
        "position": "ST - Striker",
        "score_home": 4,
        "score_away": 1,
        "goals": 4,
        "assists": 1
    }, headers=auth_header)
    assert res_ga.status_code == 400
    assert "melebihi skor tim" in res_ga.json()["detail"]


def test_uc014_case3_add_match_blocker_unauthenticated(client):
    """UC-014 [Blocker]: Menambahkan pertandingan tanpa login diblokir (401)."""
    response = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Lawan FC",
        "position": "Striker"
    })
    assert response.status_code == 401


# ==============================================================================
# 7. UC-015: MELIHAT DAFTAR DATA PERTANDINGAN (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc015_case1_get_matches_and_filters_happy_ending(client, auth_header):
    """UC-015 [Happy Ending]: Melihat daftar pertandingan & filter lawan/periode bulan."""
    client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Elang FC",
        "score_home": 2,
        "score_away": 1,
        "position": "Striker"
    }, headers=auth_header)
    client.post("/api/matches", json={
        "match_date": "2026-09-12",
        "opponent": "Badak FC",
        "score_home": 1,
        "score_away": 0,
        "position": "Striker"
    }, headers=auth_header)

    res_all = client.get("/api/matches", headers=auth_header)
    assert res_all.status_code == 200
    assert len(res_all.json()) == 2

    res_opp = client.get("/api/matches?opponent=Elang", headers=auth_header)
    assert len(res_opp.json()) == 1
    assert res_opp.json()[0]["opponent"] == "Elang FC"

    res_period = client.get("/api/matches?period=2026-09", headers=auth_header)
    assert len(res_period.json()) == 1
    assert res_period.json()[0]["opponent"] == "Badak FC"


def test_uc015_case2_get_matches_bad_ending_no_matching_filter(client, auth_header):
    """UC-015 [Bad Ending]: Filter nama lawan yang tidak pernah dihadapi mengembalikan list kosong []."""
    client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Elang FC",
        "position": "Striker"
    }, headers=auth_header)
    res = client.get("/api/matches?opponent=KlubTidakAda", headers=auth_header)
    assert res.status_code == 200
    assert res.json() == []


def test_uc015_case3_get_matches_blocker_user_isolation(client, auth_header, other_auth_header):
    """UC-015 [Blocker]: User B tidak dapat melihat data pertandingan pribadi milik User A."""
    client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Rahasia FC",
        "position": "Striker"
    }, headers=auth_header)

    res_other = client.get("/api/matches", headers=other_auth_header)
    assert res_other.status_code == 200
    assert res_other.json() == []


# ==============================================================================
# 8. UC-016: MENGUBAH DATA PERTANDINGAN (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc016_case1_update_match_happy_ending(client, auth_header):
    """UC-016 [Happy Ending]: Mengubah skor, gol, dan momen pertandingan."""
    create_res = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Elang FC",
        "score_home": 1,
        "score_away": 1,
        "position": "Striker",
        "goals": 1
    }, headers=auth_header)
    match_id = create_res.json()["id"]

    update_res = client.put(f"/api/matches/{match_id}", json={
        "opponent": "Elang United FC",
        "score_home": 3,
        "score_away": 1,
        "goals": 2,
        "assists": 1
    }, headers=auth_header)
    assert update_res.status_code == 200
    assert update_res.json()["opponent"] == "Elang United FC"
    assert update_res.json()["score_home"] == 3


def test_uc016_case2_update_match_bad_ending_not_found(client, auth_header):
    """UC-016 [Bad Ending]: Mengubah pertandingan dengan ID yang tidak ada ditolak (404)."""
    res = client.put("/api/matches/99999", json={"opponent": "Klub Baru"}, headers=auth_header)
    assert res.status_code == 404


def test_uc016_case3_update_match_blocker_other_user_match(client, auth_header, other_auth_header):
    """UC-016 [Blocker]: User B mencoba mengubah pertandingan milik User A diblokir (404)."""
    create_res = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Elang FC",
        "position": "Striker"
    }, headers=auth_header)
    match_id = create_res.json()["id"]

    res_hack = client.put(f"/api/matches/{match_id}", json={"opponent": "Diubah Hacker"}, headers=other_auth_header)
    assert res_hack.status_code == 404


# ==============================================================================
# 9. UC-017: MENGHAPUS DATA PERTANDINGAN (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc017_case1_delete_match_and_related_story_happy_ending(client, auth_header):
    """UC-017 [Happy Ending]: Menghapus pertandingan sekaligus menghapus Match Story terkait (SRS Langkah 7)."""
    create_res = client.post("/api/matches", json={
        "match_date": "2026-10-21",
        "opponent": "Rajawali FC",
        "position": "Winger"
    }, headers=auth_header)
    match_id = create_res.json()["id"]

    story_res = client.post("/api/stories/generate", json={"match_id": match_id}, headers=auth_header)
    story_id = story_res.json()["id"]

    del_res = client.delete(f"/api/matches/{match_id}", headers=auth_header)
    assert del_res.status_code == 200

    stories_after = client.get("/api/stories", headers=auth_header).json()
    assert all(s["id"] != story_id for s in stories_after)


def test_uc017_case2_delete_match_bad_ending_not_found(client, auth_header):
    """UC-017 [Bad Ending]: Menghapus ID pertandingan yang tidak ditemukan ditolak (404)."""
    res = client.delete("/api/matches/99999", headers=auth_header)
    assert res.status_code == 404


def test_uc017_case3_delete_match_blocker_other_user_match(client, auth_header, other_auth_header):
    """UC-017 [Blocker]: User B mencoba menghapus pertandingan milik User A diblokir (404)."""
    create_res = client.post("/api/matches", json={
        "match_date": "2026-10-21",
        "opponent": "Rajawali FC",
        "position": "Winger"
    }, headers=auth_header)
    match_id = create_res.json()["id"]

    res = client.delete(f"/api/matches/{match_id}", headers=other_auth_header)
    assert res.status_code == 404


# ==============================================================================
# 10. UC-018: MENAMBAHKAN METRIK KUSTOM (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc018_case1_add_custom_metric_happy_ending(client, auth_header):
    """UC-018 [Happy Ending]: Menambahkan metrik kustom baru berhasil (201)."""
    response = client.post("/api/metrics", json={"name": "Duel Udara Menang", "unit": "kali"}, headers=auth_header)
    assert response.status_code == 201
    assert response.json()["name"] == "Duel Udara Menang"


def test_uc018_case2_add_custom_metric_bad_ending_duplicate(client, auth_header):
    """UC-018 [Bad Ending]: Menambahkan metrik kustom dengan nama duplikat ditolak (400)."""
    client.post("/api/metrics", json={"name": "Intersep", "unit": "kali"}, headers=auth_header)
    dup_res = client.post("/api/metrics", json={"name": "Intersep", "unit": "kali"}, headers=auth_header)
    assert dup_res.status_code == 400
    assert "Nama metrik sudah digunakan" in dup_res.json()["detail"]


def test_uc018_case3_add_custom_metric_blocker_short_name_or_no_auth(client, auth_header):
    """UC-018 [Blocker]: Nama metrik < 2 karakter (422), bukan istilah sepakbola (400), atau tanpa login (401) diblokir."""
    res_short = client.post("/api/metrics", json={"name": "A", "unit": "x"}, headers=auth_header)
    assert res_short.status_code == 422

    res_nonsense = client.post("/api/metrics", json={"name": "Makan Bakso", "unit": "porsi"}, headers=auth_header)
    assert res_nonsense.status_code == 400

    res_no_auth = client.post("/api/metrics", json={"name": "Tackling", "unit": "kali"})
    assert res_no_auth.status_code == 401


# ==============================================================================
# 11. UC-019: MENGHAPUS METRIK KUSTOM (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc019_case1_delete_custom_metric_happy_ending_preserves_history(client, auth_header):
    """UC-019 [Happy Ending]: Menghapus metrik menyembunyikannya dari form baru tanpa menghapus histori laga lama (FR-021)."""
    create_res = client.post("/api/metrics", json={"name": "Sprint", "unit": "km/h"}, headers=auth_header)
    metric_id = create_res.json()["id"]

    client.post("/api/matches", json={
        "match_date": "2026-10-15",
        "opponent": "Kilat FC",
        "position": "Winger",
        "custom_metrics": [{"metric_id": metric_id, "value": 32.4}]
    }, headers=auth_header)

    del_res = client.delete(f"/api/metrics/{metric_id}", headers=auth_header)
    assert del_res.status_code == 200

    active_metrics = client.get("/api/metrics", headers=auth_header).json()
    assert all(m["id"] != metric_id for m in active_metrics)

    old_matches = client.get("/api/matches?opponent=Kilat", headers=auth_header).json()
    assert len(old_matches[0]["custom_metrics"]) == 1
    assert old_matches[0]["custom_metrics"][0]["value"] == 32.4


def test_uc019_case2_delete_custom_metric_bad_ending_not_found(client, auth_header):
    """UC-019 [Bad Ending]: Menghapus ID metrik kustom yang tidak ada ditolak (404)."""
    res = client.delete("/api/metrics/99999", headers=auth_header)
    assert res.status_code == 404


def test_uc019_case3_delete_custom_metric_blocker_other_user(client, auth_header, other_auth_header):
    """UC-019 [Blocker]: User B mencoba menghapus metrik kustom milik User A diblokir (404)."""
    create_res = client.post("/api/metrics", json={"name": "Dribel Sukses", "unit": "kali"}, headers=auth_header)
    metric_id = create_res.json()["id"]

    res = client.delete(f"/api/metrics/{metric_id}", headers=other_auth_header)
    assert res.status_code == 404


# ==============================================================================
# 12. UC-020: GENERATE MATCH STORY (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc020_case1_generate_match_story_happy_ending(db_session, client, auth_header):
    """UC-020 [Happy Ending]: Generate Match Story berhasil & langsung tersimpan di DB sebelum ditampilkan (NFR-007)."""
    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "team_name": "Garuda Muda",
        "opponent": "Singa FC",
        "score_home": 4,
        "score_away": 2,
        "position": "Striker",
        "goals": 2,
        "assists": 1,
        "memorable_moment": "Tendangan bebas melengkung ke pojok gawang."
    }, headers=auth_header)
    match_id = match_res.json()["id"]

    response = client.post("/api/stories/generate", json={
        "match_id": match_id,
        "narrative_style": "Dramatis",
        "language": "Indonesia"
    }, headers=auth_header)
    assert response.status_code == 201
    data = response.json()
    assert data["story_type"] == "Match Story"
    assert len(data["content"]) > 100
    assert db_session.query(Story).filter(Story.id == data["id"]).first() is not None


def test_uc020_case2_generate_match_story_bad_ending_match_not_found(client, auth_header):
    """UC-020 [Bad Ending]: Generate Match Story untuk match_id yang tidak ada ditolak (404)."""
    res = client.post("/api/stories/generate", json={"match_id": 99999}, headers=auth_header)
    assert res.status_code == 404
    assert "Data pertandingan tidak ditemukan" in res.json()["detail"]


def test_uc020_case3_generate_match_story_blocker_llm_timeout(client, auth_header, monkeypatch):
    """UC-020 [Blocker]: Jika LLM API timeout/error, blokir penyimpanan & tampilkan 'Gagal generate story, silakan coba lagi' (503)."""
    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Singa FC",
        "position": "Striker"
    }, headers=auth_header)
    match_id = match_res.json()["id"]

    def mock_timeout(*args, **kwargs):
        raise RuntimeError("LLM API Timeout")

    monkeypatch.setattr("app.routers.story_router.generate_match_story_narrative", mock_timeout)
    res = client.post("/api/stories/generate", json={"match_id": match_id}, headers=auth_header)
    assert res.status_code == 503
    assert res.json()["detail"] == "Gagal generate story, silakan coba lagi"


# ==============================================================================
# 13. UC-021: GENERATE SEASON REVIEW (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc021_case1_generate_season_review_happy_ending(client, auth_header, db_session):
    """UC-021 [Happy Ending]: Pengguna Premium/Tim generate Season Review pada rentang tanggal yang memiliki data pertandingan."""
    from app.models import User
    user = db_session.query(User).filter(User.email == "dimas@test.com").first()
    user.tier = "Premium"
    db_session.commit()

    client.post("/api/matches", json={
        "match_date": "2026-10-10",
        "opponent": "Macan FC",
        "score_home": 3,
        "score_away": 1,
        "position": "Striker",
        "goals": 2
    }, headers=auth_header)
    client.post("/api/matches", json={
        "match_date": "2026-10-17",
        "opponent": "Naga FC",
        "score_home": 2,
        "score_away": 2,
        "position": "Striker",
        "goals": 1
    }, headers=auth_header)

    res = client.post("/api/stories/season-review", json={
        "season_name": "Musim 2026",
        "start_date": "2026-10-01",
        "end_date": "2026-10-31",
        "narrative_style": "Dramatis",
        "language": "Indonesia"
    }, headers=auth_header)
    assert res.status_code == 201
    assert res.json()["story_type"] == "Season Review"


def test_uc021_case2_generate_season_review_bad_ending_empty_period(client, auth_header, db_session):
    """UC-021 [Bad Ending]: Rentang tanggal tanpa pertandingan ditolak (400) 'Tidak ada data pertandingan di periode yang dipilih'."""
    from app.models import User
    user = db_session.query(User).filter(User.email == "dimas@test.com").first()
    user.tier = "Premium"
    db_session.commit()

    res = client.post("/api/stories/season-review", json={
        "season_name": "Musim Kosong",
        "start_date": "2020-01-01",
        "end_date": "2020-01-31"
    }, headers=auth_header)
    assert res.status_code == 400
    assert res.json()["detail"] == "Tidak ada data pertandingan di periode yang dipilih"


def test_uc021_case3_generate_season_review_blocker_llm_timeout(client, auth_header, db_session, monkeypatch):
    """UC-021 [Blocker]: Jika LLM API timeout saat Season Review, kembalikan 503 'Gagal generate review'."""
    from app.models import User
    user = db_session.query(User).filter(User.email == "dimas@test.com").first()
    user.tier = "Premium"
    db_session.commit()

    client.post("/api/matches", json={
        "match_date": "2026-10-10",
        "opponent": "Macan FC",
        "position": "Striker"
    }, headers=auth_header)

    def mock_timeout(*args, **kwargs):
        raise RuntimeError("LLM Timeout")

    monkeypatch.setattr("app.routers.story_router.generate_season_review_narrative", mock_timeout)
    res = client.post("/api/stories/season-review", json={
        "season_name": "Musim 2026",
        "start_date": "2026-10-01",
        "end_date": "2026-10-31"
    }, headers=auth_header)
    assert res.status_code == 503
    assert res.json()["detail"] == "Gagal generate review"


def test_uc021_case4_generate_season_review_free_tier_forbidden(client, auth_header):
    """UC-021 & FR-023 [Bad Ending]: Pengguna tier Free ditolak (403) ketika mencoba Generate Season Review."""
    res = client.post("/api/stories/season-review", json={
        "season_name": "Musim 2026",
        "start_date": "2026-10-01",
        "end_date": "2026-10-31"
    }, headers=auth_header)
    assert res.status_code == 403
    assert "Premium/Tim" in res.json()["detail"]


# ==============================================================================
# 14. UC-022: MELIHAT HISTORI STORY (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc022_case1_view_and_filter_stories_happy_ending(client, auth_header):
    """UC-022 [Happy Ending]: Melihat daftar histori story dan memfilter berdasarkan jenis story."""
    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Harimau FC",
        "position": "Striker"
    }, headers=auth_header)
    client.post("/api/stories/generate", json={"match_id": match_res.json()["id"], "narrative_style": "Santai"}, headers=auth_header)

    res = client.get("/api/stories?story_type=Match%20Story", headers=auth_header)
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["story_type"] == "Match Story"


def test_uc022_case2_view_single_story_bad_ending_not_found(client, auth_header):
    """UC-022 [Bad Ending]: Membuka detail story dengan ID yang tidak ada ditolak (404)."""
    res = client.get("/api/stories/99999", headers=auth_header)
    assert res.status_code == 404


def test_uc022_case3_view_stories_blocker_user_isolation(client, auth_header, other_auth_header):
    """UC-022 [Blocker]: User B tidak dapat mengakses daftar atau detail story pribadi milik User A."""
    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Harimau FC",
        "position": "Striker"
    }, headers=auth_header)
    story_res = client.post("/api/stories/generate", json={"match_id": match_res.json()["id"]}, headers=auth_header)
    story_id = story_res.json()["id"]

    res_detail = client.get(f"/api/stories/{story_id}", headers=other_auth_header)
    assert res_detail.status_code == 404


# ==============================================================================
# 15. UC-023: MENGHAPUS STORY (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc023_case1_delete_story_happy_ending(client, auth_header):
    """UC-023 [Happy Ending]: Menghapus story milik sendiri dari histori Story Vault."""
    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Banteng FC",
        "position": "Striker"
    }, headers=auth_header)
    story_res = client.post("/api/stories/generate", json={"match_id": match_res.json()["id"]}, headers=auth_header)
    story_id = story_res.json()["id"]

    response = client.delete(f"/api/stories/{story_id}", headers=auth_header)
    assert response.status_code == 200
    assert "berhasil dihapus" in response.json()["message"]


def test_uc023_case2_delete_story_bad_ending_not_found(client, auth_header):
    """UC-023 [Bad Ending]: Menghapus ID story yang tidak ditemukan ditolak (404)."""
    res = client.delete("/api/stories/99999", headers=auth_header)
    assert res.status_code == 404


def test_uc023_case3_delete_story_blocker_other_user(client, auth_header, other_auth_header):
    """UC-023 [Blocker]: User B mencoba menghapus story milik User A diblokir (404)."""
    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-20",
        "opponent": "Banteng FC",
        "position": "Striker"
    }, headers=auth_header)
    story_res = client.post("/api/stories/generate", json={"match_id": match_res.json()["id"]}, headers=auth_header)
    story_id = story_res.json()["id"]

    res = client.delete(f"/api/stories/{story_id}", headers=other_auth_header)
    assert res.status_code == 404


# ==============================================================================
# 16. UC-024: MENGEKSPOR DIARY KE PDF (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc024_case1_export_pdf_happy_ending_both_layouts(client, auth_header, db_session):
    """UC-024 [Happy Ending]: Pengguna Premium/Tim mengekspor PDF Match Story & Season Review dengan layout khusus masing-masing."""
    from app.models import User
    user = db_session.query(User).filter(User.email == "dimas@test.com").first()
    user.tier = "Premium"
    db_session.commit()

    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-28",
        "opponent": "Sriwijaya FC",
        "score_home": 3,
        "score_away": 0,
        "position": "Striker",
        "goals": 2
    }, headers=auth_header)
    ms_res = client.post("/api/stories/generate", json={"match_id": match_res.json()["id"]}, headers=auth_header)
    sr_res = client.post("/api/stories/season-review", json={
        "season_name": "Musim 2026",
        "start_date": "2026-10-01",
        "end_date": "2026-10-31"
    }, headers=auth_header)

    pdf_ms = client.get(f"/api/stories/{ms_res.json()['id']}/export-pdf", headers=auth_header)
    assert pdf_ms.status_code == 200
    assert pdf_ms.headers["content-type"] == "application/pdf"
    assert pdf_ms.content.startswith(b"%PDF-1.4")
    assert "MATCH STORY OFFICIAL REPORT" in pdf_ms.text

    pdf_sr = client.get(f"/api/stories/{sr_res.json()['id']}/export-pdf", headers=auth_header)
    assert pdf_sr.status_code == 200
    assert pdf_sr.headers["content-type"] == "application/pdf"
    assert pdf_sr.content.startswith(b"%PDF-1.4")
    assert "SEASON REVIEW OFFICIAL REPORT" in pdf_sr.text


def test_uc024_case2_export_pdf_bad_ending_not_found(client, auth_header, db_session):
    """UC-024 [Bad Ending]: Mengekspor PDF untuk story_id yang tidak ada ditolak (404)."""
    from app.models import User
    user = db_session.query(User).filter(User.email == "dimas@test.com").first()
    user.tier = "Premium"
    db_session.commit()

    res = client.get("/api/stories/99999/export-pdf", headers=auth_header)
    assert res.status_code == 404


def test_uc024_case3_export_pdf_blocker_other_user(client, auth_header, other_auth_header, db_session):
    """UC-024 [Blocker]: User B mencoba mengekspor PDF dari story pribadi milik User A diblokir (404)."""
    from app.models import User
    for u in db_session.query(User).all():
        u.tier = "Premium"
    db_session.commit()

    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-28",
        "opponent": "Sriwijaya FC",
        "position": "Striker"
    }, headers=auth_header)
    ms_res = client.post("/api/stories/generate", json={"match_id": match_res.json()["id"]}, headers=auth_header)

    res = client.get(f"/api/stories/{ms_res.json()['id']}/export-pdf", headers=other_auth_header)
    assert res.status_code == 404


def test_uc024_case4_export_pdf_free_tier_forbidden(client, auth_header):
    """UC-024 Exc Flow 3.1a: Pengguna tier Free ditolak (403) dengan pesan 'Fitur ekspor PDF khusus pengguna Premium/Tim'."""
    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-28",
        "opponent": "Sriwijaya FC",
        "position": "Striker"
    }, headers=auth_header)
    ms_res = client.post("/api/stories/generate", json={"match_id": match_res.json()["id"]}, headers=auth_header)

    res = client.get(f"/api/stories/{ms_res.json()['id']}/export-pdf", headers=auth_header)
    assert res.status_code == 403
    assert res.json()["detail"] == "Fitur ekspor PDF khusus pengguna Premium/Tim"


def test_uc024_case5_export_pdf_generator_error(client, auth_header, db_session, monkeypatch):
    """UC-024 Exc Flow 5.1b: Generator PDF error mengembalikan 500 'Gagal membuat PDF, coba lagi'."""
    from app.models import User
    user = db_session.query(User).filter(User.email == "dimas@test.com").first()
    user.tier = "Premium"
    db_session.commit()

    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-28",
        "opponent": "Sriwijaya FC",
        "position": "Striker"
    }, headers=auth_header)
    ms_res = client.post("/api/stories/generate", json={"match_id": match_res.json()["id"]}, headers=auth_header)

    def mock_pdf_error(*args, **kwargs):
        raise RuntimeError("PDF Engine Error")

    monkeypatch.setattr("app.routers.story_router._generate_story_pdf_bytes", mock_pdf_error)
    res = client.get(f"/api/stories/{ms_res.json()['id']}/export-pdf", headers=auth_header)
    assert res.status_code == 500
    assert res.json()["detail"] == "Gagal membuat PDF, coba lagi"


# ==============================================================================
# 17. UC-025: MEMBAGIKAN STORY (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc025_case1_share_story_happy_ending_and_access_log(db_session, client, auth_header):
    """UC-025 [Happy Ending]: Membuat tautan unik share story & mencatat akses penerima di ActivityLog (NFR-015)."""
    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-25",
        "opponent": "Bintang Timur FC",
        "score_home": 2,
        "score_away": 1,
        "position": "Striker",
        "goals": 1
    }, headers=auth_header)
    story_res = client.post("/api/stories/generate", json={"match_id": match_res.json()["id"]}, headers=auth_header)
    story_id = story_res.json()["id"]

    share_res = client.post(f"/api/stories/{story_id}/share", headers=auth_header)
    assert share_res.status_code == 200
    assert f"/api/stories/public/{story_id}" in share_res.json()["share_url"]

    public_res = client.get(f"/api/stories/public/{story_id}")
    assert public_res.status_code == 200
    assert public_res.json()["id"] == story_id

    log_entry = db_session.query(ActivityLog).filter(ActivityLog.activity_type == "VIEW_SHARED_STORY").first()
    assert log_entry is not None


def test_uc025_case2_share_story_bad_ending_not_found(client, auth_header):
    """UC-025 [Bad Ending]: Membagikan atau membuka story_id yang tidak ada ditolak (404)."""
    res_share = client.post("/api/stories/99999/share", headers=auth_header)
    assert res_share.status_code == 404

    res_pub = client.get("/api/stories/public/99999")
    assert res_pub.status_code == 404


def test_uc025_case3_share_story_blocker_other_user(client, auth_header, other_auth_header):
    """UC-025 [Blocker]: User B mencoba men-generate link share untuk story pribadi milik User A diblokir (404)."""
    match_res = client.post("/api/matches", json={
        "match_date": "2026-10-25",
        "opponent": "Bintang Timur FC",
        "position": "Striker"
    }, headers=auth_header)
    story_res = client.post("/api/stories/generate", json={"match_id": match_res.json()["id"]}, headers=auth_header)
    story_id = story_res.json()["id"]

    res = client.post(f"/api/stories/{story_id}/share", headers=other_auth_header)
    assert res.status_code == 404
