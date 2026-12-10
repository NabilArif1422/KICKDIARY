from datetime import datetime, timedelta
import pytest

from app.models import EmailVerificationToken, PlayerCache, ClubCache


def _register_and_login(client, email: str, password: str = "rahasia123", full_name: str = "Tester Edge"):
    client.post("/api/auth/register", json={
        "full_name": full_name,
        "email": email,
        "password": password,
    })
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, token


# ==============================================================================
# 1. EDGE CASES AUTENTIKASI, BOUNDARY VALUE ANALYSIS (BVA), & KEAMANAN (OWASP)
# ==============================================================================

def test_edge_password_boundary_7_vs_8_chars(client):
    """BVA Password: tepat 7 karakter ditolak (422), tepat 8 karakter diterima (201)."""
    res_7 = client.post("/api/auth/register", json={
        "full_name": "BVA User",
        "email": "bva7@kuliah.unmul.ac.id",
        "password": "1234567",
    })
    assert res_7.status_code == 422

    res_8 = client.post("/api/auth/register", json={
        "full_name": "BVA User",
        "email": "bva8@kuliah.unmul.ac.id",
        "password": "12345678",
    })
    assert res_8.status_code == 201


def test_edge_email_case_insensitivity_and_duplicate_block(client):
    """Email huruf besar/kecil berbeda tetap dianggap sama (anti-duplikat & login case-insensitive)."""
    r1 = client.post("/api/auth/register", json={
        "full_name": "Case User",
        "email": "NaBiL.Test@Kuliah.UNMUL.ac.id",
        "password": "password123",
    })
    assert r1.status_code == 201
    assert r1.json()["email"] == "nabil.test@kuliah.unmul.ac.id"

    r_dup = client.post("/api/auth/register", json={
        "full_name": "Case User 2",
        "email": "nabil.test@kuliah.unmul.ac.id",
        "password": "password123",
    })
    assert r_dup.status_code == 400

    r_login = client.post("/api/auth/login", json={
        "email": "NABIL.TEST@KULIAH.UNMUL.AC.ID",
        "password": "password123",
    })
    assert r_login.status_code == 200


def test_edge_login_bruteforce_lockout_3_attempts(client):
    """BVA Brute-force: salah ke-1 & ke-2 -> 401; salah ke-3 -> 429 (terkunci); ke-4 walau password benar tetap 429."""
    client.post("/api/auth/register", json={
        "full_name": "Lock User",
        "email": "lock@test.com",
        "password": "password123",
    })
    assert client.post("/api/auth/login", json={"email": "lock@test.com", "password": "salah1"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "lock@test.com", "password": "salah2"}).status_code == 401
    res_3 = client.post("/api/auth/login", json={"email": "lock@test.com", "password": "salah3"})
    assert res_3.status_code == 429

    # Percobaan ke-4 dengan password BENAR tetap ditolak selama masa kunci 5 menit
    res_4 = client.post("/api/auth/login", json={"email": "lock@test.com", "password": "password123"})
    assert res_4.status_code == 429


def test_edge_revoked_jwt_rejected_after_logout(client):
    """Keamanan Sesi: JWT yang sudah logout (revoked) tidak bisa dipakai lagi untuk akses profil (401)."""
    headers, _ = _register_and_login(client, "logout_edge@test.com")
    assert client.get("/api/auth/profile", headers=headers).status_code == 200
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/profile", headers=headers).status_code == 401


def test_edge_forgot_password_cooldown_60s(client):
    """Rate-limit OTP Reset Password: request ke-2 dalam <60 detik ditolak HTTP 429."""
    client.post("/api/auth/register", json={
        "full_name": "Reset Cooldown",
        "email": "resetcool@test.com",
        "password": "password123",
    })
    r1 = client.post("/api/auth/forgot-password", json={"email": "resetcool@test.com"})
    assert r1.status_code == 200
    r2 = client.post("/api/auth/forgot-password", json={"email": "resetcool@test.com"})
    assert r2.status_code == 429
    assert "detik" in r2.json()["detail"].lower()


def test_edge_verify_email_expired_otp_rejected(db_session, client, monkeypatch):
    """OTP verifikasi email yang sudah melewati 15 menit (expired) wajib ditolak HTTP 400."""
    monkeypatch.setenv("TEST_ENFORCE_EMAIL_VERIFICATION", "1")
    reg = client.post("/api/auth/register", json={
        "full_name": "Expired OTP",
        "email": "expired@kuliah.unmul.ac.id",
        "password": "password123",
    })
    assert reg.status_code == 201
    otp = reg.json()["dev_verification_token"]

    tok = db_session.query(EmailVerificationToken).order_by(EmailVerificationToken.id.desc()).first()
    tok.expires_at = datetime.utcnow() - timedelta(minutes=1)
    db_session.commit()

    verify = client.post("/api/auth/verify-email", json={
        "email": "expired@kuliah.unmul.ac.id",
        "otp": otp,
    })
    assert verify.status_code == 400


def test_edge_sql_injection_payload_safe(client):
    """Keamanan SQL Injection: payload SQLi pada login & pencarian pemain ditangani aman tanpa crash/kebocoran."""
    sqli_login = client.post("/api/auth/login", json={
        "email": "' OR '1'='1",
        "password": "' OR '1'='1",
    })
    assert sqli_login.status_code == 422

    headers, _ = _register_and_login(client, "sqli_tester@test.com")
    sqli_search = client.get("/api/players/search", params={"q": "' OR 1=1 --"}, headers=headers)
    assert sqli_search.status_code == 200
    assert sqli_search.json()["results"] == []


# ==============================================================================
# 2. EDGE CASES LOGIKA PERTANDINGAN SEPAKBOLA (BVA)
# ==============================================================================

def test_edge_match_goals_plus_assists_exceeds_score(client):
    """Aturan Sepakbola: goals + assists > score_home ditolak (400); tepat sama diterima (201)."""
    headers, _ = _register_and_login(client, "match_edge@test.com")
    base = {
        "match_date": "2026-12-01",
        "opponent": "Persija Amateur",
        "score_home": 2,
        "score_away": 1,
        "position": "ST - Striker",
        "minutes_played": 90,
    }
    bad = client.post("/api/matches", json={**base, "goals": 2, "assists": 1}, headers=headers)
    assert bad.status_code == 400

    ok = client.post("/api/matches", json={**base, "goals": 1, "assists": 1}, headers=headers)
    assert ok.status_code == 201


def test_edge_match_minutes_cards_and_negative_score_boundaries(client):
    """BVA Pertandingan: menit 0/121 ditolak, 1/120 diterima; kartu kuning 3 / merah 2 / skor -1 ditolak."""
    headers, _ = _register_and_login(client, "bva_match@test.com")
    base = {
        "match_date": "2026-12-02",
        "opponent": "Arema Amateur",
        "score_home": 1,
        "score_away": 0,
        "position": "CM - Central Midfielder",
        "goals": 0,
        "assists": 0,
    }
    assert client.post("/api/matches", json={**base, "minutes_played": 0}, headers=headers).status_code == 422
    assert client.post("/api/matches", json={**base, "minutes_played": 121}, headers=headers).status_code == 422
    assert client.post("/api/matches", json={**base, "minutes_played": 1}, headers=headers).status_code == 201
    assert client.post("/api/matches", json={**base, "minutes_played": 120}, headers=headers).status_code == 201
    assert client.post("/api/matches", json={**base, "minutes_played": 90, "yellow_cards": 3}, headers=headers).status_code == 422
    assert client.post("/api/matches", json={**base, "minutes_played": 90, "red_cards": 2}, headers=headers).status_code == 422
    assert client.post("/api/matches", json={**base, "minutes_played": 90, "score_home": -1}, headers=headers).status_code == 422


# ==============================================================================
# 3. EDGE CASES VALIDATOR ANTI-TYPO & AUTO-SATUAN STATISTIK SEPAKBOLA
# ==============================================================================

def test_edge_metric_typo_nonsense_and_auto_unit(client, db_session):
    """Typo ('key paases') & ngawur ('Makan Bakso') ditolak; istilah resmi otomatis mendapat satuan standar."""
    headers, _ = _register_and_login(client, "metric_edge@test.com")

    # Typo ditolak dengan saran
    r_typo = client.post("/api/metrics", json={"name": "key paases"}, headers=headers)
    assert r_typo.status_code == 400
    assert "key passes" in r_typo.json()["detail"].lower()

    # Ngawur ditolak
    r_bad = client.post("/api/metrics", json={"name": "Makan Bakso"}, headers=headers)
    assert r_bad.status_code == 400

    # Auto-satuan resmi
    r_acc = client.post("/api/metrics", json={"name": "Pass Accuracy"}, headers=headers)
    assert r_acc.status_code == 201
    assert r_acc.json()["unit"] == "%"

    r_dist = client.post("/api/metrics", json={"name": "Distance Covered"}, headers=headers)
    assert r_dist.status_code == 201
    assert r_dist.json()["unit"] == "km"

    # Pemain Pro UC-011: typo ditolak, nilai koma '12,5' diterima + satuan otomatis
    p = PlayerCache(name="Pedri", club="FC Barcelona", position="CM", stats_json={"seasons": []})
    db_session.add(p)
    db_session.commit()
    db_session.refresh(p)

    p_typo = client.post(
        f"/api/players/{p.id}/custom-stats",
        json={"metric_name": "key paases", "metric_value": "10", "season": "2025/2026"},
        headers=headers,
    )
    assert p_typo.status_code == 400

    p_non_num = client.post(
        f"/api/players/{p.id}/custom-stats",
        json={"metric_name": "Key Passes", "metric_value": "sepuluh", "season": "2025/2026"},
        headers=headers,
    )
    assert p_non_num.status_code == 400

    p_comma = client.post(
        f"/api/players/{p.id}/custom-stats",
        json={"metric_name": "Distance Covered", "metric_value": "12,5", "season": "2025/2026"},
        headers=headers,
    )
    assert p_comma.status_code == 201
    assert p_comma.json()["metric_value"] == 12.5
    assert p_comma.json()["unit"] == "km"


# ==============================================================================
# 4. EDGE CASES OTORISASI (IDOR, RBAC, & ISOLASI TIER)
# ==============================================================================

def test_edge_idor_cannot_edit_or_delete_other_users_match(client):
    """Keamanan IDOR: User B tidak boleh mengedit atau menghapus pertandingan milik User A."""
    headers_a, _ = _register_and_login(client, "user_a_idor@test.com")
    headers_b, _ = _register_and_login(client, "user_b_idor@test.com")

    m = client.post("/api/matches", json={
        "match_date": "2026-12-03",
        "opponent": "Tim Lawan",
        "score_home": 3,
        "score_away": 1,
        "position": "LW - Left Winger",
        "minutes_played": 90,
        "goals": 1,
        "assists": 1,
    }, headers=headers_a)
    assert m.status_code == 201
    match_id = m.json()["id"]

    assert client.put(f"/api/matches/{match_id}", json={"opponent": "Diubah Hacker"}, headers=headers_b).status_code == 404
    assert client.delete(f"/api/matches/{match_id}", headers=headers_b).status_code == 404


def test_edge_rbac_free_user_blocked_from_admin_and_club_tier(client, db_session):
    """RBAC & Tier Gate: User Free ditolak mengakses endpoint Admin (403) dan Studio Klub Paket Tim (403)."""
    headers, _ = _register_and_login(client, "free_rbac@test.com")

    assert client.get("/api/admin/users", headers=headers).status_code == 403
    assert client.get("/api/admin/logs", headers=headers).status_code == 403

    assert client.post("/api/clubs", json={"name": "Klub Tes"}, headers=headers).status_code == 403

    club = ClubCache(name="Arsenal FC", league="Premier League", country="England")
    db_session.add(club)
    db_session.commit()
    db_session.refresh(club)

    assert client.post(
        f"/api/clubs/{club.id}/matches",
        json={"match_date": "2026-12-05", "opponent": "Chelsea", "score_home": 2, "score_away": 0},
        headers=headers,
    ).status_code == 403
