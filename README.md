# UTS Sistem Terdistribusi - Pub-Sub Log Aggregator

Layanan Pub-Sub log aggregator dengan Idempotent Consumer dan Deduplication yang dibangun menggunakan FastAPI, SQLite, dan Docker.

## Persyaratan
- Docker Desktop & Docker Compose
- Linux Environment / WSL 

## 1. Menjalankan Layanan (Build & Run)
1. Buka terminal di direktori proyek ini.
2. Jalankan perintah berikut untuk mem-build image dan menjalankan container:
   ```bash
   docker-compose up --build
   ```
3. Akses API di http://localhost:8080.

4. Script publisher (stress test) akan otomatis berjalan dan menembakkan 5000 event dengan 20% duplikasi.

5. Cek metrik keberhasilan di browser: http://localhost:8080/stats