# ⚽ KICKDIARY 26 — Football Story Studio (v2.0)

> **Platform Web Berbasis AI untuk Mengubah Statistik & Rekam Jejak Sepakbola Menjadi Narasi Perjalanan Karir dan Naskah Video Kreator Siap Produksi**

Proyek Tugas Besar Mata Kuliah **Implementasi dan Pengujian Perangkat Lunak (IPPL B)**  
Disusun oleh: **Nabil Arif Ikhwanul Hakim** (NIM: **11241066**)  
Program Studi: **Informatika**

---

## 🌐 1. Tautan Produksi (Live HTTPS) & Dokumentasi Resmi

| Sumber Daya | Tautan |
| :--- | :--- |
| **Website Live (Frontend Next.js 16)** | https://kickdiary-web.vercel.app |
| **API Live (Backend FastAPI)** | https://kickdiary-api.vercel.app |
| **API Healthcheck** | https://kickdiary-api.vercel.app/api/health |
| **Dokumentasi Interaktif Swagger** | https://kickdiary-api.vercel.app/docs |
| **Dokumen SRS v2.0 (Google Docs)** | [Software Requirements Specification (SRS) - KICKDIARY v2.0](https://docs.google.com/document/d/1lEL_ekl3jnnvL3eKprEz2hchhoi1eb-T5zNfTWjla1c/edit) |
| **Dokumen SDD v2.0 (Google Docs)** | [Software Design Document (SDD) - KICKDIARY v2.0](https://docs.google.com/document/d/14GkHunfRN3PJjQtX4Po5dRPbDLAwPfB8Bw8Z95NGE3A/edit) |
| **Pengujian Black-Box & White-Box (Google Sheets)** | [Pengujian Black-Box & White-Box - KICKDIARY v2.0 (11241066)](https://docs.google.com/spreadsheets/d/1fqdxZkHnG_2GepbIwr8G7bi1HYiqgKeUpD1IW8qA77o/edit) |

---

## 🚀 2. Capaian Fitur Lengkap (29/29 Use Case — 100% Selesai)

Seluruh **27 Use Case SRS awal (`UC-001` s.d. `UC-027`)** telah tuntas 100% ditambah **2 Use Case pengembangan v2.0 (`UC-028` & `UC-029`)**:

- **Autentikasi & Keamanan Akun (`UC-001`–`UC-006`):**
  - Registrasi seluruh domain email valid (`@gmail.com`, `@kuliah.unmul.ac.id`, `@yahoo.com`, dll.) dengan **Verifikasi Email OTP 5 digit** (hash SHA-256, masa berlaku 15 menit, cooldown kirim ulang 60 detik via Gmail SMTP).
  - Login dengan **Account Lockout 5 menit** setelah 3x gagal password (`HTTP 429`), enkripsi `bcrypt` 12 rounds, JWT revocation saat Logout (`revoked_tokens`), dan Reset Password OTP.
  - Profil pengguna dengan **12 Posisi & Player Roles standar FIFA / EA Sports FC** serta unggah foto profil ke **Cloudinary**.
- **Langganan & Pembayaran (`UC-007`–`UC-008`):**
  - 3 Tier Langganan: **Free (`Rp 0` / `$0`)**, **Premium Individu (`Rp 29.000/bln` / `$1.99`)**, dan **Tim Klub & Media (`Rp 99.000/bln` / `$6.99`)**.
  - **Embedded Midtrans Snap Sandbox** (QRIS, Virtual Account BCA/BNI/BRI, Visa/Mastercard) dengan verifikasi webhook **SHA-512**, masa aktif 30 hari, anti-downgrade, auto-expire, dan notifikasi email otomatis.
- **Mode 1 Real Player & Studio Klub (`UC-009`–`UC-013`, `UC-029`):**
  - Pencarian pemain & klub global live melalui **Transfermarkt API** (identitas, harga pasar, **klub historis akurat per musim** via `/transfers`, statistik utama) + **API-Football v3** (statistik taktis mendalam per posisi: Rating, Key Passes, Tackles, Interceptions, Shots On, Dribbles, Saves Kiper) + fallback **TheSportsDB**.
  - Tabel statistik adaptif per posisi, auto-refresh cache Neon **TTL 3 hari**, tombol **Perbarui Statistik** in-place (cooldown 10 menit + deteksi perubahan data), tambah statistik manual **anti-typo + auto-satuan**, **Football Diary**, **Ulasan 1 Laga Pemain Pro / Match Spotlight (`UC-029`)** dengan opsi Kandang/Tandang, dan **Studio Klub + Club Story** (eksklusif Tier Tim dengan tabel `club_matches` terisolasi).
- **Mode 2 Custom Player (`UC-014`–`UC-021`):**
  - CRUD data pertandingan amatir dengan validasi anti-melawan tim sendiri, kapitalisasi nama klub, `goals + assists <= score_team`, validasi relevansi & bahasa momen pertandingan, serta CRUD metrik kustom anti-typo (`soft-delete`).
  - Generate **Match Story** dan **Season Review** (Premium/Tim) dengan dukungan penuh bilingual **Indonesia (24 jam)** & **English (12 jam AM/PM)**.
- **Story Vault, Naskah Video Kreator, PDF & Share (`UC-022`–`UC-025`, `UC-028`):**
  - Histori kronologis + filter, hapus story, ekspor **PDF A4** (Cloudinary), share link unik wajib login (`?shared_story={id}`), dan **Studio Naskah Video Kreator (`UC-028`)** yang mengonversi narasi menjadi storyboard 5 adegan terstruktur lengkap dengan timestamp detik otomatis serta ekspor **`.TXT`** dan **`.JSON`** (Free maks 3x, Premium/Tim tanpa batas).
- **Admin Monitoring Read-Only (`UC-026`–`UC-027`):**
  - Manajemen daftar user, log aktivitas sistem (format Title Case), dan endpoint diagnostik AI khusus Admin.

---

## 🏗️ 3. Arsitektur & Teknologi

| Lapisan | Teknologi |
| :--- | :--- |
| **Frontend** | Next.js 16 (App Router, React, TypeScript, Tailwind CSS) — di-deploy di **Vercel** |
| **Backend** | FastAPI (Python 3.12, SQLAlchemy ORM, Pydantic v2) — di-deploy di **Vercel Python Serverless** (`api/index.py`) |
| **Database** | **Neon PostgreSQL 18.7 Serverless** (`psycopg3` + SSL/TLS) — 12 kelompok data (`D1`–`D12`) |
| **AI Narrative Engine** | Google Gemini API (utama) → **OpenRouter Free Chain** (`gemma-4-31b-it:free` → `gemma-4-26b-a4b-it:free` → `openrouter/free`) → Smart Fallback |
| **Data Sepakbola** | Transfermarkt API (`transfermarkt-api.fly.dev`), API-Football v3, & TheSportsDB |
| **Payment & Storage** | Midtrans Sandbox Embedded Snap, Cloudinary Cloud Storage, & Gmail SMTP (fallback Resend) |

---

## ✅ 4. Hasil Pengujian & Audit Keamanan

- **Automated Test Suite (`pytest tests -q`):** **98 / 98 PASSED (100%)** mencakup seluruh 29 Use Case (Happy/Bad/Blocker), Edge Cases (BVA, OWASP, IDOR, Anti-Typo, Rate-Limit Cooldown), dan Enkripsi DB (`$2b$12$`).
- **Frontend Production Build (`npm run build`):** **0 error TypeScript & Next.js**.
- **Security Hardening:** CORS whitelist, HTTP Security Headers (`nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`), Midtrans SHA-512 webhook verification, JWT server-side revocation, dan proteksi RBAC Admin-only pada `/api/stories/ai-status`.

---

## 💻 5. Menjalankan Secara Lokal

### Backend (FastAPI)
```bash
python -m venv .venv
.venv\Scripts\activate      # Windows (atau: source .venv/bin/activate di Linux/macOS)
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```

### Menjalankan Automated Tests
```bash
pytest tests -q
```

### Catatan Docker (Opsional Self-Hosting VPS)
Produksi saat ini berjalan *serverless* di **Vercel + Neon PostgreSQL** sehingga tidak membutuhkan container Docker aktif. Namun `Dockerfile` (Python 3.12) dan `docker-compose.yml` tetap dipertahankan sebagai opsi *self-hosting* portabel apabila aplikasi ingin dijalankan di VPS Linux mandiri.
