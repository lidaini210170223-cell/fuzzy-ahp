# -*- coding: utf-8 -*-
"""
============================================================
 FUZZY AHP - CHANG'S EXTENT ANALYSIS
============================================================
Modul ini berisi seluruh rumus perhitungan Fuzzy AHP,
mulai dari konversi skala Saaty ke Triangular Fuzzy Number
(TFN), agregasi geometric mean, synthetic extent, degree of
possibility, sampai normalisasi bobot akhir & ranking.
"""

from typing import List, Dict, Tuple

Number = float
TFN = Tuple[float, float, float]

RI_TABLE = {1: 0, 2: 0, 3: 0.58, 4: 0.90, 5: 1.12,
            6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}


# ============================================================
# KONVERSI NILAI SAATY MENJADI TFN (Sheet 05_SKALA_TFN)
# ============================================================
_TFN_TABLE = {
    1: (1.000000, 1.000000, 1.000000),
    2: (0.500000, 1.000000, 1.500000),
    3: (1.000000, 1.500000, 2.000000),
    4: (1.500000, 2.000000, 2.500000),
    5: (2.000000, 2.500000, 3.000000),
    6: (2.500000, 3.000000, 3.500000),
    7: (3.000000, 3.500000, 4.000000),
    8: (3.500000, 4.000000, 4.500000),
    9: (4.000000, 4.500000, 4.500000),
}


def get_tfn(nilai: float) -> TFN:
    nilai = round(float(nilai), 6)

    if nilai in _TFN_TABLE:
        return _TFN_TABLE[nilai]
    # bilangan bulat yang terbaca sebagai float, mis. 3.0
    if float(nilai).is_integer() and int(nilai) in _TFN_TABLE:
        return _TFN_TABLE[int(nilai)]

    # reciprocal (kebalikan skala Saaty)
    if abs(nilai - 0.500000) < 0.00001:
        return (0.666667, 1.000000, 2.000000)
    if abs(nilai - 0.333333) < 0.00001:
        return (0.500000, 0.666667, 1.000000)
    if abs(nilai - 0.250000) < 0.00001:
        return (0.400000, 0.500000, 0.666667)
    if abs(nilai - 0.200000) < 0.00001:
        return (0.333333, 0.400000, 0.500000)
    if abs(nilai - 0.166667) < 0.00001:
        return (0.285714, 0.333333, 0.400000)
    if abs(nilai - 0.142857) < 0.00001:
        return (0.250000, 0.285714, 0.333333)
    if abs(nilai - 0.125000) < 0.00001:
        return (0.222222, 0.250000, 0.285714)
    if abs(nilai - 0.111111) < 0.00001:
        return (0.222222, 0.222222, 0.250000)

    return (1, 1, 1)


# ============================================================
# OPERASI ARITMATIKA TFN
# ============================================================
def tambah_tfn(a: TFN, b: TFN) -> TFN:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def kurang_tfn(a: TFN, b: TFN) -> TFN:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def kali_tfn(a: TFN, b: TFN) -> TFN:
    return (a[0] * b[0], a[1] * b[1], a[2] * b[2])


def bagi_tfn(a: TFN, b: TFN) -> TFN:
    return (a[0] / b[2], a[1] / b[1], a[2] / b[0])


def inverse_tfn(a: TFN) -> TFN:
    return (1 / a[2], 1 / a[1], 1 / a[0])


# ============================================================
# GEOMETRIC MEAN TFN (Sheet 07_MATRIKS_TFN)
# ============================================================
def geometric_mean_tfn(list_tfn: List[TFN]) -> TFN:
    n = len(list_tfn)
    L = M = U = 1.0
    for tfn in list_tfn:
        L *= tfn[0]
        M *= tfn[1]
        U *= tfn[2]
    return (L ** (1 / n), M ** (1 / n), U ** (1 / n))


# ============================================================
# GEOMETRIC MEAN NILAI CRISP (SATU ANGKA)
# (Sheet 02_AGREGASI_CRISP -> GM=(x1*x2*...*xn)^(1/n))
# ============================================================
def geometric_mean_array(nilai: List[float]) -> float:
    n = len(nilai)
    if n == 0:
        return 1.0
    produk = 1.0
    for v in nilai:
        produk *= float(v)
    return produk ** (1 / n)


def fmt(x: float) -> str:
    return f"{x:.6f}"


# ============================================================
# SYNTHETIC EXTENT (Sheet 08)
# ============================================================
def synthetic_extent(sum_baris: TFN, sum_total: TFN) -> TFN:
    return (
        sum_baris[0] / sum_total[2],
        sum_baris[1] / sum_total[1],
        sum_baris[2] / sum_total[0],
    )


# ============================================================
# DEGREE OF POSSIBILITY (Sheet 09)
# ============================================================
def degree_possibility(si: TFN, sj: TFN) -> float:
    if si[1] >= sj[1]:
        return 1.0
    if sj[0] >= si[2]:
        return 0.0
    return (sj[0] - si[2]) / ((si[1] - si[2]) - (sj[1] - sj[0]))


def hitung_d_prime(synthetic: List[TFN]) -> List[float]:
    hasil = []
    n = len(synthetic)
    for i in range(n):
        minimum = 999999.0
        for j in range(n):
            if i == j:
                continue
            v = degree_possibility(synthetic[i], synthetic[j])
            if v < minimum:
                minimum = v
        hasil.append(minimum)
    return hasil


def normalisasi_bobot(dprime: List[float]) -> List[float]:
    jumlah = sum(dprime)
    return [d / jumlah for d in dprime]


def label_interpretasi(ranking: int) -> str:
    if ranking == 1:
        return "Prioritas utama"
    if ranking <= 3:
        return "Prioritas tinggi"
    return "Prioritas berikutnya"


# ============================================================
# MESIN UTAMA: jalankan_fuzzy_ahp
# ------------------------------------------------------------
# Menerima koneksi sqlite3 dan menjalankan seluruh 10 langkah
# Fuzzy AHP (Chang's Extent Analysis) berdasarkan data
# pairwise yang tersimpan di database.
# ============================================================
def jalankan_fuzzy_ahp(conn) -> Dict:
    hasil: Dict = {
        "error": None,
        "kriteria": [],
        "n": 0,
        "jumlahResponden": 0,
        "jumlahRespondenTerhitung": 0,
        "jumlahRespondenBelumIsi": 0,
        "jumlahPairwise": 0,
    }

    # --------------------------------------------------------
    # 1. Ambil daftar kriteria
    # --------------------------------------------------------
    kriteria = conn.execute(
        "SELECT * FROM kriteria ORDER BY id_kriteria ASC"
    ).fetchall()
    kriteria = [dict(r) for r in kriteria]
    n = len(kriteria)

    if n < 2:
        hasil["error"] = "Minimal 2 kriteria diperlukan untuk menjalankan perhitungan."
        return hasil

    idmap = {k["id_kriteria"]: idx for idx, k in enumerate(kriteria)}

    hasil["kriteria"] = kriteria
    hasil["n"] = n

    # --------------------------------------------------------
    # 2. Ambil SELURUH jawaban pairwise mentah (bukan rata-rata)
    # --------------------------------------------------------
    mentah = [[[] for _ in range(n)] for _ in range(n)]

    rows = conn.execute(
        "SELECT kriteria_1, kriteria_2, nilai FROM pairwise"
    ).fetchall()

    jumlah_pairwise = 0

    for p in rows:
        if p["kriteria_1"] not in idmap or p["kriteria_2"] not in idmap:
            continue

        i = idmap[p["kriteria_1"]]
        j = idmap[p["kriteria_2"]]

        if i == j:
            continue

        v = float(p["nilai"])
        if v <= 0:
            v = 1.0

        # Normalisasi ke arah kanonik (index kecil -> index besar)
        if i < j:
            mentah[i][j].append(v)
        else:
            mentah[j][i].append(1 / v)

        jumlah_pairwise += 1

    hasil["jumlahPairwise"] = jumlah_pairwise

    total_responden = conn.execute(
        "SELECT COUNT(*) AS total FROM responden"
    ).fetchone()["total"]
    hasil["jumlahResponden"] = int(total_responden)

    # Responden yang benar-benar ikut dihitung = responden yang punya data
    # pairwise. Responden yang hanya terdaftar (nama saja) belum berpengaruh
    # pada hasil sampai pairwise-nya diisi/diimport.
    terhitung = conn.execute(
        "SELECT COUNT(DISTINCT id_responden) AS total FROM pairwise"
    ).fetchone()["total"]
    hasil["jumlahRespondenTerhitung"] = int(terhitung)
    hasil["jumlahRespondenBelumIsi"] = max(int(total_responden) - int(terhitung), 0)

    if jumlah_pairwise == 0:
        hasil["error"] = "Belum ada data pairwise yang tersimpan. Silakan isi data pairwise terlebih dahulu."
        return hasil

    # --------------------------------------------------------
    # 3. MATRIKS AHP CRISP (Sheet 02 & 03) - geometric mean
    # --------------------------------------------------------
    M = [[1.0] * n for _ in range(n)]

    for i in range(n):
        for j in range(i + 1, n):
            if mentah[i][j]:
                gm = geometric_mean_array(mentah[i][j])
                M[i][j] = gm
                M[j][i] = 1 / gm

    hasil["matriksCrisp"] = M

    # --------------------------------------------------------
    # 4. NORMALISASI + PRIORITY VECTOR + UJI KONSISTENSI
    # --------------------------------------------------------
    jumlah_kolom = [0.0] * n
    for j in range(n):
        for i in range(n):
            jumlah_kolom[j] += M[i][j]

    N = [[0.0] * n for _ in range(n)]
    w = [0.0] * n

    for i in range(n):
        for j in range(n):
            N[i][j] = M[i][j] / jumlah_kolom[j]
            w[i] += N[i][j]
        w[i] /= n

    Aw = [0.0] * n
    for i in range(n):
        for j in range(n):
            Aw[i] += M[i][j] * w[j]

    lam = 0.0
    for i in range(n):
        lam += Aw[i] / w[i]
    lam /= n

    CI = (lam - n) / (n - 1)
    ri = RI_TABLE.get(n, 1.49)
    CR = (CI / ri) if ri > 0 else 0.0

    hasil["jumlahKolom"] = jumlah_kolom
    hasil["normalisasi"] = N
    hasil["bobotAHP"] = w
    hasil["lambda"] = lam
    hasil["CI"] = CI
    hasil["CR"] = CR
    hasil["RI"] = ri
    hasil["konsisten"] = CR <= 0.1

    # --------------------------------------------------------
    # 5-7. KONVERSI TFN PER RESPONDEN + AGREGASI (Sheet 05-07)
    # --------------------------------------------------------
    TFN_matrix: List[List[TFN]] = [[(1.0, 1.0, 1.0)] * n for _ in range(n)]
    for i in range(n):
        TFN_matrix[i][i] = (1.0, 1.0, 1.0)

    for i in range(n):
        for j in range(i + 1, n):
            if mentah[i][j]:
                list_tfn = [get_tfn(v) for v in mentah[i][j]]
                agg = geometric_mean_tfn(list_tfn)
                TFN_matrix[i][j] = agg
                TFN_matrix[j][i] = inverse_tfn(agg)

    hasil["matriksTFN"] = TFN_matrix

    # --------------------------------------------------------
    # 8. SYNTHETIC EXTENT (Sheet 08)
    # --------------------------------------------------------
    row_sum: List[TFN] = []
    for i in range(n):
        s = (0.0, 0.0, 0.0)
        for j in range(n):
            s = tambah_tfn(s, TFN_matrix[i][j])
        row_sum.append(s)

    total_tfn = (0.0, 0.0, 0.0)
    for s in row_sum:
        total_tfn = tambah_tfn(total_tfn, s)

    Si = [synthetic_extent(row_sum[i], total_tfn) for i in range(n)]

    hasil["rowSumTFN"] = row_sum
    hasil["totalTFN"] = total_tfn
    hasil["Si"] = Si

    # --------------------------------------------------------
    # 9. DEGREE OF POSSIBILITY + d'(Ai) (Sheet 09)
    # --------------------------------------------------------
    matriks_v = [[1.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j:
                matriks_v[i][j] = degree_possibility(Si[i], Si[j])

    d_prime = hitung_d_prime(Si)

    hasil["matriksV"] = matriks_v
    hasil["dPrime"] = d_prime

    # --------------------------------------------------------
    # 10. BOBOT AKHIR + RANKING (Sheet 10 & 11)
    # --------------------------------------------------------
    bobot_fuzzy = normalisasi_bobot(d_prime)

    ranking = []
    for i in range(n):
        ranking.append({
            "id_kriteria": kriteria[i]["id_kriteria"],
            "nama": kriteria[i]["nama_kriteria"],
            "dprime": d_prime[i],
            "bobot": bobot_fuzzy[i],
        })

    ranking.sort(key=lambda r: r["bobot"], reverse=True)

    for no, r in enumerate(ranking, start=1):
        r["ranking"] = no
        r["interpretasi"] = label_interpretasi(no)

    hasil["bobotFuzzy"] = bobot_fuzzy
    hasil["ranking"] = ranking

    return hasil
