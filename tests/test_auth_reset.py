import pytest
from datetime import datetime, timedelta
from app.models import User, PasswordResetToken
from app.security import hash_password


def test_uc003_logout_revokes_token_on_server(client, db_session):
    """UC-003 & NFR-003: Setelah logout, token JWT lama langsung ditolak (401) oleh server."""
    client.post(
        "/api/auth/register",
        json={"full_name": "Logout Tester", "email": "logout_user@gmail.com", "password": "password123"},
    )
    login_res = client.post(
        "/api/auth/login",
        json={"email": "logout_user@gmail.com", "password": "password123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Sebelum logout: akses profil berhasil
    assert client.get("/api/auth/profile", headers=headers).status_code == 200

    # Logout -> token dicabut di server
    out_res = client.post("/api/auth/logout", headers=headers)
    assert out_res.status_code == 200

    # Setelah logout: token lama ditolak (401 Unauthorized)
    after_res = client.get("/api/auth/profile", headers=headers)
    assert after_res.status_code == 401


def test_uc004_reset_password_full_flow_and_exceptions(client, db_session):
    """UC-004: Pesan netral email tak terdaftar, token kadaluarsa, password < 8 karakter, & happy ending."""
    client.post(
        "/api/auth/register",
        json={"full_name": "Reset Tester", "email": "reset_user@gmail.com", "password": "oldpassword123"},
    )

    # Exc Flow 2.1a: Email tidak terdaftar tetap kembalikan pesan netral
    unreg_res = client.post("/api/auth/forgot-password", json={"email": "tidakada@gmail.com"})
    assert unreg_res.status_code == 200
    assert unreg_res.json()["message"] == "Jika email terdaftar, link akan dikirim"

    # Request reset untuk email terdaftar
    req_res = client.post("/api/auth/forgot-password", json={"email": "reset_user@gmail.com"})
    assert req_res.status_code == 200
    assert req_res.json()["message"] == "Jika email terdaftar, link akan dikirim"
    reset_token = req_res.json()["dev_reset_token"]

    # Exc Flow 6.1a: Password baru < 8 karakter
    short_res = client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "123"},
    )
    assert short_res.status_code == 400
    assert short_res.json()["detail"] == "Password minimal 8 karakter"

    # Happy Ending: Reset password berhasil & bisa login dengan password baru
    ok_res = client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "newpassword123"},
    )
    assert ok_res.status_code == 200

    login_new = client.post(
        "/api/auth/login",
        json={"email": "reset_user@gmail.com", "password": "newpassword123"},
    )
    assert login_new.status_code == 200

    # Exc Flow 5.1a: Token yang sudah dipakai / kadaluarsa ditolak
    reuse_res = client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "anotherpassword123"},
    )
    assert reuse_res.status_code == 400
    assert reuse_res.json()["detail"] == "Link reset sudah tidak berlaku"


def test_login_lockout_3_attempts_and_unlock_via_reset(client, db_session):
    """Batas maksimal 3x percobaan login gagal -> akun terkunci 5 menit (429) & terbuka kembali setelah reset password."""
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Lockout Tester",
            "email": "lockout_user@gmail.com",
            "password": "password123",
            "position": "RW - Right Winger",
            "playstyle": "Inside Forward",
        },
    )

    # 2 percobaan gagal pertama -> 401
    r1 = client.post("/api/auth/login", json={"email": "lockout_user@gmail.com", "password": "wrong1"})
    assert r1.status_code == 401
    r2 = client.post("/api/auth/login", json={"email": "lockout_user@gmail.com", "password": "wrong2"})
    assert r2.status_code == 401

    # Percobaan gagal ke-3 -> 429 Lockout 5 menit
    r3 = client.post("/api/auth/login", json={"email": "lockout_user@gmail.com", "password": "wrong3"})
    assert r3.status_code == 429
    assert "5 menit" in r3.json()["detail"]

    # Percobaan ke-4 meski password benar tetap terkunci selama 5 menit (429)
    r4 = client.post("/api/auth/login", json={"email": "lockout_user@gmail.com", "password": "password123"})
    assert r4.status_code == 429

    # Reset password membuka kunci akun
    forgot = client.post("/api/auth/forgot-password", json={"email": "lockout_user@gmail.com"})
    token = forgot.json()["dev_reset_token"]
    reset = client.post("/api/auth/reset-password", json={"token": token, "new_password": "unlocked123"})
    assert reset.status_code == 200

    # Login kembali berhasil
    ok = client.post("/api/auth/login", json={"email": "lockout_user@gmail.com", "password": "unlocked123"})
    assert ok.status_code == 200
