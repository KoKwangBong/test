"""Load all source files into clean parquet/csv staging files in reports/staging/."""
import os
import pandas as pd
import numpy as np

DATA = "/home/user/test/data"
OUT = "/home/user/test/reports/staging"
os.makedirs(OUT, exist_ok=True)

FILES = {
    "holdings_0331": "자산명세_DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문)_2026.03.31기준.CSV.xls",
    "holdings_0420": "자산명세_DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문)_2026.04.20기준.CSV.xls",
    "trades":       "거래원장_DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문)_2026.04.22기준.CSV.xls",
    "cp_trades":    "CP거래내역_DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문)_2026.04.22기준.CSV.xls",
    "journal":      "분개장_DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문)_2026.04.22기준.CSV.xlsx",
}

for name, fname in FILES.items():
    path = os.path.join(DATA, fname)
    eng = "openpyxl" if fname.endswith(".xlsx") else "xlrd"
    df = pd.read_excel(path, engine=eng)
    out_path = os.path.join(OUT, f"{name}.csv")
    df.to_csv(out_path, index=False)
    print(f"{name}: {df.shape}  → {out_path}")

print("\nDone.")
