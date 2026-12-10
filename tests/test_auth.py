from datetime import datetime, timedelta
import pytest
from app.models import User, EmailVerificationToken
from app.security import verify_password


# ==============================================================================
# 1. UC-001: MENDAFTARKAN AKUN (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc001_case1_register_happy_ending(client):
    """UC-001 [Happy Ending]: Registrasi akun baru dengan data valid & password >= 8 karakter."""
    payload = {
        "full_name": "Raka Pratama",
        "email": "raka@test.com",
        "password": "rahasia123",
        "position": "Striker",
        "country": "Indonesia"
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "raka@test.com"
    assert data["full_name"] == "Raka Pratama"
    assert data["tier"] == "Free"
    assert data["role"] == "User"


def test_uc001_case2_register_bad_ending_duplicate_email(client):
    """UC-001 [Bad Ending]: Registrasi menggunakan email yang sudah terdaftar ditolak (400)."""
    payload = {
        "full_name": "Raka",
        "email": "raka@test.com",
        "password": "rahasia123"
    }
    client.post("/api/auth/register", json=payload)
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 400
    assert "Email sudah digunakan" in response.json()["detail"]


def test_uc001_case3_register_blocker_short_password_and_invalid_email(client):
    """UC-001 [Blocker]: Registrasi dengan password < 8 karakter atau email rusak diblokir (422)."""
    res_short = client.post("/api/auth/register", json={
        "full_name": "Raka",
        "email": "raka2@test.com",
        "password": "123"
    })
    assert res_short.status_code == 422

    res_bad_email = client.post("/api/auth/register", json={
        "full_name": "Raka",
        "email": "bukan_format_email",
        "password": "rahasia123"
    })
    assert res_bad_email.status_code == 422


# ==============================================================================
# 2. UC-002: LOGIN (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc002_case1_login_happy_ending(client):
    """UC-002 [Happy Ending]: Login dengan kredensial valid menghasilkan JWT Bearer token."""
    client.post("/api/auth/register", json={
        "full_name": "Raka Pratama",
        "email": "raka@test.com",
        "password": "rahasia123"
    })
    response = client.post("/api/auth/login", json={
        "email": "raka@test.com",
        "password": "rahasia123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["role"] == "User"


def test_uc002_case2_login_bad_ending_wrong_password(client):
    """UC-002 [Bad Ending]: Login dengan password salah atau email tidak terdaftar ditolak (401)."""
    client.post("/api/auth/register", json={
        "full_name": "Raka Pratama",
        "email": "raka@test.com",
        "password": "rahasia123"
    })
    response = client.post("/api/auth/login", json={
        "email": "raka@test.com",
        "password": "salahpassword123"
    })
    assert response.status_code == 401
    assert "Email atau password salah" in response.json()["detail"]


def test_uc002_case3_login_blocker_missing_fields(client):
    """UC-002 [Blocker]: Mengirim request login tanpa field password/email diblokir (422)."""
    response = client.post("/api/auth/login", json={"email": "raka@test.com"})
    assert response.status_code == 422


# ==============================================================================
# 3. UC-003: LOGOUT (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc003_case1_logout_happy_ending(client):
    """UC-003 [Happy Ending]: Pengguna aktif melakukan logout dan sesi diakhiri."""
    client.post("/api/auth/register", json={
        "full_name": "Raka Pratama",
        "email": "raka@test.com",
        "password": "rahasia123"
    })
    login_res = client.post("/api/auth/login", json={"email": "raka@test.com", "password": "rahasia123"})
    token = login_res.json()["access_token"]

    response = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert "Sesi berhasil diakhiri" in response.json()["message"]


def test_uc003_case2_logout_bad_ending_corrupted_token(client):
    """UC-003 [Bad Ending]: Logout menggunakan token JWT palsu/rusak ditolak (401)."""
    response = client.post("/api/auth/logout", headers={"Authorization": "Bearer token_palsu_tidak_valid"})
    assert response.status_code == 401


def test_uc003_case3_logout_blocker_no_token(client):
    """UC-003 [Blocker]: Mengakses endpoint logout tanpa login (tanpa header Authorization) diblokir (401)."""
    response = client.post("/api/auth/logout")
    assert response.status_code == 401


# ==============================================================================
# 4. UC-005: MELIHAT DATA PROFIL (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc005_case1_view_profile_happy_ending(client):
    """UC-005 [Happy Ending]: Melihat data profil milik sendiri saat login."""
    client.post("/api/auth/register", json={
        "full_name": "Raka Pratama",
        "email": "raka@test.com",
        "password": "rahasia123",
        "position": "Midfielder"
    })
    login_res = client.post("/api/auth/login", json={"email": "raka@test.com", "password": "rahasia123"})
    token = login_res.json()["access_token"]

    response = client.get("/api/auth/profile", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert data["full_name"] == "Raka Pratama"
    assert data["position"] == "Midfielder"


def test_uc005_case2_view_profile_bad_ending_invalid_token(client):
    """UC-005 [Bad Ending]: Meminta profil dengan token sesi kedaluwarsa/rusak ditolak (401)."""
    response = client.get("/api/auth/profile", headers={"Authorization": "Bearer expired.jwt.token"})
    assert response.status_code == 401


def test_uc005_case3_view_profile_blocker_unauthenticated(client):
    """UC-005 [Blocker]: Mengakses data profil tanpa login diblokir (401)."""
    response = client.get("/api/auth/profile")
    assert response.status_code == 401


# ==============================================================================
# 5. UC-006: MENGUBAH DATA PROFIL (Happy Ending, Bad Ending, Blocker)
# ==============================================================================

def test_uc006_case1_update_profile_happy_ending(client):
    """UC-006 [Happy Ending]: Memperbarui nama, posisi, negara, dan bio secara permanen."""
    client.post("/api/auth/register", json={
        "full_name": "Raka Pratama",
        "email": "raka@test.com",
        "password": "rahasia123"
    })
    login_res = client.post("/api/auth/login", json={"email": "raka@test.com", "password": "rahasia123"})
    token = login_res.json()["access_token"]

    response = client.put("/api/auth/profile", json={
        "full_name": "Raka Pratama Jaya",
        "position": "Winger",
        "country": "Indonesia",
        "bio": "Menyerang dari sisi sayap cepat."
    }, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert data["full_name"] == "Raka Pratama Jaya"
    assert data["position"] == "Winger"


def test_uc006_case2_update_profile_bad_ending_invalid_payload_type(client):
    """UC-006 [Bad Ending]: Ukuran foto >2MB (Exc Flow 7.1a) atau tipe data salah ditolak (400 / 422)."""
    client.post("/api/auth/register", json={
        "full_name": "Raka Pratama",
        "email": "raka@test.com",
        "password": "rahasia123"
    })
    login_res = client.post("/api/auth/login", json={"email": "raka@test.com", "password": "rahasia123"})
    token = login_res.json()["access_token"]

    # Exc Flow 7.1a: Ukuran foto > 2MB
    oversized_photo = "data:image/png;base64," + ("A" * (2 * 1024 * 1024 + 100))
    res_photo = client.put("/api/auth/profile", json={
        "profile_picture": oversized_photo
    }, headers={"Authorization": f"Bearer {token}"})
    assert res_photo.status_code == 400
    assert "Ukuran foto maksimal 2MB" in res_photo.json()["detail"]

    # Tipe data salah (422)
    response = client.put("/api/auth/profile", json={
        "full_name": ["Bukan", "String"]
    }, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 422


def test_uc006_case3_update_profile_blocker_unauthenticated(client):
    """UC-006 [Blocker]: Mencoba mengubah profil tanpa token login diblokir (401)."""
    response = client.put("/api/auth/profile", json={"full_name": "Hacker"})
    assert response.status_code == 401


# ==============================================================================
# PENGUJIAN TAMBAHAN NFR KEAMANAN (NFR-003 & NFR-005)
# ==============================================================================

def test_nfr_005_bcrypt_encryption(db_session, client):
    """NFR-005: Password di database wajib terenkripsi Bcrypt 12 rounds ($2b$12$)."""
    client.post("/api/auth/register", json={
        "full_name": "Raka Pratama",
        "email": "raka@test.com",
        "password": "rahasia123"
    })
    user = db_session.query(User).filter(User.email == "raka@test.com").first()
    assert user is not None
    assert user.password_hash != "rahasia123"
    assert user.password_hash.startswith("$2b$12$")
    assert verify_password("rahasia123", user.password_hash) is True


def test_uc001_email_verification_otp_flow_and_custom_domain(db_session, client, monkeypatch):
    """
    SOP OWASP Auth + Penguatan UC-001:
    1. Menerima semua domain email valid (termasuk domain kampus seperti @kuliah.unmul.ac.id).
    2. Akun baru berstatus belum terverifikasi (is_verified=0) dan ditolak login (403) sebelum input OTP.
    3. OTP salah ditolak (400); kirim ulang OTP sebelum 60 detik ditolak (429 cooldown).
    4. Setelah melewati 60 detik, kirim ulang OTP berhasil (200) dan menghasilkan kode baru.
    5. Setelah verifikasi OTP valid, akun aktif (is_verified=1) dan bisa login normal (200).
    """
    monkeypatch.setenv("TEST_ENFORCE_EMAIL_VERIFICATION", "1")

    reg_res = client.post("/api/auth/register", json={
        "full_name": "Nabil Unmul",
        "email": "nabil@kuliah.unmul.ac.id",
        "password": "password123",
    })
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["email"] == "nabil@kuliah.unmul.ac.id"
    assert reg_data["is_verified"] == 0
    assert reg_data["requires_verification"] is True
    first_otp = reg_data["dev_verification_token"]
    assert first_otp and len(first_otp) == 5

    # Login sebelum verifikasi wajib ditolak (403)
    blocked_login = client.post("/api/auth/login", json={
        "email": "nabil@kuliah.unmul.ac.id",
        "password": "password123",
    })
    assert blocked_login.status_code == 403
    assert "belum diverifikasi" in blocked_login.json()["detail"].lower()

    # OTP salah wajib ditolak (400)
    wrong_otp = client.post("/api/auth/verify-email", json={
        "email": "nabil@kuliah.unmul.ac.id",
        "otp": "00000",
    })
    assert wrong_otp.status_code == 400

    # Kirim ulang OTP sebelum 60 detik wajib ditolak oleh cooldown (429)
    too_soon = client.post("/api/auth/resend-verification-otp", json={
        "email": "nabil@kuliah.unmul.ac.id",
    })
    assert too_soon.status_code == 429
    assert "detik" in too_soon.json()["detail"].lower()

    # Simulasikan waktu berlalu 61 detik -> kirim ulang OTP diizinkan (200)
    latest_token = db_session.query(EmailVerificationToken).order_by(EmailVerificationToken.id.desc()).first()
    latest_token.created_at = datetime.utcnow() - timedelta(seconds=61)
    db_session.commit()

    resend_res = client.post("/api/auth/resend-verification-otp", json={
        "email": "nabil@kuliah.unmul.ac.id",
    })
    assert resend_res.status_code == 200
    second_otp = resend_res.json()["dev_verification_token"]
    assert second_otp and len(second_otp) == 5

    # Verifikasi dengan OTP terbaru berhasil (200)
    verify_res = client.post("/api/auth/verify-email", json={
        "email": "nabil@kuliah.unmul.ac.id",
        "otp": second_otp,
    })
    assert verify_res.status_code == 200
    assert "berhasil diverifikasi" in verify_res.json()["message"].lower()

    # Login setelah verifikasi berhasil (200)
    ok_login = client.post("/api/auth/login", json={
        "email": "nabil@kuliah.unmul.ac.id",
        "password": "password123",
    })
    assert ok_login.status_code == 200
    assert "access_token" in ok_login.json()
