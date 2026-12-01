# Sistem Pendukung Keputusan Fuzzy AHP

Aplikasi web untuk menganalisis preferensi pembelian baju di Toko Lubna
menggunakan metode **Fuzzy Analytical Hierarchy Process (F-AHP)** dengan
pendekatan **Chang's Extent Analysis**. Dibangun dengan Python (Flask) dan
basis data SQLite.

## Fitur

- **Login & manajemen akun** — seluruh halaman memerlukan login, password
  disimpan dalam bentuk hash (`werkzeug.security`), dan bisa diganti sendiri
  lewat menu Ganti Password.
- **Data Kriteria & Data Responden** — CRUD lengkap (tambah/ubah/hapus).
- **Input Pairwise** — isi perbandingan berpasangan per responden secara
  manual (dropdown skala Saaty), atau **import massal** dari file
  `.xlsx`/`.csv` untuk banyak responden sekaligus.
- **Perhitungan** — menampilkan seluruh 10 langkah Fuzzy AHP secara
  transparan: matriks crisp, normalisasi & uji konsistensi (CI/CR), matriks
  Triangular Fuzzy Number (TFN), synthetic extent, degree of possibility,
  sampai bobot & ranking akhir.
- **Perbandingan Hasil (sebelum vs sesudah tambah responden)** — membandingkan
  ranking, bobot, CR, dan pergeseran peringkat antara *baseline* (data awal)
  dengan hasil terbaru, lengkap dengan grafik. Baseline dibuat otomatis saat
  aplikasi pertama kali dijalankan dan bisa diperbarui lewat tombol di halaman
  tersebut. Catatan: responden baru baru berpengaruh setelah data pairwise-nya
  diisi (Input Pairwise) atau diimport (Import Pairwise).
- **Status pairwise per responden** — Data Responden menandai responden yang
  belum/kurang lengkap pairwise-nya; halaman Hasil memberi peringatan bila ada
  responden yang belum ikut dihitung.
- **Grafik bobot & tabel nilai sintesis fuzzy (Si)** di halaman Hasil Ranking,
  grafik bobot juga tampil di Laporan.
- **Hasil Ranking & Laporan** — ringkasan hasil siap ditampilkan atau
  dicetak/disimpan sebagai PDF.
- **Data contoh siap pakai** — begitu pertama kali dijalankan, sistem
  otomatis memuat 100 data responden dari file
  `data_100_responden_dari_excel.csv` yang disertakan, sehingga Dashboard
  dan halaman Perhitungan langsung terisi tanpa perlu input manual.

## Struktur folder

```
fahp_py/
├── app.py                 # routing & logika tiap halaman (Flask)
├── database.py             # koneksi & skema basis data (SQLite)
├── fuzzy_ahp.py             # mesin perhitungan Fuzzy AHP (Chang's Extent Analysis)
├── xlsx_reader.py           # pembaca file Excel (.xlsx) untuk fitur import
├── requirements.txt
├── data_100_responden_dari_excel.csv  # data contoh 100 responden
├── templates/                # halaman HTML (Jinja2)
├── static/css/style.css      # styling tampilan
└── instance/                  # berisi file basis data SQLite (dibuat otomatis)
```

## Cara menjalankan

1. (Opsional tapi disarankan) buat virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

2. Install dependency:
   ```bash
   pip install -r requirements.txt
   ```

3. Jalankan aplikasi:
   ```bash
   python app.py
   ```

4. Buka browser ke **http://127.0.0.1:5000** — akan diarahkan ke halaman
   **Login** terlebih dahulu.

Basis data SQLite dan 7 kriteria default (Harga, Bahan, Desain/Model, Warna,
Motif, Kenyamanan, Ukuran) otomatis dibuat saat aplikasi pertama kali
dijalankan.

## Login

Akun default yang otomatis dibuat saat basis data pertama kali diisi:

| Username | Password |
|---|---|
| `admin` | `admin123` |

**Segera ganti password default ini** lewat menu **Ganti Password** di
sidebar setelah login pertama kali.

Kalau lupa password dan tidak bisa login sama sekali, cara termudah reset:
hapus baris akun tersebut langsung dari tabel `users` di file
`instance/db_fuzzyahp.sqlite3` (pakai aplikasi seperti DB Browser for
SQLite), lalu jalankan ulang `python app.py` — akun default `admin` /
`admin123` akan otomatis dibuat lagi.

## Alur pemakaian

1. **Data Kriteria** — kelola daftar kriteria penelitian (default sudah
   terisi 7 kriteria).
2. **Data Responden** — tambahkan responden satu per satu, atau langsung
   lewat fitur import di langkah berikut.
3. **Input Pairwise**:
   - **Manual** (`/pairwise/input`): isi semua perbandingan berpasangan
     untuk satu responden lewat form dropdown skala Saaty.
   - **Import massal** (`/pairwise/import`): upload file `.xlsx` atau
     `.csv` berisi banyak responden sekaligus — unduh dulu template CSV
     dari tombol yang tersedia di halaman ini. File
     `data_100_responden_dari_excel.csv` yang disertakan bisa langsung
     dicoba di sini.
4. **Perhitungan** (`/perhitungan`) — menampilkan seluruh 10 langkah
   Fuzzy AHP: matriks crisp, normalisasi & uji konsistensi (CI/CR),
   matriks TFN, synthetic extent, degree of possibility, sampai bobot
   & ranking akhir.
5. **Hasil Ranking** (`/hasil`) — ringkasan ranking dengan progress bar.
6. **Laporan** (`/laporan`) — halaman ringkas siap dicetak/disimpan PDF
   lewat tombol cetak browser.

## Catatan

- Struktur tabel (`kriteria`, `responden`, `pairwise`, `users`) dirancang
  sederhana sehingga mudah dipetakan ke database lain (mis. MySQL/
  PostgreSQL) memakai library seperti `PyMySQL` atau `SQLAlchemy`, bila
  suatu saat diperlukan skala yang lebih besar.
- Untuk deployment produksi, jalankan lewat WSGI server (mis. `gunicorn
  app:app`) alih-alih `python app.py` (yang memakai server development
  Flask).
