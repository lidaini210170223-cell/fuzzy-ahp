# -*- coding: utf-8 -*-
"""
Koneksi & skema database.
------------------------------------------------------------
Aplikasi ini memakai SQLite bawaan Python (sqlite3) sebagai
basis data, sehingga bisa langsung dijalankan tanpa instalasi
server database terpisah.
"""

import csv
import sqlite3
import os
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "instance", "db_fuzzyahp.sqlite3")

# File data contoh (100 responden) yang otomatis diimport saat database
# masih kosong, supaya begitu aplikasi pertama kali dibuka datanya sudah
# langsung ada (tidak perlu import manual lewat menu).
SEED_CSV_PATH = os.path.join(BASE_DIR, "data_100_responden_dari_excel.csv")

SCHEMA = """
CREATE TABLE IF NOT EXISTS kriteria (
    id_kriteria INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_kriteria VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS responden (
    id_responden INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_responden VARCHAR(100) NOT NULL
);

-- Catatan struktur:
-- kriteria_1 & kriteria_2 menyimpan id_kriteria (bukan id_pairwise).
-- Konvensi: nilai selalu menyatakan seberapa penting kriteria_1
-- dibanding kriteria_2 (skala Saaty 1,3,5,7,9). Jika responden
-- menganggap kriteria kanan lebih penting, posisi kriteria_1/
-- kriteria_2 DITUKAR (lihat pairwise input manual) sehingga nilai
-- tetap bilangan bulat positif dan tidak pernah disimpan sebagai
-- pecahan pada input manual. Import massal boleh memakai pecahan.
CREATE TABLE IF NOT EXISTS pairwise (
    id_pairwise INTEGER PRIMARY KEY AUTOINCREMENT,
    id_responden INTEGER NOT NULL,
    kriteria_1 INTEGER NOT NULL,
    kriteria_2 INTEGER NOT NULL,
    nilai REAL NOT NULL,
    tanggal_input TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_responden) REFERENCES responden(id_responden) ON DELETE CASCADE,
    FOREIGN KEY (kriteria_1) REFERENCES kriteria(id_kriteria) ON DELETE CASCADE,
    FOREIGN KEY (kriteria_2) REFERENCES kriteria(id_kriteria) ON DELETE CASCADE
);

-- Tabel akun pengguna untuk fitur login. Password TIDAK disimpan
-- dalam bentuk teks biasa, tapi di-hash memakai werkzeug.security
-- (generate_password_hash / check_password_hash).
CREATE TABLE IF NOT EXISTS users (
    id_user INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    nama_lengkap VARCHAR(100)
);

-- Baseline hasil ranking (hanya 1 baris, id selalu 1). Dipakai halaman
-- "Perbandingan Hasil" untuk membandingkan ranking sebelum dan sesudah
-- ada penambahan/perubahan data responden. data_json menyimpan ranking
-- (nama kriteria, bobot, peringkat) pada saat baseline disimpan.
CREATE TABLE IF NOT EXISTS baseline_hasil (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    dibuat TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    jumlah_responden INTEGER NOT NULL,
    jumlah_pairwise INTEGER NOT NULL,
    cr REAL,
    data_json TEXT NOT NULL
);
"""

DEFAULT_KRITERIA = [
    "Harga", "Bahan", "Desain/Model", "Warna", "Motif", "Kenyamanan", "Ukuran"
]

# Akun default yang otomatis dibuat saat database pertama kali diisi.
# SANGAT DISARANKAN untuk mengganti password ini lewat menu
# "Ganti Password" setelah login pertama kali.
DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "admin123"


def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def seed_pairwise_from_csv(conn, csv_path=SEED_CSV_PATH):
    """
    Mengimport otomatis data contoh (100 responden) dari
    data_100_responden_dari_excel.csv, hanya dijalankan sekali saat
    tabel pairwise masih kosong. Format kolom mengikuti urutan pasangan
    kriteria default (Harga vs Bahan, Harga vs Desain/Model, ..., dst)
    sesuai header file CSV tersebut.
    """
    if not os.path.exists(csv_path):
        return

    kriteria = conn.execute(
        "SELECT id_kriteria FROM kriteria ORDER BY id_kriteria ASC"
    ).fetchall()
    n = len(kriteria)
    if n < 2:
        return

    pasangan = []
    for i in range(n):
        for j in range(i + 1, n):
            pasangan.append((kriteria[i]["id_kriteria"], kriteria[j]["id_kriteria"]))
    jumlah_pasangan = len(pasangan)

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        baris = [row for row in reader]

    if len(baris) < 2:
        return

    baris = baris[1:]  # buang header
    cur = conn.cursor()

    for row in baris:
        row = list(row)
        if not any(v.strip() for v in row if v is not None):
            continue

        nama = row[1].strip() if len(row) > 1 else ""
        nilai_p = row[2:]

        if nama == "" or len(nilai_p) != jumlah_pasangan:
            continue

        cur.execute("INSERT INTO responden (nama_responden) VALUES (?)", (nama,))
        id_responden = cur.lastrowid

        for idx, (k1, k2) in enumerate(pasangan):
            try:
                nilai = float(nilai_p[idx])
            except (TypeError, ValueError):
                continue
            if nilai <= 0:
                continue
            cur.execute(
                "INSERT INTO pairwise (id_responden, kriteria_1, kriteria_2, nilai) "
                "VALUES (?, ?, ?, ?)",
                (id_responden, k1, k2, nilai),
            )

    conn.commit()


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)

    total_kriteria = conn.execute("SELECT COUNT(*) AS total FROM kriteria").fetchone()["total"]
    if total_kriteria == 0:
        conn.executemany(
            "INSERT INTO kriteria (nama_kriteria) VALUES (?)",
            [(k,) for k in DEFAULT_KRITERIA],
        )
        conn.commit()

    total_pairwise = conn.execute("SELECT COUNT(*) AS total FROM pairwise").fetchone()["total"]
    if total_pairwise == 0:
        seed_pairwise_from_csv(conn)

    total_users = conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"]
    if total_users == 0:
        conn.execute(
            "INSERT INTO users (username, password_hash, nama_lengkap) VALUES (?, ?, ?)",
            (DEFAULT_USERNAME, generate_password_hash(DEFAULT_PASSWORD), "Administrator"),
        )
        conn.commit()

    conn.close()
