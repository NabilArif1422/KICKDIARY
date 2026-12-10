import pytest
from app.models import User, ActivityLog
from app.security import hash_password, create_access_token
from datetime import datetime, date


# ==============================================================================
# FIXTURE HELPER KHUSUS PENGUJIAN ADMIN
# ==============================================================================

@pytest.fixture
def admin_headers(db_session):
    """Menyediakan header otentikasi JWT untuk akun ber-role Admin."""
    admin_user = User(
        email="admin_test@kickdiary.com",
        password_hash=hash_password("admin123"),
        full_name="Admin QA System",
        role="Admin",
        tier="Premium",
        status="Active"
    )
    db_session.add(admin_user)
    db_session.commit()
    db_session.refresh(admin_user)

    token = create_access_token(data={"sub": str(admin_user.id), "role": "Admin"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def regular_user_headers(db_session):
    """Menyediakan header otentikasi JWT untuk pengguna biasa (role User)."""
    user = User(
        email="user_regular@kickdiary.com",
        password_hash=hash_password("password123"),
        full_name="Pemain Biasa",
        role="User",
        tier="Free",
        status="Active"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    token = create_access_token(data={"sub": str(user.id), "role": "User"})
    return {"Authorization": f"Bearer {token}"}


# ==============================================================================
# UC-026: MELIHAT DAFTAR USER (SRS Hal. 45, FR-022, NFR-004)
# ==============================================================================

def test_uc026_case1_get_users_happy_ending_and_filter(client, admin_headers, db_session):
    """
    UC-026 [Happy Ending]:
    Admin dapat melihat seluruh daftar user terdaftar serta memfilter berdasarkan tier dan pencarian nama.
    """
    # Siapkan beberapa user dengan tier dan nama berbeda
    u1 = User(email="player1@test.com", password_hash="hash", full_name="Bambang Pamungkas", role="User", tier="Free")
    u2 = User(email="player2@test.com", password_hash="hash", full_name="Boaz Solossa", role="User", tier="Premium")
    u3 = User(email="player3@test.com", password_hash="hash", full_name="Evan Dimas", role="User", tier="Tim")
    db_session.add_all([u1, u2, u3])
    db_session.commit()

    # 1. Alur Normal: Ambil seluruh user
    res = client.get("/api/admin/users", headers=admin_headers)
    assert res.status_code == 200
    users = res.json()
    assert len(users) >= 4  # Termasuk admin fixture
    emails = [u["email"] for u in users]
    assert "player1@test.com" in emails
    assert "player2@test.com" in emails

    # 2. Alur Alternatif 4.1a: Filter berdasarkan Tier = Premium
    res_prem = client.get("/api/admin/users?tier=Premium", headers=admin_headers)
    assert res_prem.status_code == 200
    prem_users = res_prem.json()
    for u in prem_users:
        assert u["tier"] == "Premium"

    # 3. Alur Alternatif 4.1a: Cari nama spesifik "Bambang"
    res_search = client.get("/api/admin/users?search=Bambang", headers=admin_headers)
    assert res_search.status_code == 200
    search_users = res_search.json()
    assert len(search_users) == 1
    assert search_users[0]["full_name"] == "Bambang Pamungkas"


def test_uc026_case2_get_users_bad_ending_no_match(client, admin_headers):
    """
    UC-026 [Bad Ending]:
    Pencarian user dengan kata kunci yang tidak ada di sistem mengembalikan list kosong [] tanpa crash.
    """
    res = client.get("/api/admin/users?search=UserYangTidakPernahAda12345", headers=admin_headers)
    assert res.status_code == 200
    assert res.json() == []


def test_uc026_case3_get_users_blocker_non_admin_and_unauth(client, regular_user_headers):
    """
    UC-026 [Blocker]:
    Akses ke daftar user oleh non-admin ditolak (403 Forbidden) dan tanpa token ditolak (401 Unauthorized).
    """
    # Role User biasa mengakses -> ditolak 403 Forbidden (NFR-004 RBAC)
    res_forbidden = client.get("/api/admin/users", headers=regular_user_headers)
    assert res_forbidden.status_code == 403
    assert "khusus untuk Administrator" in res_forbidden.json()["detail"]

    # Tanpa header otentikasi -> ditolak 401 Unauthorized
    res_unauth = client.get("/api/admin/users")
    assert res_unauth.status_code == 401


# ==============================================================================
# UC-027: MELIHAT LOG AKTIVITAS SISTEM (SRS Hal. 46, FR-022, NFR-004, NFR-013, NFR-015)
# ==============================================================================

def test_uc027_case1_get_logs_happy_ending_and_filter(client, admin_headers, db_session):
    """
    UC-027 [Happy Ending]:
    Admin dapat melihat riwayat log aktivitas secara kronologis dan memfilter berdasarkan tipe aktivitas serta tanggal.
    """
    # Siapkan log aktivitas beragam
    log1 = ActivityLog(activity_type="REGISTER", description="Registrasi akun baru user_a@test.com", timestamp=datetime(2026, 11, 15, 10, 0))
    log2 = ActivityLog(activity_type="LOGIN", description="User login sukses user_a@test.com", timestamp=datetime(2026, 11, 15, 10, 5))
    log3 = ActivityLog(activity_type="GENERATE_STORY", description="Generate cerita pertandingan dramatis", timestamp=datetime(2026, 11, 15, 11, 0))
    log4 = ActivityLog(activity_type="SHARE_STORY", description="Bagikan cerita ID 5 ke publik", timestamp=datetime(2026, 10, 1, 9, 0))
    db_session.add_all([log1, log2, log3, log4])
    db_session.commit()

    # 1. Alur Normal: Ambil seluruh log
    res = client.get("/api/admin/logs", headers=admin_headers)
    assert res.status_code == 200
    logs = res.json()
    assert len(logs) >= 4
    # Memastikan urutan kronologis terbalik (paling baru terlebih dahulu)
    timestamps = [l["timestamp"] for l in logs]
    assert timestamps == sorted(timestamps, reverse=True)

    # 2. Alur Alternatif 4.1a: Filter tipe aktivitas = GENERATE_STORY
    res_type = client.get("/api/admin/logs?activity_type=GENERATE_STORY", headers=admin_headers)
    assert res_type.status_code == 200
    story_logs = res_type.json()
    assert len(story_logs) >= 1
    for item in story_logs:
        assert item["activity_type"] == "GENERATE_STORY"

    # 3. Alur Alternatif 4.1a: Filter tanggal aktivitas = 2026-11-15
    res_date = client.get("/api/admin/logs?date=2026-11-15", headers=admin_headers)
    assert res_date.status_code == 200
    date_logs = res_date.json()
    for item in date_logs:
        assert item["timestamp"].startswith("2026-11-15")


def test_uc027_case2_get_logs_bad_ending_invalid_date_or_empty(client, admin_headers):
    """
    UC-027 [Bad Ending]:
    Format tanggal tidak valid mengembalikan 400 Bad Request, filter tidak cocok mengembalikan [].
    """
    # Format tanggal ngawur
    res_bad_date = client.get("/api/admin/logs?date=15-11-2026", headers=admin_headers)
    assert res_bad_date.status_code == 400
    assert "Format parameter date tidak valid" in res_bad_date.json()["detail"]

    # Tipe aktivitas yang tidak ada
    res_empty = client.get("/api/admin/logs?activity_type=UNKNOWN_ACTION_99", headers=admin_headers)
    assert res_empty.status_code == 200
    assert res_empty.json() == []


def test_uc027_case3_get_logs_blocker_non_admin_and_unauth(client, regular_user_headers):
    """
    UC-027 [Blocker]:
    Akses ke log aktivitas sistem oleh non-admin ditolak (403 Forbidden) dan tanpa login ditolak (401 Unauthorized).
    """
    # Non-admin
    res_forbidden = client.get("/api/admin/logs", headers=regular_user_headers)
    assert res_forbidden.status_code == 403

    # Unauthenticated
    res_unauth = client.get("/api/admin/logs")
    assert res_unauth.status_code == 401
