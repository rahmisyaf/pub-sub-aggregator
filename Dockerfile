FROM python:3.11-slim

WORKDIR /app

# 1. Install sqlite3
RUN apt-get update && apt-get install -y --no-install-recommends sqlite3 && rm -rf /var/lib/apt/lists/*

# 2. Install library SECARA GLOBAL sebelum ganti user (agar uvicorn & httpx terdeteksi penuh)
COPY requirements.txt ./
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 3. Setup User non-root
RUN adduser --disabled-password --gecos '' appuser && \
    mkdir -p /app/data && \
    chown -R appuser:appuser /app

USER appuser

# 4. Copy sisa kode aplikasi
COPY src/ ./src/

ENV DB_PATH=/app/data/aggregator.db
EXPOSE 8080

# 5. Panggil uvicorn langsung dari modul python untuk bypass total masalah PATH
CMD ["python", "-m", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8080"]