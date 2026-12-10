# ⚽ KICKDIARY 26 - Athletic Career OS
> **Platform Web untuk Mengubah Rekam Jejak & Statistik Sepakbola Menjadi Narasi Perjalanan Karir**

Proyek Tugas Besar Mata Kuliah **Implementasi dan Pengujian Perangkat Lunak (IPPL B)**  
Disusun oleh: **Nabil Arif Ikhwanul Hakim** (NIM: **11241066**)  
Program Studi: **Informatika**

---

## 📌 1. Ringkasan Eksekutif & Capaian Milestone

Berdasarkan ketentuan proyek, aplikasi dituntut untuk menyelesaikan minimal 30%–50% dari total fitur esensial secara utuh (*End-to-End Vertical Slice*).

Dokumen *Software Requirements Specification* (`SRS_11241066_IPPL B.pdf`) mendefinisikan total **27 Use Case (`UC-001` s.d. `UC-027`)**, **23 Functional Requirements (`FR-001` s.d. `FR-023`)**, dan **15 Non-Functional Requirements (`NFR-001` s.d. `NFR-015`)**. Saat ini, **KICKDIARY** telah menuntaskan **17 Use Case Inti (63,0% Capaian Progres)** yang mencakup **Modul Autentikasi & Profil**, **Modul Mode 2 Custom Player (Match Log & Metrik Kustom)**, serta **Modul Story, Season Review, Ekspor PDF, dan Share Story**:

| Modul Sistem | ID Use Case | Nama Fitur (Sesuai SRS) | Korelasi FR & NFR | Relasi Use Case Diagram | Status Implementasi | Status Uji (`pytest`) |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| **1. Autentikasi & Manajemen Akun** | `UC-001` | Mendaftarkan Akun | `FR-001`, `NFR-003`, `NFR-005`, `NFR-013` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-002` | Login | `FR-002`, `NFR-003`, `NFR-005`, `NFR-013` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-003` | Logout | `FR-003`, `NFR-003`, `NFR-013` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-005` | Melihat Data Profil | `FR-005`, `NFR-011` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-006` | Mengubah Data Profil | `FR-005`, `NFR-005`, `NFR-013` | `<<include>> UC-005` | ✅ Selesai | 3/3 Case (`PASSED`) |
| **2. Mode 2 Custom Player** | `UC-014` | Menambahkan Data Pertandingan | `FR-013`, `FR-014`, `NFR-005` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-015` | Melihat Daftar Data Pertandingan | `FR-013`, `NFR-011` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-016` | Mengubah Data Pertandingan | `FR-013`, `NFR-005`, `NFR-013` | `<<include>> UC-015` | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-017` | Menghapus Data Pertandingan | `FR-013`, `NFR-013` | `<<include>> UC-015` | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-018` | Menambahkan Metrik Kustom | `FR-014`, `NFR-005` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-019` | Menghapus Metrik Kustom | `FR-021` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| **3. Story, Histori, Output & Sharing** | `UC-020` | Generate Match Story | `FR-015`, `FR-017`, `NFR-002`, `NFR-007`, `NFR-009`, `NFR-013`, `NFR-014` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-021` | Generate Season Review | `FR-016`, `FR-017`, `NFR-002`, `NFR-007`, `NFR-009`, `NFR-013`, `NFR-014` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-022` | Melihat Histori Story | `FR-017`, `NFR-011` | Mandiri | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-023` | Menghapus Story | `FR-018` | `<<include>> UC-022` | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-024` | Mengekspor Diary ke PDF | `FR-019`, `NFR-013` | `<<extend>> UC-022` | ✅ Selesai | 3/3 Case (`PASSED`) |
| | `UC-025` | Membagikan Story | `FR-020`, `NFR-013`, `NFR-015` | `<<extend>> UC-022` | ✅ Selesai | 3/3 Case (`PASSED`) |

---

## 🔍 2. Audit Kesesuaian dengan Dokumen SRS & SDD

Seluruh fitur yang telah diimplementasikan telah diverifikasi terhadap **Use Case Diagram (SRS Bab 4.1)**, **Use Case Description (SRS Bab 4.2–4.26)**, **Functional Requirements (SRS Bab 4)**, dan **Non-Functional Requirements (SRS Bab 5)**:

### A. Kesesuaian Use Case Description (*Normal Flow*, *Alternate Flow*, & *Exceptional Flow*)

1. **`UC-001` Mendaftarkan Akun (`POST /api/auth/register`)**
   * **Normal Flow**: Pengguna mengisi nama lengkap, email, password ($\ge 8$ karakter), posisi bermain, dan negara $\rightarrow$ divalidasi oleh skema Pydantic `UserRegister` $\rightarrow$ password di-hash dengan `bcrypt` 12 rounds $\rightarrow$ disimpan ke tabel `users` & dicatat di `activity_logs` $\rightarrow$ diarahkan ke tab Login.
   * **Exceptional Flow 2.1a & 4.1a**: Format email tidak valid atau password $< 8$ karakter ditolak (`422 Unprocessable Entity`); email yang sudah terdaftar ditolak (`400 Bad Request`) dengan pesan `"Email sudah digunakan, silakan login."`.

2. **`UC-002` Login (`POST /api/auth/login`)**
   * **Normal Flow**: Validasi email & password terhadap `password_hash` di database $\rightarrow$ mengidentifikasi peran (`User`/`Admin`) $\rightarrow$ menerbitkan token sesi `JWT` (`HS256`) $\rightarrow$ mengarahkan pengguna ke Dashboard.
   * **Exceptional Flow 4.1a & 4.1b**: Email tidak terdaftar mengembalikan `401` `"Email tidak ditemukan."`; password salah mengembalikan `401` `"Email atau password salah."`.

3. **`UC-003` Logout (`POST /api/auth/logout`)**
   * **Normal Flow & Alternate Flow 3.1a**: Saat menekan tombol Logout, muncul dialog konfirmasi. Jika dibatalkan, pengguna tetap di halaman aktif. Jika dikonfirmasi, sesi dihapus, log `LOGOUT` dicatat di server, dan pengguna kembali ke halaman login.
   * **Exceptional Flow 4.1a**: Apabila terjadi kendala jaringan ke server saat logout, aplikasi tetap membersihkan token lokal (`localStorage`) dan memaksa redirect ke halaman login.

4. **`UC-005` Melihat Data Profil (`GET /api/auth/profile`) & `UC-006` Mengubah Data Profil (`PUT /api/auth/profile`)**
   * **Relasi Use Case Diagram (`<<include>>`)**: Membuka tab Profil otomatis menjalankan `UC-005` untuk mengambil dan menampilkan nama, foto/avatar, posisi bermain, negara, dan bio.
   * **Alternate Flow `UC-005` 3.1a**: Jika pengguna belum mengunggah foto profil, sistem menampilkan avatar default berupa inisial nama pengguna.
   * **Alternate Flow `UC-006` 5.1a & Exceptional Flow 7.1a**: Pengguna dapat memperbarui foto profil maupun biodata. Jika ukuran file foto melebihi **2MB**, sistem baik di sisi client maupun server menolak dan menampilkan pesan `"Ukuran foto maksimal 2MB"`.

5. **`UC-014` Menambahkan Data Pertandingan (`POST /api/matches`)**
   * **Normal Flow & Alternate Flow 3.1a**: Menyimpan tanggal laga, nama tim, lawan, skor kandang/tandang, posisi, menit bermain, gol, assist, kartu kuning/merah, momen berkesan, serta nilai metrik kustom dinamis. Jika metrik kustom tidak diisi, data pertandingan tetap tersimpan aman.
   * **Exceptional Flow 5.1a & 5.1b**: Validasi ketat terhadap tanggal wajib isi dan angka statistik (skor/gol/assist tidak boleh negatif, menit bermain `1–120`).

6. **`UC-015` Melihat Daftar Data Pertandingan (`GET /api/matches`)**
   * **Normal Flow & Alternate Flow 4.1a**: Menampilkan daftar pertandingan secara kronologis terbaru dan mendukung filter berdasarkan **periode (bulan/tanggal)** maupun **nama lawan**.
   * **Exceptional Flow 2.1a**: Jika pengguna belum memiliki data pertandingan, tabel menampilkan pesan `"Belum ada data pertandingan, silakan input terlebih dahulu."`.

7. **`UC-016` Mengubah Data Pertandingan (`PUT /api/matches/{match_id}`)**
   * **Relasi Use Case Diagram (`<<include>> UC-015`)**: Pengguna memilih tombol **UBAH** dari daftar pertandingan (`UC-015`), form terisi otomatis dengan data pertandingan beserta nilai metrik kustomnya, dan pengguna dapat menyimpan perubahan atau menekan **BATAL** (*Alternate Flow 5.1a*).

8. **`UC-017` Menghapus Data Pertandingan (`DELETE /api/matches/{match_id}`)**
   * **Relasi Use Case Diagram (`<<include>> UC-015`) & Normal Flow Langkah 7**: Setelah konfirmasi penghapusan, sistem menghapus data pertandingan **beserta seluruh *Match Story* yang terkait** dari database secara otomatis (*cascade*).

9. **`UC-018` Menambahkan Metrik Kustom (`POST /api/metrics`) & `UC-019` Menghapus Metrik Kustom (`DELETE /api/metrics/{metric_id}`)**
   * **Normal Flow & `FR-014`**: Metrik kustom yang ditambahkan (nama & satuan) langsung muncul sebagai field input tambahan pada form pencatatan pertandingan.
   * **Exceptional Flow `UC-018` 7.1a**: Menolak nama metrik kustom yang duplikat (`400 Bad Request` `"Nama metrik sudah digunakan."`).
   * **Kepatuhan `FR-021` pada `UC-019`**: Menghapus metrik kustom menggunakan mekanisme *soft-deactivation* (`is_active = 0`) sehingga metrik tersebut tidak muncul lagi di form pertandingan baru, **namun nilai metrik pada riwayat pertandingan lama tetap utuh dan aman**.

10. **`UC-020` Generate Match Story (`POST /api/stories/generate`)**
    * **Normal Flow & Alternate Flow 3.1a**: Pengguna memilih pertandingan, gaya narasi (`Dramatis`, `Formal`, `Santai`), dan bahasa (`Indonesia`, `English`). Sistem menampilkan modal indikator loading (`NFR-009`), mengirim data ke **Google Gemini REST API** dengan batas waktu 60 detik (`NFR-002`), **menyimpan hasil narasi ke tabel `stories` terlebih dahulu sebelum ditampilkan ke pengguna (`NFR-007`)**, lalu membuka pembaca cerita.
    * **Exceptional Flow 6.1a**: Jika koneksi ke LLM API gagal atau melewati batas waktu (*timeout*), sistem mengembalikan status `503 Service Unavailable` dengan pesan `"Gagal generate story, silakan coba lagi"`.

11. **`UC-021` Generate Season Review (`POST /api/stories/season-review`)**
    * **Normal Flow & Alternate Flow 3.1a**: Pengguna memilih rentang tanggal mulai dan selesai musim kompetisi. Sistem mengagregasi seluruh statistik pertandingan pada periode tersebut dan mengirimkannya ke LLM API untuk dirangkum menjadi artikel *Season Review*.
    * **Exceptional Flow 5.1a & 6.1a**: Jika tidak ada pertandingan pada rentang tanggal yang dipilih, sistem menolak dengan `400 Bad Request` `"Tidak ada data pertandingan di periode yang dipilih"`. Jika LLM API gagal/timeout, sistem mengembalikan `503` `"Gagal generate season review, silakan coba lagi"`.

12. **`UC-022` Melihat Histori Story (`GET /api/stories`) & `UC-023` Menghapus Story (`DELETE /api/stories/{story_id}`)**
    * **Normal Flow & Alternate Flow `UC-022` 4.1a**: Menampilkan seluruh koleksi cerita secara kronologis dan mendukung filter berdasarkan jenis cerita (`SEMUA`, `MATCH STORY`, `SEASON REVIEW`). Jika belum ada cerita, menampilkan `"Belum ada story yang di-generate."` (*Exceptional Flow 2.1a*).
    * **Relasi `UC-023` (`<<include>> UC-022`)**: Menghapus story yang dipilih dari histori setelah konfirmasi tanpa menghapus data pertandingan aslinya.

13. **`UC-024` Mengekspor Diary ke PDF (`GET /api/stories/{story_id}/export-pdf`)**
    * **Relasi (`<<extend>> UC-022`) & Alternate Flow 5.1a**: Menghasilkan dokumen cetak A4 terformat profesional. Sistem secara otomatis membedakan tata letak (*layout*) antara laporan **Match Story** (kotak ringkasan skor & statistik laga berwarna emas) dan laporan evaluasi **Season Review** (kotak rangkuman eksekutif musim berwarna hijau zamrud).

14. **`UC-025` Membagikan Story (`POST /api/stories/{story_id}/share` & `GET /api/stories/public/{story_id}`)**
    * **Relasi (`<<extend>> UC-022`) & Alternate Flow 5.1a, 5.1b, 5.1c**: Menghasilkan tautan unik story, menyediakan tombol **Salin Link** (otomatis menyalin ke *clipboard*) serta tombol bagikan langsung ke **WhatsApp, X/Twitter, dan Telegram**, mencatat akses penerima tautan ke dalam `activity_logs` (`NFR-015`), dan mendukung pengalihan login (`/?shared_story={id}`) bagi penerima tautan untuk membuka cerita di dalam aplikasi.

---

### B. Ringkasan Kepatuhan Non-Functional Requirements (SRS Bab 5)

| Kode NFR | Parameter | Spesifikasi Kebutuhan SRS | Implementasi pada KICKDIARY |
| :--- | :--- | :--- | :--- |
| **`NFR-002`** | Performance | Proses generate story harus selesai dalam waktu $< 60$ detik. | Konfigurasi `timeout=60` detik pada pemanggilan HTTP ke Gemini REST API di `app/services/ai_story_service.py`. |
| **`NFR-003`** | Security | Enkripsi password `bcrypt` minimal 12 rounds, penghapusan sesi saat logout, dan *session timeout* otomatis 60 menit. | `bcrypt.gensalt(rounds=12)` di `app/security.py`, `ACCESS_TOKEN_EXPIRE_MINUTES = 60` di `app/config.py`, dan pencatatan/pembersihan sesi saat logout. |
| **`NFR-004`** | Security | Menerapkan *Role-Based Access Control* (`RBAC`) antara `User` dan `Admin`. | Kolom `role` pada tabel `users` serta penyematan klaim `"role"` di dalam payload token JWT. |
| **`NFR-005`** | Security | Validasi setiap input pengguna dan menampilkan pesan kesalahan informatif tanpa mengekspos detail teknis sistem. | Skema validasi ketat menggunakan `Pydantic` di `app/schemas.py` dan *HTTPException* terstruktur di seluruh router. |
| **`NFR-007`** | Reliability | Menyimpan hasil generate story ke database **sebelum** ditampilkan ke user. | `db.add(story)` dan `db.commit()` dieksekusi terlebih dahulu di `app/routers/story_router.py` sebelum objek `story` dikembalikan ke frontend. |
| **`NFR-009`** | Usability | Menampilkan indikator loading selama proses generate story berlangsung. | Modal animasi `#modal-ai-loading` (*"MENYUSUN CERITA"*) aktif selama proses pembuatan narasi berlangsung. |
| **`NFR-011`** | Usability | Antarmuka web responsif untuk berbagai ukuran layar desktop dan mobile pada browser modern. | Desain *Responsive Bento Grid* berbasis Tailwind CSS di `app/static/index.html`. |
| **`NFR-013`** | Maintainability | Mencatat seluruh aktivitas penting ke dalam log (`REGISTER`, `LOGIN`, `LOGOUT`, `GENERATE_STORY`, `EXPORT_STORY_PDF`, dll.). | Setiap aksi disimpan secara kronologis ke tabel `activity_logs` (`Model ActivityLog`). |
| **`NFR-014`** | Quality | Output narasi sesuai dengan gaya narasi (`Dramatis`/`Formal`/`Santai`) dan bahasa (`Indonesia`/`English`). | Konstruksi *system prompt* dinamis dengan instruksi gaya bahasa, variasi sudut pandang jurnalistik, dan bahasa target di `app/services/ai_story_service.py`. |
| **`NFR-015`** | Availability | Mencatat akses penerima link share story ke dalam log aktivitas sistem. | Endpoint `GET /api/stories/public/{story_id}` otomatis mencatat log `VIEW_SHARED_STORY` ke tabel `activity_logs`. |

---

## 📂 3. Struktur File Kode Python (`.py`) & Fungsinya

```text
KICKDIARY IPPL/
├── main.py                      # Pintu masuk utama server FastAPI, konfigurasi CORS, static files, & registrasi router
├── app/
│   ├── __init__.py              # Penanda package modul utama aplikasi
│   ├── config.py                # Pengaturan konfigurasi environment (.env), SECRET_KEY, durasi JWT (60 menit), & GEMINI_API_KEY
│   ├── database.py              # Konfigurasi koneksi SQLAlchemy ORM ke database (SQLite lokal kickdiary.db / siap PostgreSQL)
│   ├── init_db.py               # Skrip inisialisasi pembuatan seluruh tabel database secara otomatis
│   ├── models.py                # Definisi 6 tabel database ORM: User, CustomMetric, Match, MatchMetricValue, Story, ActivityLog
│   ├── schemas.py               # Skema validasi input & serialisasi output JSON berbasis Pydantic (NFR-005)
│   ├── security.py              # Modul keamanan: hashing password Bcrypt 12 rounds & pembuatan/verifikasi token JWT (NFR-003)
│   ├── routers/
│   │   ├── __init__.py          # Penanda package modul router API
│   │   ├── auth_router.py       # Endpoint Autentikasi & Profil: UC-001, UC-002, UC-003, UC-005, UC-006
│   │   ├── match_router.py      # Endpoint Pertandingan & Metrik Kustom: UC-014, UC-015, UC-016, UC-017, UC-018, UC-019
│   │   └── story_router.py      # Endpoint Story, Season Review, PDF, & Share: UC-020, UC-021, UC-022, UC-023, UC-024, UC-025
│   ├── services/
│   │   ├── __init__.py          # Penanda package modul layanan eksternal
│   │   └── ai_story_service.py  # Integrasi Google Gemini REST API (timeout 60s sesuai NFR-002) & perangkai prompt narasi
│   └── static/
│       └── index.html           # Antarmuka pengguna (SPA) responsif
└── tests/
    ├── __init__.py              # Penanda package modul pengujian otomatis
    ├── conftest.py              # Konfigurasi fixture Pytest & isolasi database pengujian (test_kickdiary.db)
    ├── test_auth.py             # 16 Test Case otomatis untuk UC-001, UC-002, UC-003, UC-005, UC-006, & NFR-003/NFR-005
    └── test_matches_story.py    # 36 Test Case otomatis untuk UC-014 s.d. UC-025 (Happy Ending, Bad Ending, Blocker)
```

---

## 🧪 4. Laporan Pengujian Otomatis (52 Test Case — 100% PASSED)

Setiap fitur dari **17 Use Case** diuji secara menyeluruh menggunakan **3 skenario uji per fitur** (*Happy Ending*, *Bad Ending*, dan *Blocker*) ditambah uji khusus enkripsi `bcrypt`, menghasilkan total **52 Test Case otomatis**:

```text
============================= test session starts =============================
platform win32 -- Python 3.14.8, pytest-9.1.1, pluggy-1.7.0
rootdir: D:\KICKDIARY IPPL
configfile: pytest.ini
collected 52 items

tests/test_auth.py::test_uc001_case1_register_happy_ending PASSED                                        [  1%]
tests/test_auth.py::test_uc001_case2_register_bad_ending_duplicate_email PASSED                          [  3%]
tests/test_auth.py::test_uc001_case3_register_blocker_short_password_and_invalid_email PASSED            [  5%]
tests/test_auth.py::test_uc002_case1_login_happy_ending PASSED                                           [  7%]
tests/test_auth.py::test_uc002_case2_login_bad_ending_wrong_password PASSED                              [  9%]
tests/test_auth.py::test_uc002_case3_login_blocker_missing_fields PASSED                                 [ 11%]
tests/test_auth.py::test_uc003_case1_logout_happy_ending PASSED                                          [ 13%]
tests/test_auth.py::test_uc003_case2_logout_bad_ending_corrupted_token PASSED                            [ 15%]
tests/test_auth.py::test_uc003_case3_logout_blocker_no_token PASSED                                      [ 17%]
tests/test_auth.py::test_uc005_case1_view_profile_happy_ending PASSED                                    [ 19%]
tests/test_auth.py::test_uc005_case2_view_profile_bad_ending_invalid_token PASSED                        [ 21%]
tests/test_auth.py::test_uc005_case3_view_profile_blocker_unauthenticated PASSED                         [ 23%]
tests/test_auth.py::test_uc006_case1_update_profile_happy_ending PASSED                                  [ 25%]
tests/test_auth.py::test_uc006_case2_update_profile_bad_ending_invalid_payload_type PASSED               [ 26%]
tests/test_auth.py::test_uc006_case3_update_profile_blocker_unauthenticated PASSED                       [ 28%]
tests/test_auth.py::test_nfr_005_bcrypt_encryption PASSED                                                [ 30%]
tests/test_matches_story.py::test_uc014_case1_add_match_happy_ending PASSED                              [ 32%]
tests/test_matches_story.py::test_uc014_case2_add_match_bad_ending_invalid_stats PASSED                  [ 34%]
tests/test_matches_story.py::test_uc014_case3_add_match_blocker_unauthenticated PASSED                   [ 36%]
tests/test_matches_story.py::test_uc015_case1_get_matches_and_filters_happy_ending PASSED                [ 38%]
tests/test_matches_story.py::test_uc015_case2_get_matches_bad_ending_no_matching_filter PASSED           [ 40%]
tests/test_matches_story.py::test_uc015_case3_get_matches_blocker_user_isolation PASSED                  [ 42%]
tests/test_matches_story.py::test_uc016_case1_update_match_happy_ending PASSED                           [ 44%]
tests/test_matches_story.py::test_uc016_case2_update_match_bad_ending_not_found PASSED                   [ 46%]
tests/test_matches_story.py::test_uc016_case3_update_match_blocker_other_user_match PASSED               [ 48%]
tests/test_matches_story.py::test_uc017_case1_delete_match_and_related_story_happy_ending PASSED         [ 50%]
tests/test_matches_story.py::test_uc017_case2_delete_match_bad_ending_not_found PASSED                   [ 51%]
tests/test_matches_story.py::test_uc017_case3_delete_match_blocker_other_user_match PASSED               [ 53%]
tests/test_matches_story.py::test_uc018_case1_add_custom_metric_happy_ending PASSED                      [ 55%]
tests/test_matches_story.py::test_uc018_case2_add_custom_metric_bad_ending_duplicate PASSED              [ 57%]
tests/test_matches_story.py::test_uc018_case3_add_custom_metric_blocker_short_name_or_no_auth PASSED     [ 59%]
tests/test_matches_story.py::test_uc019_case1_delete_custom_metric_happy_ending_preserves_history PASSED [ 61%]
tests/test_matches_story.py::test_uc019_case2_delete_custom_metric_bad_ending_not_found PASSED           [ 63%]
tests/test_matches_story.py::test_uc019_case3_delete_custom_metric_blocker_other_user PASSED             [ 65%]
tests/test_matches_story.py::test_uc020_case1_generate_match_story_happy_ending PASSED                   [ 67%]
tests/test_matches_story.py::test_uc020_case2_generate_match_story_bad_ending_match_not_found PASSED     [ 69%]
tests/test_matches_story.py::test_uc020_case3_generate_match_story_blocker_llm_timeout PASSED            [ 71%]
tests/test_matches_story.py::test_uc021_case1_generate_season_review_happy_ending PASSED                 [ 73%]
tests/test_matches_story.py::test_uc021_case2_generate_season_review_bad_ending_empty_period PASSED      [ 75%]
tests/test_matches_story.py::test_uc021_case3_generate_season_review_blocker_llm_timeout PASSED          [ 76%]
tests/test_matches_story.py::test_uc022_case1_view_and_filter_stories_happy_ending PASSED                [ 78%]
tests/test_matches_story.py::test_uc022_case2_view_single_story_bad_ending_not_found PASSED              [ 80%]
tests/test_matches_story.py::test_uc022_case3_view_stories_blocker_user_isolation PASSED                 [ 82%]
tests/test_matches_story.py::test_uc023_case1_delete_story_happy_ending PASSED                           [ 84%]
tests/test_matches_story.py::test_uc023_case2_delete_story_bad_ending_not_found PASSED                   [ 86%]
tests/test_matches_story.py::test_uc023_case3_delete_story_blocker_other_user PASSED                     [ 88%]
tests/test_matches_story.py::test_uc024_case1_export_pdf_happy_ending_both_layouts PASSED                [ 90%]
tests/test_matches_story.py::test_uc024_case2_export_pdf_bad_ending_not_found PASSED                     [ 92%]
tests/test_matches_story.py::test_uc024_case3_export_pdf_blocker_other_user PASSED                       [ 94%]
tests/test_matches_story.py::test_uc025_case1_share_story_happy_ending_and_access_log PASSED             [ 96%]
tests/test_matches_story.py::test_uc025_case2_share_story_bad_ending_not_found PASSED                    [ 98%]
tests/test_matches_story.py::test_uc025_case3_share_story_blocker_other_user PASSED                      [100%]

============================= 52 passed in 30.69s =============================
```

---

## 🚀 5. Panduan Menjalankan Aplikasi & Pengujian

### A. Menjalankan Aplikasi Secara Lokal
1. **Aktifkan virtual environment**:
   ```powershell
   .\.venv\Scripts\activate
   ```
2. **Pasang seluruh dependensi**:
   ```powershell
   pip install -r requirements.txt
   ```
3. **Inisialisasi database**:
   ```powershell
   python -m app.init_db
   ```
4. **Jalankan server FastAPI**:
   ```powershell
   python -m uvicorn main:app --host 127.0.0.1 --port 8000
   ```
5. Buka browser dan akses: **`http://127.0.0.1:8000`** (Dokumentasi Swagger API: `http://127.0.0.1:8000/docs`).

### B. Menjalankan 52 Test Case Otomatis
```powershell
pytest -v
```

---

## 🗺️ 6. Daftar Fitur Tahap Berikutnya (Sisa 10 Use Case / 37,0%)

1. **Reset Password via Email (`UC-004` / `FR-004`)**: Pengiriman tautan verifikasi reset password ke email pengguna melalui SMTP.
2. **Manajemen Langganan & Pembayaran Midtrans (`UC-007`, `UC-008` / `FR-006`, `FR-007`, `FR-023`)**: Upgrade tier (`Free`/`Premium`/`Tim`) dan integrasi pembayaran Midtrans beserta notifikasi email (`NFR-010`).
3. **Mode 1 Real Player & Club Story (`UC-009` s.d. `UC-013` / `FR-008` s.d. `FR-012`)**: Pencarian pemain profesional, scraping otomatis FBRef & Transfermarkt (`NFR-001`, `NFR-006`), input statistik manual inline, *Generate Football Diary*, dan *Generate Club Story*.
4. **Monitoring Admin (`UC-026`, `UC-027` / `FR-022`, `NFR-004`)**: Halaman tabel manajemen daftar pengguna dan pemantauan log aktivitas sistem bagi Admin.
