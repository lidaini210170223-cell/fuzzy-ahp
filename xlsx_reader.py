# -*- coding: utf-8 -*-
"""
Pembaca file .xlsx (sheet pertama) memakai openpyxl.
Dipakai pada fitur import data pairwise dari file Excel.
"""

from openpyxl import load_workbook


def baca_xlsx_sheet_pertama(path_file):
    """Mengembalikan list-of-list (baris x kolom) dari sheet pertama."""
    wb = load_workbook(path_file, data_only=True, read_only=True)
    sheet = wb.worksheets[0]

    baris = []
    for row in sheet.iter_rows(values_only=True):
        # buang trailing None supaya baris rapi tanpa kolom kosong di akhir
        row = list(row)
        while row and row[-1] is None:
            row.pop()
        baris.append(row)

    wb.close()
    return baris
