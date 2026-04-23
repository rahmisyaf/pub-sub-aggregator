# UTS Sistem Terdistribusi - Pub-Sub Log Aggregator

**Oleh:** Rahmi Syafitri - 11231085 - SisTer A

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
3. Script Publisher akan secara otomatis menyala dan menembakkan simulasi 5.000 event log (dengan rasio 20% data duplikat) ke layanan Aggregator.

4. Anda dapat melihat metrik keberhasilan pemrosesan data (termasuk jumlah data duplikat yang berhasil dibuang) secara real-time melalui browser: http://localhost:8080/stats

5. Untuk menghentikan layanan dan membersihkan jaringan:
   ``` bash
   docker-compose down
   ```

## 2. Asumsi Sistem
Dalam pengembangan sistem Pub-Sub ini, diterapkan beberapa asumsi logis dan teknis sebagai pembatasan ruang lingkup:

- Unikitas Data (Idempotency Key): Setiap log diasumsikan memiliki event_id (UUID) yang unik dari sumbernya. Sistem Aggregator menjadikan event_id ini sebagai kunci utama untuk mendeteksi dan menolak data duplikat.

- Jaminan Pengiriman: Publisher beroperasi dengan prinsip At-Least-Once Delivery (mengirim ulang jika ragu), sementara Aggregator menjamin Exactly-Once Processing melalui mekanisme deduplikasi.

- Durable Storage: SQLite digunakan sebagai penyimpanan durable lokal. Diasumsikan volume data log untuk simulasi ini masih dalam batas wajar throughput SQLite, dan data tidak akan hilang meskipun container mengalami restart.

- Isolasi Jaringan: Publisher tidak menggunakan layanan pihak ketiga eksternal publik. Komunikasi dilakukan sepenuhnya di dalam jaringan internal bawaan Compose (pubsub_net).

## 3. Endpoint API (Aggregator)

Layanan Aggregator berjalan di port 8080 dan mengekspos beberapa endpoint REST API berikut:

### A. Publish Event(s)
Menerima satu atau banyak log (metode batching) dari Publisher.
- URL: /publish
- Method: POST
- Body (JSON Array):

   ```bash
   [
   {
      "topic": "sys.logs",
      "event_id": "5e7c0689-4849...",
      "timestamp": "2026-04-21T10:00:00Z",
      "source": "publisher-sim",
      "payload": {"value": 123}
   }
   ] 
   ```
- Response Sukses (200 OK): ```{"status": "queued", "processed": 1}```

- Validasi (422 Unprocessable Entity): Akan dikembalikan jika format data tidak lengkap (misal: kehilangan field ```topic``` atau ```event_id```).

### B. Lihat Statistik
Melihat counter jumlah pesan yang diterima, diproses, dan ditolak.
- URL: /stats
- Method: GET
- Response (200 OK):

   ```
   {
   "received": 5000,
   "unique_processed": 4000,
   "duplicate_dropped": 1000
   }
   ```

### C. Ambil Data Log
Menarik data historis log berdasarkan nama topik.
- URL: /events?topic={nama_topic}
- Method: GET
- Response (200 OK): Mengembalikan array of JSON berisi detail log yang tersimpan di database.



## 4. Pengujian Otomatis (Automated Testing)
Sistem ini telah divalidasi menggunakan 7 skenario pengujian otomatis dengan Robot Framework, mencakup Happy Path, Negative Testing (Error 422), dan pengujian Idempotency.

Untuk menjalankan pengujian:
- Pastikan container Docker sedang menyala ```(docker-compose up -d)```.
- Aktifkan virtual environment Python lokal Anda.

- Eksekusi pengujian dengan perintah:

   ```
   robot tests/test_aggregator.robot
   ```

Laporan visual hasil pengujian dapat dilihat dengan membuka file report.html yang dihasilkan pada direktori utama.

## Link Video YouTube
https://youtu.be/at3VJQoiHLE