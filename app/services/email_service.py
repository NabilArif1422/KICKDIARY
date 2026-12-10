import json
import os
import smtplib
import urllib.request
from email.message import EmailMessage

from app.config import settings


def send_email_notification(to_email: str, subject: str, html_body: str, text_body: str = "") -> bool:
    """
    Layanan pengiriman email terpusat KICKDIARY (Google/Gmail-ready).
    Prioritas:
    1. Gmail SMTP (smtp.gmail.com:587) apabila SMTP_EMAIL & SMTP_APP_PASSWORD dikonfigurasi di .env.
       Cocok untuk pengiriman langsung menggunakan akun Google ke seluruh alamat Gmail pengguna.
    2. Resend API sebagai fallback apabila RESEND_API_KEY dikonfigurasi di .env.
    Tidak mengirim email nyata saat berjalan di bawah pytest.
    """
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False

    smtp_email = (settings.SMTP_EMAIL or os.environ.get("SMTP_EMAIL") or "").strip()
    smtp_pass = (settings.SMTP_APP_PASSWORD or os.environ.get("SMTP_APP_PASSWORD") or "").replace(" ", "").strip()

    # Prioritas 1: Gmail SMTP (Akun Google Asli)
    if smtp_email and smtp_pass:
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = f"KICKDIARY <{smtp_email}>"
            msg["To"] = to_email
            msg.set_content(text_body or subject)
            msg.add_alternative(html_body, subtype="html")
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
                server.starttls()
                server.login(smtp_email, smtp_pass)
                server.send_message(msg)
            return True
        except Exception as e:
            print(f"[GMAIL SMTP ERROR] {e}")

    # Prioritas 2: Fallback Resend API
    resend_key = (settings.RESEND_API_KEY or os.environ.get("RESEND_API_KEY") or "").strip()
    if resend_key:
        try:
            payload = json.dumps({
                "from": settings.RESEND_FROM_EMAIL,
                "to": [to_email],
                "subject": subject,
                "html": html_body,
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://api.resend.com/emails",
                data=payload,
                headers={
                    "Authorization": f"Bearer {resend_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "KickDiary/1.0",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                return 200 <= resp.status < 300
        except Exception as e:
            print(f"[RESEND API ERROR] {e}")

    return False
