# Ringkasan Proyek & Konteks Handoff — KICKDIARY 26

Dokumen ini berisi ringkasan ringkas (*compact context*) seluruh progres, arsitektur, fitur, pengujian, dan topik terakhir proyek **KICKDIARY 26 - Athletic Career OS** (Mata Kuliah IPPL B — Nabil Arif Ikhwanul Hakim, NIM `11241066`) untuk dilanjutkan di percakapan baru.

---

## 1. Arsitektur & Stack Teknis
- **Direktori Proyek:** `D:\KICKDIARY IPPL`
- **Backend:** Python 3.14 + FastAPI + SQLAlchemy (`D:\KICKDIARY IPPL\main.py`, `app/routers/`, `app/services/`)
- **Frontend:** Next.js 16.4.6 (Turbopack) + React + Tailwind CSS (`D:\KICKDIARY IPPL\frontend`, tema visual FIFA 17 Multi-Tab View: `Home`, `Play`, `Story Vault`, `Profile`, `Admin`)
- **Database Utama:** **Neon Cloud PostgreSQL 18.7** (sesuai SDD Bab III; driver `psycopg[binary]` & `psycopg2-binary`, 13 tabel aktif, `pool_pre_ping=True`)
- **Layanan Eksternal Aktif (`.env`):**
  - **Email:** Gmail SMTP (`smtp.gmail.com:587`) prioritas utama via `app/services/email_service.py` (fallback Resend API).
  - **Payment Gateway:** Midtrans Sandbox Snap Embedded (QRIS, GoPay, Virtual Account BCA/BNI/BRI, Visa/Mastercard) + verifikasi `signature_key` SHA-512.
  - **Narrative Engine:** Google Gemini API + fallback engine & hybrid domain validator.

---

## 2. Status Fungsional (27/27 Use Case — 100% Selesai)
- **Autentikasi, Profil & Langganan (`UC-001`–`UC-008`):**
  - Daftar (`@gmail.com`), Login (+ proteksi **3x salah password = kunci 5 menit** `HTTP 429`), Logout (*server-side token revocation*), Reset Password via OTP 5 digit live ke Gmail (hash SHA-256).
  - Lihat & Edit Profil (mode read-only vs edit ala Instagram, foto maks 2MB, **12 posisi resmi FIFA / EA Sports FC** + **Player Roles FC IQ** + opsi kustom validasi Hybrid).
  - Upgrade Langganan (**Free / Premium / Tim**, masa aktif 30 hari, anti-downgrade, notifikasi & rekomendasi perpanjangan via Gmail + banner web) & Pembayaran **Midtrans Snap Embedded** langsung di dalam modal web + email struk pembayaran sukses (`NFR-010`).
- **Pemain Profesional & Studio Klub (`UC-009`–`UC-013`):**
  - Pencarian Pemain Profesional (**32 pemain populer dunia & Timnas Indonesia** + tambah manual dengan dropdown 12 posisi), Profil Lengkap & Filter Musim, Input Statistik Tambahan Inline, Generate **Football Diary**.
  - **Studio Klub (`Club Story`)** eksklusif Paket Tim dengan tabel **`club_matches`** terisolasi penuh dari Karir Amatir.
- **Karir Amatir & Story Vault (`UC-014`–`UC-025`):**
  - Catat, Lihat/Filter (nama lawan + **Filter Bulan**), Edit (tidak menghapus story lama sesuai `UC-016`), dan Hapus Pertandingan (ikut menghapus Match Story terkait sesuai `UC-017`).
  - Posisi utama terkunci (*read-only*) mengikuti profil + dropdown opsional **Perubahan Posisi**.
  - Validasi aturan sepakbola ketat: `goals <= score_home`, `assists <= score_home`, dan **`goals + assists <= score_home`**.
  - Metrik Kustom (`UC-018`–`UC-019`): Dropdown 14 katalog resmi + opsi kustom dengan **Validasi Hybrid 3 tahap** (kamus lokal → in-memory cache → verifikasi otomatis Gemini).
  - Generate **Match Story** & **Season Review**, **Story Vault** (lihat, filter, hapus), **Ekspor PDF A4**, dan **Share Link (`/?shared_story={id}`)** dengan gerbang wajib login (`FR-020`), auto-open modal, dan log akses `VIEW_SHARED_STORY` (`NFR-015`).
- **Panel Monitoring Admin (`UC-026`–`UC-027`):**
  - Daftar User & Log Aktivitas (*read-only*, format Title Case tanpa garis bawah, RBAC `get_current_admin`).
  - **SOP Provisioning Admin (`NFR-003` & `NFR-004`):** Tanpa password hardcoded di `main.py`; pembuatan akun Admin dilakukan server-side via CLI `scripts/create_admin.py` (input `getpass`, enkripsi `bcrypt 12 rounds`, tercatat di `activity_logs` sebagai `ADMIN_PROVISIONED`).

---

## 3. Keamanan, Kualitas & Dokumentasi
- **Hardening Keamanan (`NFR-003`):** CORS Whitelist (`ALLOWED_ORIGINS` di `.env`), HTTP Security Headers (`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`), `SECRET_KEY` 64-karakter acak di `.env`, verifikasi `signature_key` SHA-512 Midtrans.
- **Bilingual (`NFR-014`):** Mode `ID` / `EN` konsisten termasuk singkatan Career Card (`LAG/MNG/GOL/MNT` ↔ `MAT/WIN/GLS/MIN`) dan bio default.
- **Zero Internal Jargon:** Tidak menampilkan kata `"AI"`, `"UC-XXX"`, `"Match Router"`, `"Cache"` di UI pengguna.
- **Hasil Pengujian:**
  - **Pytest (White-Box & API Functional):** **82 passed** (`D:\KICKDIARY IPPL\tests`).
  - **Frontend Build (`npm run build` & `npx tsc --noEmit`):** **0 errors**.
- **Dokumen Resmi di Proyek:**
  - `SRS_11241066_IPPL B.pdf` & `_SDD_11241066_IPPL B.pdf`
  - `Catatan_Penambahan_SRS_dan_SDD_Tier_Tim_Klub.docx` (terdokumentasi lengkap hingga Bab 6.12).

---

## 4. Topik Terakhir (Untuk Dilanjutkan di Percakapan Baru)
Pembahasan terakhir adalah mengenai **Evaluasi Tampilan UI/UX KICKDIARY** berdasarkan **4 PDF Materi IMK** yang sudah disalin ke `D:\IMK\` (Evaluasi Heuristik Jakob Nielsen, Faktor Manusia, Prinsip Usability, dan Teknik Evaluasi):
- `D:\IMK\Materi_IMK_1.pdf`
- `D:\IMK\Materi_IMK_2.pdf`
- `D:\IMK\Materi_IMK_3.pdf`
- `D:\IMK\Materi_IMK_4.pdf`

**Riwayat Evaluasi UI Sebelumnya (Sebelum → Sesudah Perbaikan ke Next.js):**
- Awalnya hasil desain Google Stitch memiliki beberapa temuan **Severity 2–3** pada 10 Prinsip Heuristik Nielsen (misal: bug shortcut `Tab` & `Esc` di form, efek hover kuning terang di panel form, pemakaian `alert()`, belum ada konfirmasi Logout/Hapus, fitur fiktif seperti `89 PAC/DRI` & `Turnamen`, belum ada toggle `ID|EN`, belum ada Panduan Singkat `?`).
- Seluruh perbaikan heuristik tersebut kini **sudah diterapkan** pada frontend Next.js (`D:\KICKDIARY IPPL\frontend`).

**Rencana Lanjutan di Percakapan Baru:** Melakukan evaluasi ulang / menyusun laporan **Evaluasi Heuristik (10 Prinsip Nielsen)**, **Faktor Manusia**, **Prinsip Usability**, dan/atau **SUS** terhadap tampilan UI KICKDIARY versi final saat ini dengan mengacu langsung ke 4 PDF materi IMK di atas.

---

## 5. Catatan Audit Ketat SRS/SDD (Poin A & B Tersimpan)
- **Poin A (Belum Penuh / Batasan Eksternal):**
  1. **Scraping Statistik Per Musim (`UC-009` & `UC-010`) — *(TERSELESAIKAN via Transfermarkt API, Bab 6.17)*:** Prioritas 1 kini menggunakan **Transfermarkt API** (`transfermarkt-api.fly.dev`) yang terbukti live mengambil biodata, *market value*, dan statistik nyata per musim (penampilan, gol, assist, menit — mis. *Frenkie de Jong* 14 musim tersimpan di Neon) + fallback TheSportsDB & foto. Hanya xG/xA FBRef yang tidak tersedia otomatis karena Cloudflare `403` (tersedia di 32 pemain seeded + input manual `UC-011`).
  2. **HTTPS/SSL & Deployment Publik (`NFR-003`):** Masih berjalan di `http://localhost` (menunggu tahap hosting).
  3. **Midtrans Sandbox (`UC-008`):** Disepakati & didokumentasikan (Bab 6.14 DOCX) cukup menggunakan Midtrans Sandbox untuk tahap proyek ini.
- **Poin B (Berjalan / Parsial — Perlu Uji Lanjutan):**
  1. **Cloudinary Cloud Storage:** Upload PDF sudah terbukti live; upload foto profil (`kickdiary/profiles`) & HTML share (`kickdiary/shares`) sudah terpasang di kode dan siap diuji langsung dari UI browser.
  2. **Data Klub (`UC-013`) — *(TERSELESAIKAN via Transfermarkt API, Bab 6.18)*:** 5 klub seeded + pencarian klub global live via Transfermarkt API (`/clubs/search` + `/clubs/{id}/profile`) yang otomatis tersimpan ke `clubs_cache` Neon + input manual + tabel `club_matches` terisolasi.
  3. **Bilingual `ID/EN` (`NFR-014`):** UI sudah bilingual; beberapa pesan error validasi API dari backend masih berbahasa Indonesia.

---

## 6. Perintah Penting
- **Jalankan Backend:** `cd "D:\KICKDIARY IPPL"; .\.venv\Scripts\uvicorn.exe main:app --host 127.0.0.1 --port 8000 --reload`
- **Jalankan Frontend:** `cd "D:\KICKDIARY IPPL\frontend"; npm run dev`
- **Buat Akun Admin (SOP CLI):** `cd "D:\KICKDIARY IPPL"; .\.venv\Scripts\python.exe scripts\create_admin.py`
- **Penguatan Auth Registrasi (SOP OWASP — Section 6.16):** Validasi email dibuka untuk semua domain valid (termasuk `@kuliah.unmul.ac.id`, `@gmail.com`, dll.) + Verifikasi Email OTP 5 digit saat registrasi (`users.is_verified`, tabel `email_verification_tokens`, `POST /api/auth/verify-email`, `POST /api/auth/resend-verification-otp`, penolakan login `HTTP 403` sebelum verifikasi).
- **Jalankan Unit Test:** `.\.venv\Scripts\pytest.exe "D:\KICKDIARY IPPL\tests" -v`
