"""
SOP Provisioning Akun Administrator KICKDIARY (Standar Industri — CLI Server-Side)
==================================================================================
Digunakan oleh DevOps / Engineer yang memiliki akses langsung ke server untuk
membuat akun Administrator baru secara aman tanpa halaman registrasi publik dan
tanpa menuliskan password hardcoded di dalam source code (NFR-003 & NFR-004).

Cara menjalankan:
    cd "D:\KICKDIARY IPPL"
    .\.venv\Scripts\python.exe scripts\create_admin.py
"""

import getpass
import os
import sys

# Pastikan root proyek ada di sys.path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from sqlalchemy.orm import Session
from app.database import engine, Base
from app.models import User, ActivityLog
from app.security import hash_password


def main() -> None:
    print("=== KICKDIARY — SOP CLI Pembuatan Akun Administrator ===")
    Base.metadata.create_all(bind=engine)

    email = input("Email Admin (contoh: admin@kickdiary.com): ").strip().lower()
    if "@" not in email or "." not in email:
        print("Error: Format email tidak valid.")
        sys.exit(1)

    full_name = input("Nama Lengkap Admin [Administrator KickDiary]: ").strip() or "Administrator KickDiary"
    password = getpass.getpass("Password Admin (minimal 8 karakter, tersembunyi): ").strip()
    if len(password) < 8:
        print("Error: Password Admin minimal 8 karakter.")
        sys.exit(1)

    confirm = getpass.getpass("Konfirmasi Password Admin: ").strip()
    if password != confirm:
        print("Error: Konfirmasi password tidak cocok.")
        sys.exit(1)

    with Session(bind=engine) as db:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            print(f"Akun dengan email '{email}' sudah terdaftar (role saat ini: {existing.role}).")
            promote = input("Perbarui akun ini menjadi Admin & reset password? (y/N): ").strip().lower()
            if promote != "y":
                print("Dibatalkan.")
                return
            existing.role = "Admin"
            existing.full_name = full_name
            existing.password_hash = hash_password(password)
            existing.status = "Active"
            db.add(
                ActivityLog(
                    user_id=existing.id,
                    activity_type="ADMIN_PROVISIONED",
                    description=f"Akun {email} dipromosikan/diperbarui sebagai Administrator melalui CLI SOP server.",
                )
            )
            db.commit()
            print(f"SUKSES: Akun '{email}' sekarang aktif sebagai Administrator (bcrypt 12 rounds).")
            return

        new_admin = User(
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
            role="Admin",
            tier="Premium",
            status="Active",
            position="System Administrator",
            country="Indonesia",
            bio="Akun Administrator resmi KICKDIARY (dibuat melalui CLI SOP).",
        )
        db.add(new_admin)
        db.flush()
        db.add(
            ActivityLog(
                user_id=new_admin.id,
                activity_type="ADMIN_PROVISIONED",
                description=f"Akun Administrator baru {email} dibuat melalui CLI SOP server.",
            )
        )
        db.commit()
        print(f"SUKSES: Akun Administrator '{email}' berhasil dibuat (ID #{new_admin.id}, bcrypt 12 rounds).")


if __name__ == "__main__":
    main()
