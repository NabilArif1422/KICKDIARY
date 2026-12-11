# Base Image: Python 3.12 slim (Sesuai SDD v2.0)
FROM python:3.12-slim

# Menetapkan working directory di dalam container
WORKDIR /app

# Mengatur environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install dependensi sistem jika diperlukan
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Salin requirements dan install dependencies Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Salin seluruh kode proyek ke dalam container
COPY . .

# Expose port FastAPI
EXPOSE 8000

# Perintah untuk menjalankan server FastAPI dengan Uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
