import pytest
from app.models import User, ActivityLog
from app.security import hash_password, create_access_token


def _register_and_headers(db_session, email: str, tier: str = "Free"):
    user = User(
        email=email,
        password_hash=hash_password("password123"),
        full_name="Pemain Langganan",
        role="User",
        tier=tier,
        status="Active",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    token = create_access_token(data={"sub": str(user.id), "role": "User"})
    return user, {"Authorization": f"Bearer {token}"}


def test_uc007_plans_and_same_tier_blocked(client, db_session):
    """UC-007: Menampilkan paket IDR/USD (FR-006) dan menolak jika memilih tier yang sama (Alt Flow 3.1a)."""
    plans_res = client.get("/api/subscriptions/plans")
    assert plans_res.status_code == 200
    tiers = [p["tier"] for p in plans_res.json()]
    assert tiers == ["Free", "Premium", "Tim"]

    _, prem_headers = _register_and_headers(db_session, "already_prem@test.com", tier="Premium")
    same_res = client.post(
        "/api/subscriptions/checkout",
        json={"target_tier": "Premium", "payment_method": "qris"},
        headers=prem_headers,
    )
    assert same_res.status_code == 400
    assert same_res.json()["detail"] == "Anda sudah berada di tier ini"


def test_uc008_qris_and_va_checkout_then_webhook_settlement(client, db_session):
    """UC-008 [Happy Ending]: Checkout QRIS/VA Midtrans Sandbox -> Webhook settlement -> Tier user naik & log tercatat."""
    user, headers = _register_and_headers(db_session, "upgrade_user@test.com", tier="Free")

    # 1. Checkout QRIS ke Premium (Alt Flow 2.1a)
    res_qris = client.post(
        "/api/subscriptions/checkout",
        json={"target_tier": "Premium", "payment_method": "qris"},
        headers=headers,
    )
    assert res_qris.status_code == 201
    tx_qris = res_qris.json()
    assert tx_qris["status"] == "PENDING"
    assert tx_qris["qr_code_url"] is not None

    # Cek status manual saat masih Pending (Exc Flow 5.1a)
    st_res = client.get(f"/api/subscriptions/status/{tx_qris['order_id']}", headers=headers)
    assert st_res.status_code == 200
    assert st_res.json()["status"] == "PENDING"

    # Webhook Midtrans settlement -> akun otomatis naik ke Premium
    wh_res = client.post(
        "/api/subscriptions/webhook",
        json={"order_id": tx_qris["order_id"], "transaction_status": "settlement"},
    )
    assert wh_res.status_code == 200
    assert wh_res.json()["status"] == "SETTLEMENT"
    assert wh_res.json()["email_notified"] is True

    db_session.refresh(user)
    assert user.tier == "Premium"

    # 2. Upgrade lagi dari Premium ke Tim via Virtual Account (Alt Flow 2.1b)
    res_va = client.post(
        "/api/subscriptions/checkout",
        json={"target_tier": "Tim", "payment_method": "virtual_account", "bank": "bca"},
        headers=headers,
    )
    assert res_va.status_code == 201
    assert res_va.json()["va_number"] is not None

    wh_tim = client.post(
        "/api/subscriptions/webhook",
        json={"order_id": res_va.json()["order_id"], "transaction_status": "settlement"},
    )
    assert wh_tim.status_code == 200
    db_session.refresh(user)
    assert user.tier == "Tim"

    # Pastikan ActivityLog PAYMENT_SUCCESS tercatat (NFR-013)
    log = db_session.query(ActivityLog).filter(ActivityLog.activity_type == "PAYMENT_SUCCESS").first()
    assert log is not None

    # 3. Cegah downgrade / transaksi ganda: akun Tim yang masih aktif tidak boleh membeli Premium di bulan yang sama
    downgrade_res = client.post(
        "/api/subscriptions/checkout",
        json={"target_tier": "Premium", "payment_method": "qris"},
        headers=headers,
    )
    assert downgrade_res.status_code == 400
    assert "paket Tim" in downgrade_res.json()["detail"]


def test_uc008_credit_card_uses_snap_and_expiry_triggers_renewal_recommendation(client, db_session):
    """Visa/Mastercard menggunakan Midtrans Snap URL (bukan QR barcode), dan masa aktif habis otomatis turun ke Free + rekomendasikan paket terakhir."""
    from datetime import datetime, timedelta

    user, headers = _register_and_headers(db_session, "snap_and_expiry@test.com", tier="Free")

    # 1. Visa / Mastercard mengembalikan snap_redirect_url, bukan qr_code_url
    cc_res = client.post(
        "/api/subscriptions/checkout",
        json={"target_tier": "Premium", "payment_method": "credit_card"},
        headers=headers,
    )
    assert cc_res.status_code == 201
    cc_data = cc_res.json()
    assert cc_data["qr_code_url"] is None
    assert cc_data["snap_redirect_url"] is not None

    # Settlement -> aktif 30 hari
    client.post(
        "/api/subscriptions/webhook",
        json={"order_id": cc_data["order_id"], "transaction_status": "settlement"},
    )
    db_session.refresh(user)
    assert user.tier == "Premium"
    assert user.subscription_expires_at is not None

    # 2. Simulasikan masa aktif sudah habis (lewat 1 hari) -> get_profile otomatis turunkan ke Free & beri rekomendasi perpanjangan
    user.subscription_expires_at = datetime.utcnow() - timedelta(days=1)
    db_session.commit()

    prof_res = client.get("/api/auth/profile", headers=headers)
    assert prof_res.status_code == 200
    prof = prof_res.json()
    assert prof["tier"] == "Free"
    assert prof["recommended_tier"] == "Premium"
    assert prof["subscription_expired_notice"] is not None

    # Setelah habis, user bebas memperpanjang kembali paket Premium
    renew_res = client.post(
        "/api/subscriptions/checkout",
        json={"target_tier": "Premium", "payment_method": "qris"},
        headers=headers,
    )
    assert renew_res.status_code == 201


def test_uc008_expired_and_midtrans_down(client, db_session, monkeypatch):
    """UC-008 Exc Flow 4.1a (expired) & UC-007 Exc Flow 6.1a (Midtrans down)."""
    _, headers = _register_and_headers(db_session, "exp_user@test.com", tier="Free")

    res = client.post(
        "/api/subscriptions/checkout",
        json={"target_tier": "Premium", "payment_method": "qris"},
        headers=headers,
    )
    order_id = res.json()["order_id"]

    exp_res = client.post(
        "/api/subscriptions/webhook",
        json={"order_id": order_id, "transaction_status": "expire"},
    )
    assert exp_res.status_code == 400
    assert exp_res.json()["detail"] == "Waktu pembayaran habis, silakan buat pesanan baru"

    # Simulasi Midtrans sedang down
    def mock_down(*args, **kwargs):
        raise RuntimeError("Midtrans 503")

    monkeypatch.setattr("app.routers.subscription_router._create_midtrans_sandbox_charge", mock_down)
    down_res = client.post(
        "/api/subscriptions/checkout",
        json={"target_tier": "Tim", "payment_method": "qris"},
        headers=headers,
    )
    assert down_res.status_code == 503
    assert down_res.json()["detail"] == "Sistem pembayaran sedang gangguan, coba lagi nanti"


def test_nfr003_midtrans_sha512_signature_and_security_headers(client, db_session, monkeypatch):
    """NFR-003 Hardening: Verifikasi SHA-512 signature_key Midtrans & Security Headers HTTP."""
    import hashlib
    from app.config import settings

    _, headers = _register_and_headers(db_session, "sig_user@test.com", tier="Free")
    monkeypatch.setattr(settings, "MIDTRANS_SERVER_KEY", "test_midtrans_server_key_secret")

    res = client.post(
        "/api/subscriptions/checkout",
        json={"target_tier": "Premium", "payment_method": "qris"},
        headers=headers,
    )
    assert res.status_code == 201
    # Pastikan Security Headers terpasang pada respons HTTP
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"

    order_id = res.json()["order_id"]
    amount = res.json()["amount_idr"]

    # Signature palsu -> ditolak 403 Forbidden
    bad_sig = client.post(
        "/api/subscriptions/webhook",
        json={
            "order_id": order_id,
            "transaction_status": "settlement",
            "status_code": "200",
            "gross_amount": f"{amount}.00",
            "signature_key": "fake_tampered_signature_12345",
        },
    )
    assert bad_sig.status_code == 403

    # Signature SHA-512 asli -> diterima 200 OK
    valid_sig = hashlib.sha512(
        f"{order_id}200{amount}.00test_midtrans_server_key_secret".encode("utf-8")
    ).hexdigest()
    ok_sig = client.post(
        "/api/subscriptions/webhook",
        json={
            "order_id": order_id,
            "transaction_status": "settlement",
            "status_code": "200",
            "gross_amount": f"{amount}.00",
            "signature_key": valid_sig,
        },
    )
    assert ok_sig.status_code == 200
    assert ok_sig.json()["status"] == "SETTLEMENT"
