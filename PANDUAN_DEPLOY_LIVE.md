# Panduan Deploy Live HTTPS KICKDIARY v2.0 (10 Menit)

Database **Neon PostgreSQL** dan **Cloudinary** sudah berjalan di cloud, dan repository GitHub sudah diperbarui hingga commit terbaru di `https://github.com/NabilArif1422/KICKDIARY`.

---

## Tahap 1: Deploy Backend (FastAPI) ke Render.com (5 Menit)

1. Buka [https://dashboard.render.com](https://dashboard.render.com) dan login dengan akun GitHub Anda.
2. Klik **New +** → **Blueprint** (atau **Web Service**), lalu pilih repository **`NabilArif1422/KICKDIARY`**.
   - File `render.yaml` sudah otomatis terdeteksi di root repository!
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - Health Check Path: `/api/health`
3. Pada menu **Environment Variables**, salin nilai variabel berikut dari file `.env` lokal Anda (`D:\KICKDIARY IPPL\.env`):
   - `DATABASE_URL`
   - `GEMINI_API_KEY`
   - `OPENROUTER_API_KEY`
   - `OPENROUTER_MODELS` = `google/gemma-4-31b-it:free,google/gemma-4-26b-a4b-it:free,openrouter/free`
   - `API_FOOTBALL_KEY`
   - `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`
   - `MIDTRANS_SERVER_KEY`, `MIDTRANS_CLIENT_KEY`, `MIDTRANS_IS_PRODUCTION=false`
   - `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`
   - `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD`
   - `ALLOWED_ORIGINS` = `http://localhost:3000,https://<domain-vercel-anda>.vercel.app` *(update setelah Tahap 2)*
   - `FRONTEND_URL` = `https://<domain-vercel-anda>.vercel.app` *(update setelah Tahap 2)*
4. Klik **Deploy**. Setelah status **Live**, catat URL backend Anda (misalnya: `https://kickdiary-api.onrender.com`) dan uji `https://kickdiary-api.onrender.com/api/health`.

---

## Tahap 2: Deploy Frontend (Next.js 16) ke Vercel.com (3 Menit)

1. Buka [https://vercel.com/new](https://vercel.com/new) dan login dengan akun GitHub Anda.
2. Import repository **`NabilArif1422/KICKDIARY`**.
3. Pada bagian **Root Directory**, klik **Edit** dan pilih folder **`frontend`**.
4. Pada bagian **Environment Variables**, tambahkan 1 variabel:
   - `NEXT_PUBLIC_API_URL` = `https://kickdiary-api.onrender.com` *(sesuai URL Render Anda dari Tahap 1, tanpa garis miring di akhir)*
5. Klik **Deploy**. Setelah selesai, Anda akan mendapat URL HTTPS live (misalnya `https://kickdiary.vercel.app`).

---

## Tahap 3: Finalisasi CORS (1 Menit)

1. Kembali ke dashboard **Render.com** → **Environment** → perbarui:
   - `ALLOWED_ORIGINS` = `https://kickdiary.vercel.app,http://localhost:3000`
   - `FRONTEND_URL` = `https://kickdiary.vercel.app`
2. Klik **Save Changes** (Render akan restart otomatis ~30 detik).
3. Buka `https://kickdiary.vercel.app` — aplikasi KICKDIARY v2.0 sudah **100% Live HTTPS**!
