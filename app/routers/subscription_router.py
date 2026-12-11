import base64
import hashlib
import hmac
import json
import os
import random
import urllib.request
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User, SubscriptionTransaction, ActivityLog
from app.schemas import (
    SubscriptionPlanItem,
    SubscriptionCheckoutRequest,
    SubscriptionTransactionResponse,
    MidtransWebhookRequest,
)
from app.security import get_current_user
from app.services.email_service import send_email_notification

router = APIRouter(prefix="/api/subscriptions", tags=["Subscriptions & Midtrans Sandbox"])

TIER_RANK = {"Free": 0, "Premium": 1, "Tim": 2}
SUBSCRIPTION_DURATION_DAYS = 30

# Daftar paket langganan KICKDIARY (IDR untuk Indonesia, USD untuk Internasional - FR-006)
SUBSCRIPTION_PLANS = {
    "Free": {
        "tier": "Free",
        "name": "Free (Starter)",
        "price_idr": 0,
        "price_usd": 0.0,
        "target_audience": "Pemain amatir coba-coba",
        "features": [
            "Maksimal 5 Generate Story per bulan",
            "Catat Data Pertandingan & Metrik Kustom",
            "Pencarian & Profil Pemain Profesional",
        ],
    },
    "Premium": {
        "tier": "Premium",
        "name": "Premium (Individu)",
        "price_idr": 29000,
        "price_usd": 1.99,
        "target_audience": "Pemain & kreator individu perorangan",
        "features": [
            "Unlimited Generate Match Story & Football Diary",
            "Generate Season Review (Individu) & Ulasan 1 Laga",
            "Naskah Video Kreator (.TXT & .JSON) Tanpa Batas",
            "Ekspor Diary ke Dokumen PDF Resmi A4",
        ],
    },
    "Tim": {
        "tier": "Tim",
        "name": "Tim (Klub & Media Massa)",
        "price_idr": 99000,
        "price_usd": 6.99,
        "target_audience": "Admin sosial media klub sepakbola, komunitas & media massa",
        "features": [
            "Seluruh fitur akses penuh paket Premium",
            "Eksklusif Studio Klub & Generate Club Story",
            "Input Statistik Klub 1 Musim & Agregasi Pertandingan Klub",
            "Siap untuk artikel website resmi klub & naskah video rekap",
        ],
    },
}


def _send_expiry_email_resend(to_email: str, full_name: str, last_tier: str) -> bool:
    """
    Mengirim email pengingat masa aktif paket berakhir & rekomendasi perpanjangan (ala Spotify)
    melalui layanan email terpusat (Gmail SMTP prioritas utama, fallback Resend API).
    """
    subject = f"KICKDIARY — Masa Aktif Paket {last_tier} Anda Telah Berakhir"
    html_body = (
        f"<div style='font-family:Arial,sans-serif;max-width:520px;margin:auto;padding:24px;border:1px solid #e2e8f0;'>"
        f"<h2 style='color:#0f172a;margin-top:0;'>Masa Aktif Paket {last_tier} Berakhir</h2>"
        f"<p>Halo <strong>{full_name}</strong>,</p>"
        f"<p>Masa aktif langganan <strong>{last_tier}</strong> Anda di KICKDIARY telah berakhir dan akun Anda kembali ke tier <strong>Free</strong>.</p>"
        f"<p>Kami merekomendasikan untuk segera memperpanjang paket <strong>{last_tier}</strong> agar Anda dapat kembali menikmati seluruh fitur penuh tanpa batas.</p>"
        f"<p style='font-size:12px;color:#64748b;'>Silakan login ke KICKDIARY dan klik tombol Perpanjang Langganan pada menu Profil.</p>"
        f"</div>"
    )
    return send_email_notification(to_email, subject, html_body)


def _send_payment_success_email(
    to_email: str,
    full_name: str,
    target_tier: str,
    order_id: str,
    amount_idr: int,
    expires_at: datetime,
) -> bool:
    """
    UC-008 & NFR-010: Mengirim email konfirmasi pembayaran berhasil & bukti aktivasi paket 30 hari
    melalui layanan email terpusat (Gmail SMTP prioritas utama, fallback Resend API).
    """
    exp_str = expires_at.strftime("%d %B %Y")
    subject = f"KICKDIARY — Pembayaran Berhasil! Paket {target_tier} Aktif"
    html_body = (
        f"<div style='font-family:Arial,sans-serif;max-width:520px;margin:auto;padding:24px;border:1px solid #e2e8f0;'>"
        f"<h2 style='color:#0f172a;margin-top:0;'>Pembayaran Berhasil Diverifikasi</h2>"
        f"<p>Halo <strong>{full_name}</strong>,</p>"
        f"<p>Terima kasih! Pembayaran upgrade langganan KICKDIARY Anda telah berhasil diverifikasi.</p>"
        f"<table style='width:100%;border-collapse:collapse;margin:16px 0;font-size:13px;'>"
        f"<tr><td style='padding:6px 0;color:#64748b;'>Order ID</td><td style='padding:6px 0;font-weight:bold;'>{order_id}</td></tr>"
        f"<tr><td style='padding:6px 0;color:#64748b;'>Paket Aktif</td><td style='padding:6px 0;font-weight:bold;color:#b45309;'>{target_tier}</td></tr>"
        f"<tr><td style='padding:6px 0;color:#64748b;'>Total Bayar</td><td style='padding:6px 0;font-weight:bold;'>Rp {amount_idr:,}</td></tr>"
        f"<tr><td style='padding:6px 0;color:#64748b;'>Aktif Hingga</td><td style='padding:6px 0;font-weight:bold;'>{exp_str}</td></tr>"
        f"</table>"
        f"<p style='font-size:12px;color:#64748b;'>Selamat menikmati seluruh fitur penuh KICKDIARY!</p>"
        f"</div>"
    )
    return send_email_notification(to_email, subject, html_body)


def check_and_sync_subscription_expiry(user: User, db: Session) -> Optional[str]:
    """
    Memeriksa apakah masa aktif paket berbayar (30 hari) sudah berakhir.
    Jika sudah berakhir:
    - Otomatis turunkan tier user ke 'Free' (tetap menyimpan last_paid_tier sebagai rekomendasi perpanjangan).
    - Kirim email notifikasi masa aktif habis via Resend API (1x per siklus).
    - Kembalikan pesan notifikasi untuk ditampilkan di banner website KICKDIARY.
    """
    now = datetime.utcnow()
    if user.tier in ("Premium", "Tim") and user.subscription_expires_at and user.subscription_expires_at < now:
        expired_tier = user.tier
        user.last_paid_tier = expired_tier
        user.tier = "Free"
        if not user.expiry_notified:
            _send_expiry_email_resend(user.email, user.full_name, expired_tier)
            user.expiry_notified = 1
            db.add(
                ActivityLog(
                    user_id=user.id,
                    activity_type="SUBSCRIPTION_EXPIRED",
                    description=f"Masa aktif paket {expired_tier} milik {user.email} telah berakhir. Akun kembali ke Free & notifikasi perpanjangan dikirim.",
                )
            )
        db.commit()
        db.refresh(user)
        return (
            f"Masa aktif paket {expired_tier} Anda telah berakhir. "
            f"Rekomendasi: perpanjang kembali paket {expired_tier} untuk membuka seluruh fitur penuh."
        )

    # Jika sudah turun ke Free karena expired dan punya riwayat last_paid_tier, tetap tampilkan pengingat perpanjangan di website
    if user.tier == "Free" and user.last_paid_tier and user.subscription_expires_at and user.subscription_expires_at < now:
        return (
            f"Masa aktif paket {user.last_paid_tier} Anda telah berakhir. "
            f"Rekomendasi: perpanjang kembali paket {user.last_paid_tier} untuk melanjutkan akses penuh."
        )
    return None


def _create_midtrans_sandbox_charge(
    order_id: str,
    amount_idr: int,
    payment_method: str,
    bank: str,
    user: User,
) -> dict:
    """
    Menghubungi API resmi Midtrans Sandbox:
    - QRIS, GoPay, Virtual Account -> Core API (https://api.sandbox.midtrans.com/v2/charge)
    - Visa / Mastercard (credit_card) -> Snap API (https://app.sandbox.midtrans.com/snap/v1/transactions)
      agar pengguna mengisi nomor kartu uji coba resmi Midtrans secara aman (bukan barcode QR).
    """
    server_key = (settings.MIDTRANS_SERVER_KEY or os.environ.get("MIDTRANS_SERVER_KEY") or "").strip()

    if server_key and not os.environ.get("PYTEST_CURRENT_TEST"):
        auth_token = base64.b64encode(f"{server_key}:".encode("utf-8")).decode("utf-8")
        snap_base = "https://app.midtrans.com" if settings.MIDTRANS_IS_PRODUCTION else "https://app.sandbox.midtrans.com"
        snap_url = f"{snap_base}/snap/v1/transactions"

        # Semua 4 metode pembayaran (QRIS, GoPay, Virtual Account, Visa/Mastercard) menggunakan
        # Midtrans Snap Embedded agar tampil langsung di dalam website KICKDIARY tanpa membuka tab baru.
        if payment_method == "credit_card":
            enabled_payments = ["credit_card"]
            instruction = "Lengkapi nomor kartu Visa/Mastercard uji coba Midtrans langsung pada jendela pembayaran di bawah."
        elif payment_method == "virtual_account":
            bank_code = (bank or "bca").lower()
            va_channel = f"{bank_code}_va" if bank_code in ("bca", "bni", "bri", "cimb") else "bca_va"
            enabled_payments = [va_channel]
            instruction = f"Salin Nomor Virtual Account {bank_code.upper()} dari jendela pembayaran di bawah lalu selesaikan pembayaran."
        elif payment_method == "gopay":
            enabled_payments = ["gopay"]
            instruction = "Selesaikan pembayaran GoPay langsung melalui jendela pembayaran Midtrans di bawah."
        else:  # qris (langsung kanal GoPay QRIS Midtrans agar tidak muncul menu ganda)
            enabled_payments = ["gopay"]
            instruction = "Scan kode QRIS yang muncul pada jendela pembayaran di bawah untuk menyelesaikan transaksi."

        frontend_url = (
            (settings.ALLOWED_ORIGINS or "http://localhost:3000").split(",")[0].strip()
            or "http://localhost:3000"
        )
        snap_payload = {
            "transaction_details": {"order_id": order_id, "gross_amount": amount_idr},
            "enabled_payments": enabled_payments,
            "credit_card": {"secure": True},
            "customer_details": {"first_name": user.full_name, "email": user.email},
            "callbacks": {
                "finish": frontend_url,
                "error": frontend_url,
                "pending": frontend_url,
            },
        }
        req = urllib.request.Request(
            snap_url,
            data=json.dumps(snap_payload).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Basic {auth_token}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            redirect_url = body.get("redirect_url")
            return {
                "midtrans_mode": "midtrans_snap_sandbox_live",
                "qr_code_url": None,
                "va_number": None,
                "snap_redirect_url": redirect_url,
                "instruction": instruction,
            }

    # Mode Built-in Midtrans Sandbox Emulator (untuk pytest & demo offline)
    rand_digits = "".join(str(random.randint(0, 9)) for _ in range(10))
    if payment_method == "qris":
        qr_data = f"https://api.qrserver.com/v1/create-qr-code/?size=200x200&data=MIDTRANS-SANDBOX-QRIS-{order_id}-{amount_idr}"
        return {
            "midtrans_mode": "midtrans_sandbox_emulator",
            "qr_code_url": qr_data,
            "va_number": None,
            "snap_redirect_url": None,
            "instruction": f"Scan kode QRIS Midtrans Sandbox (Nominal: Rp {amount_idr:,}) atau klik Simulasi Bayar Sukses.",
        }
    elif payment_method == "virtual_account":
        bank_code = (bank or "BCA").upper()
        va_number = f"8800{rand_digits}"
        return {
            "midtrans_mode": "midtrans_sandbox_emulator",
            "qr_code_url": None,
            "va_number": va_number,
            "snap_redirect_url": None,
            "instruction": f"Transfer ke Nomor Virtual Account {bank_code}: {va_number} sebesar Rp {amount_idr:,} (Midtrans Sandbox).",
        }
    elif payment_method == "gopay":
        qr_data = f"https://api.qrserver.com/v1/create-qr-code/?size=200x200&data=MIDTRANS-SANDBOX-GOPAY-{order_id}"
        return {
            "midtrans_mode": "midtrans_sandbox_emulator",
            "qr_code_url": qr_data,
            "va_number": None,
            "snap_redirect_url": None,
            "instruction": f"Scan QR GoPay Midtrans Sandbox (Nominal: Rp {amount_idr:,}).",
        }
    else:
        return {
            "midtrans_mode": "midtrans_snap_sandbox_emulator",
            "qr_code_url": None,
            "va_number": None,
            "snap_redirect_url": f"https://app.sandbox.midtrans.com/snap/v2/vtweb/{order_id}",
            "instruction": f"Buka halaman Midtrans Snap Sandbox untuk memasukkan Kartu Visa/Mastercard uji coba (4811-1111-1111-1114 | Exp: 12/30 | CVV: 123).",
        }


@router.get("/plans", response_model=List[SubscriptionPlanItem])
def get_subscription_plans():
    """
    UC-007 Langkah 2 & FR-006: Menampilkan daftar paket tier (Free, Premium, Tim)
    beserta harga dalam Rupiah (IDR) dan USD.
    """
    return [SubscriptionPlanItem(**plan) for plan in SUBSCRIPTION_PLANS.values()]


@router.post("/checkout", response_model=SubscriptionTransactionResponse, status_code=status.HTTP_201_CREATED)
def checkout_subscription_upgrade(
    req: SubscriptionCheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    UC-007 (Upgrade Langganan) & UC-008 (Pembayaran Langganan via Midtrans Sandbox).
    Mencegah transaksi ganda & downgrade selama masa aktif paket (30 hari) masih berjalan.
    """
    # Sinkronkan status masa aktif paket terlebih dahulu
    check_and_sync_subscription_expiry(current_user, db)

    target_tier = req.target_tier.strip()
    if target_tier not in ("Premium", "Tim"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tier tujuan harus berupa 'Premium' atau 'Tim'.",
        )

    now = datetime.utcnow()
    has_active_paid_plan = (
        current_user.tier in ("Premium", "Tim")
        and (current_user.subscription_expires_at is None or current_user.subscription_expires_at > now)
    )

    # UC-007 Alt Flow 3.1a: Memilih tier yang sama dengan saat ini saat masih aktif
    if current_user.tier == target_tier and has_active_paid_plan:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Anda sudah berada di tier ini",
        )

    # Cegah downgrade / transaksi ganda saat paket lebih tinggi (Tim) masih aktif di bulan ini
    if has_active_paid_plan and TIER_RANK.get(target_tier, 0) < TIER_RANK.get(current_user.tier, 0):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Anda sedang berada di paket {current_user.tier} yang sudah mencakup seluruh fitur {target_tier}. Perubahan paket hanya dapat dilakukan setelah masa aktif berakhir.",
        )

    plan = SUBSCRIPTION_PLANS[target_tier]
    order_id = f"KD-{current_user.id}-{int(datetime.utcnow().timestamp())}-{random.randint(100, 999)}"
    method = (req.payment_method or "qris").lower()

    try:
        midtrans_res = _create_midtrans_sandbox_charge(
            order_id=order_id,
            amount_idr=plan["price_idr"],
            payment_method=method,
            bank=req.bank or "bca",
            user=current_user,
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Sistem pembayaran sedang gangguan, coba lagi nanti",
        )

    tx = SubscriptionTransaction(
        order_id=order_id,
        user_id=current_user.id,
        target_tier=target_tier,
        amount_idr=plan["price_idr"],
        amount_usd=plan["price_usd"],
        payment_method=method,
        payment_instruction=midtrans_res.get("instruction"),
        qr_code_url=midtrans_res.get("qr_code_url"),
        va_number=midtrans_res.get("va_number"),
        snap_redirect_url=midtrans_res.get("snap_redirect_url"),
        status="PENDING",
        midtrans_mode=midtrans_res.get("midtrans_mode", "midtrans_sandbox_emulator"),
        email_notified=0,
    )
    db.add(tx)

    log = ActivityLog(
        user_id=current_user.id,
        activity_type="PAYMENT_INITIATED",
        description=f"Membuat pesanan upgrade ke tier {target_tier} via Midtrans Sandbox ({method.upper()}, Order: {order_id}).",
    )
    db.add(log)
    db.commit()
    db.refresh(tx)

    return SubscriptionTransactionResponse(
        order_id=tx.order_id,
        target_tier=tx.target_tier,
        amount_idr=tx.amount_idr,
        amount_usd=tx.amount_usd,
        payment_method=tx.payment_method,
        payment_instruction=tx.payment_instruction,
        qr_code_url=tx.qr_code_url,
        va_number=tx.va_number,
        snap_redirect_url=tx.snap_redirect_url,
        status=tx.status,
        midtrans_mode=tx.midtrans_mode,
        email_notified=bool(tx.email_notified),
        message="Instruksi pembayaran Midtrans Sandbox berhasil dibuat.",
    )


@router.post("/webhook", response_model=SubscriptionTransactionResponse)
def handle_midtrans_webhook(
    payload: MidtransWebhookRequest,
    db: Session = Depends(get_db),
):
    """
    UC-008 Langkah 5-7 & Exc Flow 4.1a / 5.1a:
    Menerima konfirmasi pembayaran dari Midtrans, mengaktifkan tier selama 30 hari,
    menyimpan last_paid_tier, mencatat ActivityLog (NFR-013), dan notifikasi email (NFR-010).
    """
    tx = (
        db.query(SubscriptionTransaction)
        .filter(SubscriptionTransaction.order_id == payload.order_id)
        .first()
    )
    if not tx:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pesanan pembayaran tidak ditemukan.",
        )

    # Verifikasi signature_key SHA-512 resmi Midtrans (NFR-003)
    # Wajib saat produksi (MIDTRANS_IS_PRODUCTION=True) atau setiap kali signature_key dikirim
    server_key = (settings.MIDTRANS_SERVER_KEY or os.environ.get("MIDTRANS_SERVER_KEY") or "").strip()
    if payload.signature_key is not None or settings.MIDTRANS_IS_PRODUCTION:
        if not payload.signature_key or not server_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Signature webhook Midtrans tidak valid atau tidak lengkap.",
            )
        status_code_str = payload.status_code or "200"
        gross_amount_str = payload.gross_amount or f"{tx.amount_idr}.00"
        raw_sig = f"{payload.order_id}{status_code_str}{gross_amount_str}{server_key}"
        expected_sig = hashlib.sha512(raw_sig.encode("utf-8")).hexdigest()
        if not hmac.compare_digest(expected_sig, payload.signature_key.strip().lower()):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Signature webhook Midtrans tidak valid.",
            )

    user = db.query(User).filter(User.id == tx.user_id).first()
    tx_status = (payload.transaction_status or "").lower()

    if tx_status in ("settlement", "capture"):
        tx.status = "SETTLEMENT"
        tx.email_notified = 1
        if user:
            expires_at = datetime.utcnow() + timedelta(days=SUBSCRIPTION_DURATION_DAYS)
            user.tier = tx.target_tier
            user.last_paid_tier = tx.target_tier
            user.subscription_expires_at = expires_at
            user.expiry_notified = 0
            db.add(
                ActivityLog(
                    user_id=user.id,
                    activity_type="PAYMENT_SUCCESS",
                    description=f"Pembayaran Midtrans sukses ({tx.order_id}). Akun {user.email} aktif di tier {tx.target_tier} selama {SUBSCRIPTION_DURATION_DAYS} hari.",
                )
            )
            _send_payment_success_email(
                user.email, user.full_name, tx.target_tier, tx.order_id, tx.amount_idr, expires_at
            )
        db.commit()
        db.refresh(tx)
        msg = f"Pembayaran berhasil diverifikasi! Paket {tx.target_tier} aktif selama 30 hari. Notifikasi email telah dikirim."
    elif tx_status == "expire":
        tx.status = "EXPIRED"
        tx.email_notified = 1
        if user:
            db.add(
                ActivityLog(
                    user_id=user.id,
                    activity_type="PAYMENT_FAILED",
                    description=f"Pembayaran Midtrans kadaluarsa ({tx.order_id}) untuk tier {tx.target_tier}.",
                )
            )
        db.commit()
        db.refresh(tx)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Waktu pembayaran habis, silakan buat pesanan baru",
        )
    elif tx_status == "pending":
        tx.status = "PENDING"
        db.commit()
        db.refresh(tx)
        msg = "Status pembayaran masih Pending. Silakan cek manual di dashboard."
    else:
        tx.status = "FAILED"
        tx.email_notified = 1
        if user:
            db.add(
                ActivityLog(
                    user_id=user.id,
                    activity_type="PAYMENT_FAILED",
                    description=f"Pembayaran Midtrans gagal ({tx.order_id}, status: {tx_status}).",
                )
            )
        db.commit()
        db.refresh(tx)
        msg = "Pembayaran gagal atau dibatalkan."

    return SubscriptionTransactionResponse(
        order_id=tx.order_id,
        target_tier=tx.target_tier,
        amount_idr=tx.amount_idr,
        amount_usd=tx.amount_usd,
        payment_method=tx.payment_method,
        payment_instruction=tx.payment_instruction,
        qr_code_url=tx.qr_code_url,
        va_number=tx.va_number,
        snap_redirect_url=tx.snap_redirect_url,
        status=tx.status,
        midtrans_mode=tx.midtrans_mode,
        email_notified=bool(tx.email_notified),
        message=msg,
    )


@router.get("/status/{order_id}", response_model=SubscriptionTransactionResponse)
def check_payment_status_manual(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    UC-008 Exc Flow 5.1a & Live Midtrans Status Sync:
    Mengecek status pembayaran langsung ke Midtrans Sandbox API (GET /v2/{order_id}/status)
    apabila MIDTRANS_SERVER_KEY terkonfigurasi. Jika Midtrans mengembalikan 'settlement'/'capture',
    otomatis mengaktifkan paket 30 hari di KICKDIARY tanpa perlu tombol simulasi lokal!
    """
    tx = (
        db.query(SubscriptionTransaction)
        .filter(
            SubscriptionTransaction.order_id == order_id,
            SubscriptionTransaction.user_id == current_user.id,
        )
        .first()
    )
    if not tx:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaksi tidak ditemukan.",
        )

    # Jika masih PENDING dan kunci Midtrans Sandbox aktif, tanyakan status asli ke server Midtrans
    server_key = (settings.MIDTRANS_SERVER_KEY or os.environ.get("MIDTRANS_SERVER_KEY") or "").strip()
    if tx.status == "PENDING" and server_key and not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            api_base = "https://api.midtrans.com" if settings.MIDTRANS_IS_PRODUCTION else "https://api.sandbox.midtrans.com"
            url = f"{api_base}/v2/{order_id}/status"
            auth_token = base64.b64encode(f"{server_key}:".encode("utf-8")).decode("utf-8")
            req = urllib.request.Request(
                url,
                headers={
                    "Accept": "application/json",
                    "Authorization": f"Basic {auth_token}",
                },
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                mid_status = (body.get("transaction_status") or "").lower()
                if mid_status in ("settlement", "capture"):
                    expires_at = datetime.utcnow() + timedelta(days=SUBSCRIPTION_DURATION_DAYS)
                    tx.status = "SETTLEMENT"
                    tx.email_notified = 1
                    current_user.tier = tx.target_tier
                    current_user.last_paid_tier = tx.target_tier
                    current_user.subscription_expires_at = expires_at
                    current_user.expiry_notified = 0
                    db.add(
                        ActivityLog(
                            user_id=current_user.id,
                            activity_type="PAYMENT_SUCCESS",
                            description=f"Pembayaran Midtrans Live terverifikasi ({tx.order_id}). Akun {current_user.email} aktif di tier {tx.target_tier} selama {SUBSCRIPTION_DURATION_DAYS} hari.",
                        )
                    )
                    db.commit()
                    db.refresh(tx)
                    _send_payment_success_email(
                        current_user.email,
                        current_user.full_name,
                        tx.target_tier,
                        tx.order_id,
                        tx.amount_idr,
                        expires_at,
                    )
                elif mid_status == "expire":
                    tx.status = "EXPIRED"
                    db.commit()
                    db.refresh(tx)
                elif mid_status in ("deny", "cancel"):
                    tx.status = "FAILED"
                    db.commit()
                    db.refresh(tx)
        except Exception:
            pass

    msg = (
        f"Pembayaran lunas terverifikasi Midtrans! Paket {tx.target_tier} aktif selama 30 hari."
        if tx.status == "SETTLEMENT"
        else "Menunggu pembayaran diselesaikan di Midtrans Sandbox..."
        if tx.status == "PENDING"
        else "Waktu pembayaran habis, silakan buat pesanan baru"
    )
    return SubscriptionTransactionResponse(
        order_id=tx.order_id,
        target_tier=tx.target_tier,
        amount_idr=tx.amount_idr,
        amount_usd=tx.amount_usd,
        payment_method=tx.payment_method,
        payment_instruction=tx.payment_instruction,
        qr_code_url=tx.qr_code_url,
        va_number=tx.va_number,
        snap_redirect_url=tx.snap_redirect_url,
        status=tx.status,
        midtrans_mode=tx.midtrans_mode,
        email_notified=bool(tx.email_notified),
        message=msg,
    )
