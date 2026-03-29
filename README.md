# Monitoring Staf AI (Web Monitoring Karyawan Berbasis Kamera)

Project ini adalah aplikasi web untuk monitoring kehadiran/kinerja karyawan berbasis kamera. Sistem melakukan:
- **Deteksi & pengenalan wajah** (face recognition) untuk mengetahui siapa yang terdeteksi.
- **Status real-time** apakah karyawan berada **di ruangan** atau **di luar**.
- **Pencatatan log otomatis** dan **rekap durasi** (berapa jam di ruangan vs di luar).
- **Export laporan ke Excel** untuk kebutuhan owner/administrasi dan dokumentasi skripsi.

## Fitur
- Live camera view (stream video di dashboard)
- Register karyawan (upload foto wajah)
- Status real-time per karyawan:
  - `in_room` (di ruangan)
  - `out_room` (di luar)
- Log aktivitas (masuk/keluar ruangan)
- Report ringkasan durasi (JSON)
- Export report ke Excel (`.xlsx`)

## Tech Stack
**Frontend**
- React (Vite)
- Tailwind CSS (v4)
- Axios

**Backend**
- Python + FastAPI
- OpenCV (capture kamera + encoding frame)
- `face_recognition` (pengenalan wajah)
- SQLAlchemy + SQLite (database)
- OpenPyXL (export Excel)
- python-dotenv (load `.env`)

## Arsitektur Singkat
- **Frontend (React)** menampilkan UI dashboard, mengambil data dari backend via HTTP:
  - `GET /video_feed` untuk stream kamera
  - `GET /status` untuk status real-time
  - `GET /logs` untuk log aktivitas
  - `GET /report/excel` untuk download Excel
- **Backend (FastAPI)**:
  - Mengambil frame dari kamera (OpenCV)
  - Deteksi & identifikasi wajah (face_recognition)
  - Menulis log perubahan status ke database (SQLite)
  - Menghitung durasi `in_room/out_room` berdasarkan log

## Struktur Folder
- `backend/` : FastAPI + pemrosesan kamera + database
- `frontend/` : React dashboard

## Prasyarat
- **Node.js** (disarankan versi LTS) + npm
- **Python 3.12** (disarankan, sesuai environment venv)
- macOS: izin kamera (Privacy & Security → Camera)
- Komponen build untuk `dlib` (dependensi `face_recognition`):
  - CMake (sudah tersedia di banyak environment; jika tidak ada, install via Homebrew)

## Konfigurasi Environment (.env)
Project ini sudah memakai `.env` terpisah untuk frontend dan backend.

### Backend: `backend/.env`
File contoh sudah dibuat di: [backend/.env](backend/.env)

Variabel penting:
- `DATABASE_URL` (default SQLite): `sqlite:///./monitoring.db`
- `CORS_ORIGINS` (FE origins): `http://localhost:5173,http://localhost:5174`
- `CAMERA_SOURCE` (index kamera atau path/URL): `0`
- `CAMERA_BACKEND` (khusus macOS disarankan): `avfoundation`
- `ABSENT_THRESHOLD_SEC` (detik sebelum dianggap out_room): `30`

### Frontend: `frontend/.env`
File contoh sudah dibuat di: [frontend/.env](frontend/.env)

Variabel:
- `VITE_API_BASE_URL` contoh: `http://127.0.0.1:8000`

## Instalasi & Menjalankan

### 1) Backend
Masuk folder backend, aktifkan venv, install dependency, jalankan server.

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Catatan:
- Install `face_recognition` bisa memakan waktu karena kompilasi `dlib`.
- Jika kamera tidak terdeteksi:
  - Pastikan izin kamera untuk aplikasi terminal/IDE sudah ON.
  - Tutup aplikasi lain yang memakai kamera (Zoom/Meet/OBS).
  - Ubah `CAMERA_SOURCE` ke `1` atau `2` pada `backend/.env`.

### 2) Frontend
```bash
cd frontend
npm install
npm run dev
```

Frontend akan berjalan di salah satu port lokal (misal `http://localhost:5173` atau `http://localhost:5174`).

## Endpoint API Utama
- `GET /video_feed` → stream MJPEG untuk tampilan kamera
- `POST /register` → register karyawan (form-data: `name`, `file`)
- `GET /employees` → list karyawan
- `GET /logs` → log aktivitas terbaru
- `GET /status` → status real-time per karyawan
- `GET /report/summary?start=...&end=...` → ringkasan durasi (JSON)
- `GET /report/excel?start=...&end=...` → export Excel (`.xlsx`)

Format waktu `start/end`:
- ISO 8601, contoh: `2026-03-27T09:00:00Z`

## Mekanisme Status “Di Ruangan / Di Luar”
- Saat wajah dikenali → sistem menandai `in_room` dan menyimpan timestamp terakhir terlihat.
- Jika tidak terlihat selama `ABSENT_THRESHOLD_SEC` → sistem menandai `out_room`.
- Report menghitung durasi dengan menjumlahkan interval di antara perubahan status.

## Panduan Penggunaan (Demo)
1. Jalankan backend dan frontend.
2. Buka dashboard.
3. Register karyawan (upload foto wajah).
4. Arahkan wajah ke kamera → status berubah menjadi “Di Ruangan”.
5. Menjauh dari kamera beberapa detik → status berubah menjadi “Di Luar”.
6. Klik **Download Excel** untuk export rekap durasi.

## Catatan untuk Skripsi
Bagian ini bisa dipakai sebagai kerangka penulisan bab implementasi.

### Rumusan Masalah (contoh)
- Bagaimana membangun sistem monitoring kehadiran karyawan berbasis kamera yang mampu:
  - mengenali identitas karyawan,
  - menentukan status di ruangan/di luar secara real-time,
  - menyimpan histori dan menyajikan rekap durasi,
  - mengekspor laporan ke Excel.

### Tujuan (contoh)
- Mengimplementasikan prototipe sistem monitoring staf berbasis face recognition.
- Menghasilkan laporan durasi kehadiran per karyawan pada rentang waktu tertentu.

### Batasan Sistem (contoh)
- Satu kamera (webcam lokal) untuk satu area ruangan.
- Status “di luar” ditentukan oleh ambang waktu tidak terdeteksi (`ABSENT_THRESHOLD_SEC`).
- Belum termasuk anti-spoofing (misal deteksi foto/video palsu) dan belum multi-ruangan.

### Evaluasi yang Disarankan
- Uji akurasi pengenalan:
  - jumlah data uji per karyawan
  - kondisi cahaya, jarak, sudut wajah
- Uji performa:
  - FPS stream
  - delay update status
- Uji fungsional:
  - register, log, report summary, export Excel

### Etika & Privasi
Karena sistem menggunakan biometrik (wajah):
- Pastikan ada persetujuan karyawan (consent).
- Batasi akses dashboard (role-based) pada implementasi produksi.
- Simpan data secara aman, dan definisikan kebijakan retensi data.

## License
Internal / untuk kebutuhan akademik (skripsi). Jika ingin dipublikasikan, tentukan lisensi yang sesuai.
