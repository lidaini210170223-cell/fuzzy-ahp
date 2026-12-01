# -*- coding: utf-8 -*-
"""
============================================================
 SISTEM PENDUKUNG KEPUTUSAN - FUZZY AHP
------------------------------------------------------------
 Analisis Preferensi Pembelian Baju Serba Tiga Lima
 dengan Metode Fuzzy Analytical Hierarchy Process
 (Studi Kasus: Toko Lubna, Kota Lhokseumawe)

 Cara menjalankan:
     pip install -r requirements.txt
     python app.py
 lalu buka http://127.0.0.1:5000
============================================================
"""

import csv
import functools
import io
import json
import os
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, Response, abort, session
)
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db, init_db
from fuzzy_ahp import jalankan_fuzzy_ahp, fmt
from xlsx_reader import baca_xlsx_sheet_pertama

app = Flask(__name__)
import os
app.secret_key = os.environ.get("SECRET_KEY", "ganti-dengan-secret-key-anda-sendiri")

NILAI_VALID = {1, 3, 5, 7, 9}


# ============================================================
# LOGIN / AUTENTIKASI
# ============================================================
def login_required(view_func):
    """Decorator: halaman hanya bisa diakses kalau sudah login."""
    @functools.wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Silakan login terlebih dahulu.", "danger")
            return redirect(url_for("login", next=request.path))
        return view_func(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_user():
    """Supaya nama user yang login bisa dipakai di semua template (base.html)."""
    return {"current_user": session.get("username")}


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("index"))

    pesan = ""
    tipe_pesan = ""

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id_user"]
            session["username"] = user["username"]
            session["nama_lengkap"] = user["nama_lengkap"]
            flash(f"Selamat datang, {user['nama_lengkap'] or user['username']}!", "success")
            tujuan = request.args.get("next") or url_for("index")
            return redirect(tujuan)

        pesan = "Username atau password salah."
        tipe_pesan = "danger"

    return render_template("login.html", pesan=pesan, tipe_pesan=tipe_pesan)


@app.route("/logout")
def logout():
    session.clear()
    flash("Anda berhasil logout.", "success")
    return redirect(url_for("login"))


@app.route("/ganti-password", methods=["GET", "POST"])
@login_required
def ganti_password():
    if request.method == "POST":
        password_lama = request.form.get("password_lama", "")
        password_baru = request.form.get("password_baru", "")
        konfirmasi = request.form.get("konfirmasi", "")

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE id_user = ?", (session["user_id"],)
        ).fetchone()

        if not user or not check_password_hash(user["password_hash"], password_lama):
            flash("Password lama salah.", "danger")
        elif len(password_baru) < 6:
            flash("Password baru minimal 6 karakter.", "danger")
        elif password_baru != konfirmasi:
            flash("Konfirmasi password baru tidak cocok.", "danger")
        else:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id_user = ?",
                (generate_password_hash(password_baru), session["user_id"]),
            )
            conn.commit()
            flash("Password berhasil diubah.", "success")
            conn.close()
            return redirect(url_for("index"))

        conn.close()

    return render_template("ganti_password.html", judul="Ganti Password")


# ------------------------------------------------------------
# Helper Jinja: format angka gaya Indonesia (titik ribuan, koma desimal)
# ------------------------------------------------------------
@app.template_filter("angka")
def format_angka(value, desimal=4):
    try:
        return f"{float(value):,.{desimal}f}".replace(",", "#").replace(".", ",").replace("#", ".")
    except (TypeError, ValueError):
        return value


@app.template_filter("angka_en")
def format_angka_en(value, desimal=4):
    """Format angka gaya internasional (titik desimal) - dipakai di tabel perhitungan."""
    try:
        return f"{float(value):.{desimal}f}"
    except (TypeError, ValueError):
        return value


@app.template_filter("fmt6")
def format_fmt6(value):
    try:
        return fmt(float(value))
    except (TypeError, ValueError):
        return value


# ============================================================
# DASHBOARD
# ============================================================
@app.route("/")
@login_required
def index():
    conn = get_db()
    total_kriteria = conn.execute("SELECT COUNT(*) AS total FROM kriteria").fetchone()["total"]
    total_responden = conn.execute("SELECT COUNT(*) AS total FROM responden").fetchone()["total"]
    total_pairwise = conn.execute("SELECT COUNT(*) AS total FROM pairwise").fetchone()["total"]
    last_row = conn.execute("SELECT MAX(tanggal_input) AS terakhir FROM pairwise").fetchone()
    last_input = last_row["terakhir"] or "-"
    conn.close()

    return render_template(
        "index.html",
        judul="Dashboard",
        total_kriteria=total_kriteria,
        total_responden=total_responden,
        total_pairwise=total_pairwise,
        last_input=last_input,
    )


# ============================================================
# DATA KRITERIA (CRUD)
# ============================================================
@app.route("/kriteria")
@login_required
def data_kriteria():
    conn = get_db()
    data = conn.execute("SELECT * FROM kriteria ORDER BY id_kriteria ASC").fetchall()
    conn.close()
    return render_template("data_kriteria.html", judul="Data Kriteria", data=data)


@app.route("/kriteria/tambah", methods=["GET", "POST"])
@login_required
def tambah_kriteria():
    if request.method == "POST" and "simpan" in request.form:
        nama = request.form.get("nama", "").strip()
        if nama:
            conn = get_db()
            conn.execute("INSERT INTO kriteria (nama_kriteria) VALUES (?)", (nama,))
            conn.commit()
            conn.close()
            flash("Kriteria berhasil ditambahkan.", "success")
            return redirect(url_for("data_kriteria"))
        flash("Nama kriteria wajib diisi.", "danger")

    return render_template("tambah_kriteria.html", judul="Tambah Kriteria")


@app.route("/kriteria/edit/<int:id_kriteria>", methods=["GET", "POST"])
@login_required
def edit_kriteria(id_kriteria):
    conn = get_db()
    d = conn.execute(
        "SELECT * FROM kriteria WHERE id_kriteria = ?", (id_kriteria,)
    ).fetchone()

    if d is None:
        conn.close()
        abort(404)

    if request.method == "POST" and "update" in request.form:
        nama = request.form.get("nama", "").strip()
        conn.execute(
            "UPDATE kriteria SET nama_kriteria = ? WHERE id_kriteria = ?",
            (nama, id_kriteria),
        )
        conn.commit()
        conn.close()
        flash("Kriteria berhasil diubah.", "success")
        return redirect(url_for("data_kriteria"))

    conn.close()
    return render_template("edit_kriteria.html", judul="Edit Kriteria", d=d)


@app.route("/kriteria/hapus/<int:id_kriteria>")
@login_required
def hapus_kriteria(id_kriteria):
    conn = get_db()
    conn.execute("DELETE FROM kriteria WHERE id_kriteria = ?", (id_kriteria,))
    conn.commit()
    conn.close()
    flash("Kriteria berhasil dihapus.", "success")
    return redirect(url_for("data_kriteria"))


# ============================================================
# DATA RESPONDEN (CRUD)
# ============================================================
@app.route("/responden")
@login_required
def data_responden():
    conn = get_db()
    n_kriteria = conn.execute("SELECT COUNT(*) AS total FROM kriteria").fetchone()["total"]
    pasangan_seharusnya = n_kriteria * (n_kriteria - 1) // 2
    data = conn.execute(
        "SELECT r.id_responden, r.nama_responden, COUNT(p.id_pairwise) AS jumlah_pairwise "
        "FROM responden r LEFT JOIN pairwise p ON p.id_responden = r.id_responden "
        "GROUP BY r.id_responden, r.nama_responden "
        "ORDER BY r.id_responden ASC"
    ).fetchall()
    conn.close()
    belum_lengkap = sum(1 for d in data if d["jumlah_pairwise"] < pasangan_seharusnya)
    return render_template(
        "data_responden.html",
        judul="Data Responden",
        data=data,
        pasangan_seharusnya=pasangan_seharusnya,
        belum_lengkap=belum_lengkap,
    )


@app.route("/responden/tambah", methods=["GET", "POST"])
@login_required
def tambah_responden():
    if request.method == "POST" and "simpan" in request.form:
        nama = request.form.get("nama", "").strip()
        if nama:
            conn = get_db()
            conn.execute("INSERT INTO responden (nama_responden) VALUES (?)", (nama,))
            conn.commit()
            conn.close()
            flash("Responden berhasil ditambahkan.", "success")
            return redirect(url_for("data_responden"))
        flash("Nama responden wajib diisi.", "danger")

    return render_template("tambah_responden.html", judul="Tambah Responden")


@app.route("/responden/edit/<int:id_responden>", methods=["GET", "POST"])
@login_required
def edit_responden(id_responden):
    conn = get_db()
    d = conn.execute(
        "SELECT * FROM responden WHERE id_responden = ?", (id_responden,)
    ).fetchone()

    if d is None:
        conn.close()
        abort(404)

    if request.method == "POST" and "update" in request.form:
        nama = request.form.get("nama", "").strip()
        conn.execute(
            "UPDATE responden SET nama_responden = ? WHERE id_responden = ?",
            (nama, id_responden),
        )
        conn.commit()
        conn.close()
        flash("Responden berhasil diubah.", "success")
        return redirect(url_for("data_responden"))

    conn.close()
    return render_template("edit_responden.html", judul="Edit Responden", d=d)


@app.route("/responden/hapus/<int:id_responden>")
@login_required
def hapus_responden(id_responden):
    conn = get_db()
    conn.execute("DELETE FROM responden WHERE id_responden = ?", (id_responden,))
    conn.execute("DELETE FROM pairwise WHERE id_responden = ?", (id_responden,))
    conn.commit()
    conn.close()
    flash("Responden berhasil dihapus.", "success")
    return redirect(url_for("data_responden"))


# ============================================================
# INPUT PAIRWISE (MANUAL, 1 RESPONDEN)
# ============================================================
@app.route("/pairwise/input", methods=["GET", "POST"])
@login_required
def input_pairwise():
    conn = get_db()
    kriteria = conn.execute(
        "SELECT id_kriteria, nama_kriteria FROM kriteria ORDER BY id_kriteria ASC"
    ).fetchall()
    responden = conn.execute(
        "SELECT id_responden, nama_responden FROM responden ORDER BY id_responden ASC"
    ).fetchall()

    pesan = ""
    tipe_pesan = ""
    posted_id_responden = ""
    posted_nilai = {}

    if request.method == "POST" and "simpan" in request.form:
        id_responden = request.form.get("id_responden", "0")
        posted_id_responden = id_responden
        id_responden = int(id_responden) if id_responden.isdigit() else 0

        jumlah_kriteria = len(kriteria)
        jumlah_pasangan_seharusnya = jumlah_kriteria * (jumlah_kriteria - 1) // 2

        # Ambil semua field nilai[kode]
        jawaban = {}
        for key in request.form:
            if key.startswith("nilai[") and key.endswith("]"):
                kode = key[len("nilai["):-1]
                jawaban[kode] = request.form.get(key)
        posted_nilai = jawaban

        if id_responden <= 0:
            pesan = "Silakan pilih responden terlebih dahulu."
            tipe_pesan = "danger"
        elif len(jawaban) != jumlah_pasangan_seharusnya or any(v in (None, "") for v in jawaban.values()):
            pesan = "Semua pertanyaan pairwise harus diisi."
            tipe_pesan = "danger"
        else:
            try:
                cur = conn.cursor()
                cur.execute("DELETE FROM pairwise WHERE id_responden = ?", (id_responden,))

                jumlah_tersimpan = 0

                for kode_pasangan, pilihan in jawaban.items():
                    bagian_pasangan = kode_pasangan.split("-")
                    if len(bagian_pasangan) != 2:
                        raise ValueError("Format pasangan kriteria tidak valid.")

                    id_kiri = int(bagian_pasangan[0])
                    id_kanan = int(bagian_pasangan[1])

                    bagian_pilihan = pilihan.split("_")
                    if len(bagian_pilihan) != 2:
                        raise ValueError("Nilai perbandingan tidak valid.")

                    arah = bagian_pilihan[0]
                    nilai = int(bagian_pilihan[1])

                    if nilai not in NILAI_VALID:
                        raise ValueError("Nilai Saaty tidak valid.")

                    if arah == "sama":
                        k1, k2, nilai = id_kiri, id_kanan, 1
                    elif arah == "kiri":
                        k1, k2 = id_kiri, id_kanan
                    elif arah == "kanan":
                        k1, k2 = id_kanan, id_kiri
                    else:
                        raise ValueError("Arah perbandingan tidak valid.")

                    cur.execute(
                        "INSERT INTO pairwise (id_responden, kriteria_1, kriteria_2, nilai) "
                        "VALUES (?, ?, ?, ?)",
                        (id_responden, k1, k2, nilai),
                    )
                    jumlah_tersimpan += 1

                if jumlah_tersimpan != jumlah_pasangan_seharusnya:
                    raise ValueError(
                        f"Jumlah data tersimpan tidak sesuai. Seharusnya {jumlah_pasangan_seharusnya} pasangan."
                    )

                conn.commit()
                pesan = f"Data pairwise berhasil disimpan sebanyak {jumlah_tersimpan} pasangan."
                tipe_pesan = "success"
                posted_id_responden = ""
                posted_nilai = {}

            except Exception as e:
                conn.rollback()
                pesan = f"Data gagal disimpan: {e}"
                tipe_pesan = "danger"

    # Bangun daftar pasangan kriteria (i<j) untuk ditampilkan di form
    pasangan_list = []
    jumlah = len(kriteria)
    for i in range(jumlah):
        for j in range(i + 1, jumlah):
            kiri = kriteria[i]
            kanan = kriteria[j]
            kode = f"{kiri['id_kriteria']}-{kanan['id_kriteria']}"
            pasangan_list.append({
                "kode": kode,
                "kiri": kiri,
                "kanan": kanan,
                "nilai_terpilih": posted_nilai.get(kode, ""),
            })

    conn.close()

    return render_template(
        "input_pairwise.html",
        judul="Input Pairwise",
        kriteria=kriteria,
        responden=responden,
        pasangan_list=pasangan_list,
        pesan=pesan,
        tipe_pesan=tipe_pesan,
        posted_id_responden=posted_id_responden,
    )


# ============================================================
# DATA PAIRWISE (LIHAT SEMUA NILAI YANG TERSIMPAN)
# ============================================================
def _format_nilai_pairwise(v):
    """Tampilkan nilai: bilangan bulat apa adanya, nilai < 1 sebagai pecahan 1/x."""
    if v is None:
        return ""
    if v >= 1:
        return str(int(v)) if abs(v - round(v)) < 1e-9 else f"{v:.2f}"
    kebalikan = 1.0 / v
    return f"1/{int(round(kebalikan))}" if abs(kebalikan - round(kebalikan)) < 1e-6 else f"{v:.3f}"


@app.route("/pairwise/data")
@login_required
def data_pairwise():
    conn = get_db()
    kriteria = conn.execute(
        "SELECT id_kriteria, nama_kriteria FROM kriteria ORDER BY id_kriteria ASC"
    ).fetchall()
    responden = conn.execute(
        "SELECT id_responden, nama_responden FROM responden ORDER BY id_responden DESC"
    ).fetchall()
    rows = conn.execute(
        "SELECT id_responden, kriteria_1, kriteria_2, nilai, tanggal_input FROM pairwise"
    ).fetchall()
    conn.close()

    # Daftar pasangan (i<j) sesuai urutan kriteria
    pasangan = []
    for i in range(len(kriteria)):
        for j in range(i + 1, len(kriteria)):
            pasangan.append((kriteria[i], kriteria[j]))
    kunci_pasangan = [(a["id_kriteria"], b["id_kriteria"]) for a, b in pasangan]
    jumlah_seharusnya = len(pasangan)

    # {id_responden: {(id_a, id_b): nilai relatif a terhadap b}}
    peta = {}
    terakhir = {}
    for r in rows:
        k1, k2, v = r["kriteria_1"], r["kriteria_2"], r["nilai"]
        d = peta.setdefault(r["id_responden"], {})
        # Simpan dalam orientasi kanonik (kiri = kriteria dengan id lebih kecil di urutan)
        if (k1, k2) in kunci_pasangan:
            d[(k1, k2)] = v
        elif (k2, k1) in kunci_pasangan:
            d[(k2, k1)] = 1.0 / v if v else None
        t = r["tanggal_input"]
        if t and (r["id_responden"] not in terakhir or t > terakhir[r["id_responden"]]):
            terakhir[r["id_responden"]] = t

    data = []
    for rs in responden:
        d = peta.get(rs["id_responden"], {})
        nilai = [_format_nilai_pairwise(d.get(k)) for k in kunci_pasangan]
        terisi = sum(1 for n in nilai if n != "")
        data.append({
            "id_responden": rs["id_responden"],
            "nama": rs["nama_responden"],
            "nilai": nilai,
            "terisi": terisi,
            "lengkap": terisi == jumlah_seharusnya,
            "tanggal": terakhir.get(rs["id_responden"], ""),
        })

    return render_template(
        "data_pairwise.html",
        judul="Data Pairwise",
        pasangan=pasangan,
        data=data,
        jumlah_seharusnya=jumlah_seharusnya,
        total_lengkap=sum(1 for x in data if x["lengkap"]),
        total_belum=sum(1 for x in data if not x["lengkap"]),
    )


# ============================================================
# IMPORT PAIRWISE (MASSAL, DARI XLSX/CSV)
# ============================================================
@app.route("/pairwise/import")
@login_required
def import_pairwise():
    conn = get_db()
    kriteria = conn.execute(
        "SELECT id_kriteria, nama_kriteria FROM kriteria ORDER BY id_kriteria ASC"
    ).fetchall()
    conn.close()

    n = len(kriteria)
    jumlah_pasangan = n * (n - 1) // 2

    pasangan_label = []
    for i in range(n):
        for j in range(i + 1, n):
            pasangan_label.append(
                f"{kriteria[i]['nama_kriteria']} vs {kriteria[j]['nama_kriteria']}"
            )

    return render_template(
        "import_pairwise.html",
        judul="Import Data Pairwise",
        kriteria=kriteria,
        n=n,
        jumlah_pasangan=jumlah_pasangan,
        pasangan_label=pasangan_label,
    )


@app.route("/pairwise/import/template.csv")
@login_required
def unduh_template():
    conn = get_db()
    kriteria = conn.execute(
        "SELECT id_kriteria, nama_kriteria FROM kriteria ORDER BY id_kriteria ASC"
    ).fetchall()
    conn.close()

    n = len(kriteria)

    output = io.StringIO()
    writer = csv.writer(output)

    header = ["No", "Nama Responden"]
    for i in range(n):
        for j in range(i + 1, n):
            header.append(f"{kriteria[i]['nama_kriteria']} vs {kriteria[j]['nama_kriteria']}")
    writer.writerow(header)

    contoh = [1, "Contoh Responden"]
    for i in range(n):
        for j in range(i + 1, n):
            contoh.append(1)
    writer.writerow(contoh)

    csv_bytes = output.getvalue().encode("utf-8-sig")

    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="template_import_pairwise.csv"'
        },
    )


@app.route("/pairwise/import/proses", methods=["POST"])
@login_required
def proses_import():
    pesan = ""
    tipe_pesan = ""
    detail = []

    conn = get_db()

    file = request.files.get("fileexcel")

    if file is None or file.filename == "":
        pesan = "Upload file gagal. Pastikan file berformat .xlsx/.csv dan tidak kosong."
        tipe_pesan = "danger"
    else:
        try:
            kriteria = conn.execute(
                "SELECT id_kriteria, nama_kriteria FROM kriteria ORDER BY id_kriteria ASC"
            ).fetchall()
            n = len(kriteria)

            if n < 2:
                raise ValueError("Data kriteria belum lengkap. Tambahkan minimal 2 kriteria sebelum import.")

            pasangan = []
            for i in range(n):
                for j in range(i + 1, n):
                    pasangan.append((kriteria[i]["id_kriteria"], kriteria[j]["id_kriteria"]))

            jumlah_pasangan = len(pasangan)

            nama_file = file.filename
            ekstensi = nama_file.rsplit(".", 1)[-1].lower() if "." in nama_file else ""

            if ekstensi == "csv":
                text_stream = io.TextIOWrapper(file.stream, encoding="utf-8-sig")
                reader = csv.reader(text_stream)
                baris = [row for row in reader]
            else:
                # openpyxl butuh file path atau file-like yang seekable
                baris = baca_xlsx_sheet_pertama(file.stream)

            if len(baris) < 2:
                raise ValueError("File tidak berisi data (minimal harus ada baris header + 1 baris data).")

            # Baris pertama = header -> dibuang
            baris = baris[1:]

            cur = conn.cursor()

            jumlah_responden_baru = 0
            jumlah_pairwise_baru = 0
            baris_dilewati = []

            for nomor_baris, kolom in enumerate(baris):
                kolom = list(kolom)

                ada_isi = any(v is not None and str(v) != "" for v in kolom)
                if not ada_isi:
                    continue

                def is_numeric(v):
                    if v is None:
                        return False
                    try:
                        float(v)
                        return True
                    except (TypeError, ValueError):
                        return False

                col0 = kolom[0] if len(kolom) > 0 else None
                col1 = kolom[1] if len(kolom) > 1 else None

                if is_numeric(col0) and col1 is not None and not is_numeric(col1) and str(col1).strip() != "":
                    nama = str(col1).strip()
                    nilai_p = kolom[2:]
                else:
                    nama = str(col0).strip() if col0 is not None else ""
                    nilai_p = kolom[1:]

                if nama == "":
                    baris_dilewati.append(f"Baris ke-{nomor_baris + 2} (nama kosong)")
                    continue

                while len(nilai_p) > 0 and (nilai_p[-1] is None or str(nilai_p[-1]) == ""):
                    nilai_p.pop()

                if len(nilai_p) != jumlah_pasangan:
                    baris_dilewati.append(
                        f"Baris ke-{nomor_baris + 2} ({nama}): jumlah kolom P ({len(nilai_p)}) "
                        f"tidak sama dengan jumlah pasangan kriteria yang dibutuhkan ({jumlah_pasangan})"
                    )
                    continue

                cur.execute("INSERT INTO responden (nama_responden) VALUES (?)", (nama,))
                id_responden = cur.lastrowid
                jumlah_responden_baru += 1

                for idx, (k1, k2) in enumerate(pasangan):
                    nilai = nilai_p[idx]

                    if not is_numeric(nilai) or float(nilai) <= 0:
                        raise ValueError(
                            f"Nilai pairwise tidak valid pada responden '{nama}', kolom P{idx + 1} "
                            "(harus berupa angka Saaty > 0, contoh: 1, 3, 5, 7, 9, atau 0.333, 0.2, dst)."
                        )

                    cur.execute(
                        "INSERT INTO pairwise (id_responden, kriteria_1, kriteria_2, nilai) "
                        "VALUES (?, ?, ?, ?)",
                        (id_responden, k1, k2, float(nilai)),
                    )
                    jumlah_pairwise_baru += 1

            if jumlah_responden_baru == 0:
                conn.rollback()
                raise ValueError("Tidak ada baris valid yang berhasil diimport. Periksa kembali format file.")

            conn.commit()

            pesan = (
                f"Import berhasil: {jumlah_responden_baru} responden baru, "
                f"{jumlah_pairwise_baru} data pairwise tersimpan."
            )
            tipe_pesan = "success"
            detail = baris_dilewati

        except Exception as e:
            conn.rollback()
            pesan = f"Import gagal: {e}"
            tipe_pesan = "danger"

    conn.close()

    return render_template(
        "hasil_import.html",
        judul="Hasil Import Pairwise",
        pesan=pesan,
        tipe_pesan=tipe_pesan,
        detail=detail,
    )


# ============================================================
# PERHITUNGAN FUZZY AHP (DETAIL, LANGKAH 1-10)
# ============================================================
@app.route("/perhitungan")
@login_required
def perhitungan():
    conn = get_db()
    hasil = jalankan_fuzzy_ahp(conn)
    conn.close()
    return render_template("perhitungan.html", judul="Perhitungan Fuzzy AHP", hasil=hasil)


# ============================================================
# HASIL RANKING (RINGKAS)
# ============================================================
@app.route("/hasil")
@login_required
def hasil_ranking():
    conn = get_db()
    hasil = jalankan_fuzzy_ahp(conn)
    conn.close()
    return render_template("hasil.html", judul="Hasil Ranking", hasil=hasil)


# ============================================================
# PERBANDINGAN HASIL (SEBELUM vs SESUDAH TAMBAH RESPONDEN)
# ------------------------------------------------------------
# Baseline = "foto" ranking pada suatu waktu (default: data awal
# saat sistem pertama kali dijalankan). Setiap kali halaman dibuka,
# hasil sekarang dihitung ulang dari database lalu dibandingkan
# dengan baseline tersebut.
# ============================================================
def _snapshot_dari_hasil(hasil):
    return {
        "jumlah_responden": hasil.get("jumlahRespondenTerhitung", 0),
        "jumlah_pairwise": hasil.get("jumlahPairwise", 0),
        "cr": hasil.get("CR"),
        "ranking": [
            {"nama": r["nama"], "bobot": r["bobot"], "ranking": r["ranking"]}
            for r in hasil.get("ranking", [])
        ],
    }


def simpan_baseline(conn, hasil=None):
    """Simpan hasil saat ini sebagai baseline. Return True jika tersimpan."""
    if hasil is None:
        hasil = jalankan_fuzzy_ahp(conn)
    if hasil.get("error"):
        return False
    snap = _snapshot_dari_hasil(hasil)
    conn.execute(
        "INSERT OR REPLACE INTO baseline_hasil "
        "(id, dibuat, jumlah_responden, jumlah_pairwise, cr, data_json) "
        "VALUES (1, ?, ?, ?, ?, ?)",
        (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            snap["jumlah_responden"],
            snap["jumlah_pairwise"],
            snap["cr"],
            json.dumps(snap["ranking"], ensure_ascii=False),
        ),
    )
    conn.commit()
    return True


def pastikan_baseline():
    """Dipanggil saat aplikasi start: buat baseline awal jika belum ada."""
    conn = get_db()
    ada = conn.execute("SELECT COUNT(*) AS total FROM baseline_hasil").fetchone()["total"]
    if ada == 0:
        simpan_baseline(conn)
    conn.close()


def bandingkan_hasil(baseline, hasil):
    """Bandingkan baseline (dict dari DB) dengan hasil perhitungan sekarang."""
    lama = {r["nama"]: r for r in json.loads(baseline["data_json"])}
    baris = []
    for r in hasil["ranking"]:
        l = lama.get(r["nama"])
        if l is None:
            baris.append({
                "nama": r["nama"], "rank_lama": None, "bobot_lama": None,
                "rank_baru": r["ranking"], "bobot_baru": r["bobot"],
                "selisih": None, "geser": None,
            })
        else:
            baris.append({
                "nama": r["nama"],
                "rank_lama": l["ranking"], "bobot_lama": l["bobot"],
                "rank_baru": r["ranking"], "bobot_baru": r["bobot"],
                "selisih": r["bobot"] - l["bobot"],
                "geser": l["ranking"] - r["ranking"],  # + naik, - turun
            })
    urutan_sama = all(b["rank_lama"] == b["rank_baru"] for b in baris)
    selisih_maks = max((abs(b["selisih"]) for b in baris if b["selisih"] is not None), default=0.0)
    return baris, urutan_sama, selisih_maks


@app.route("/perbandingan")
@login_required
def perbandingan():
    conn = get_db()
    hasil = jalankan_fuzzy_ahp(conn)
    baseline = conn.execute("SELECT * FROM baseline_hasil WHERE id = 1").fetchone()
    conn.close()

    ctx = {"judul": "Perbandingan Hasil", "hasil": hasil, "baseline": None}
    if hasil.get("error") or baseline is None:
        return render_template("perbandingan.html", **ctx)

    baris, urutan_sama, selisih_maks = bandingkan_hasil(baseline, hasil)
    ctx.update(
        baseline=baseline,
        baris=baris,
        urutan_sama=urutan_sama,
        selisih_maks=selisih_maks,
        resp_lama=baseline["jumlah_responden"],
        resp_baru=hasil["jumlahRespondenTerhitung"],
        pairwise_lama=baseline["jumlah_pairwise"],
        pairwise_baru=hasil["jumlahPairwise"],
        data_sama=(baseline["jumlah_pairwise"] == hasil["jumlahPairwise"]
                   and baseline["jumlah_responden"] == hasil["jumlahRespondenTerhitung"]),
    )
    return render_template("perbandingan.html", **ctx)


@app.route("/perbandingan/baseline", methods=["POST"])
@login_required
def set_baseline():
    conn = get_db()
    ok = simpan_baseline(conn)
    conn.close()
    if ok:
        flash("Baseline diperbarui: hasil saat ini dijadikan pembanding.", "success")
    else:
        flash("Baseline gagal disimpan karena perhitungan belum bisa dijalankan.", "danger")
    return redirect(url_for("perbandingan"))


# ============================================================
# LAPORAN (CETAK / PDF VIA PRINT BROWSER)
# ============================================================
@app.route("/laporan")
@login_required
def laporan():
    conn = get_db()
    hasil = jalankan_fuzzy_ahp(conn)
    conn.close()
    return render_template("laporan.html", judul="Laporan", hasil=hasil)


if __name__ == "__main__":
    init_db()
    pastikan_baseline()
    app.run(debug=True)
else:
    init_db()
    pastikan_baseline()
