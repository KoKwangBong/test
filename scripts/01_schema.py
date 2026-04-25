"""Print full schema and sample rows for each analysis-friendly file."""
import os
import pandas as pd

DATA = "/home/user/test/data"

# Use the CSV.xls / CSV.xlsx versions which have clean Korean column names
FILES = {
    "holdings_0331": "자산명세_DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문)_2026.03.31기준.CSV.xls",
    "holdings_0420": "자산명세_DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문)_2026.04.20기준.CSV.xls",
    "trades":       "거래원장_DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문)_2026.04.22기준.CSV.xls",
    "cp_trades":    "CP거래내역_DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문)_2026.04.22기준.CSV.xls",
    "journal":      "분개장_DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문)_2026.04.22기준.CSV.xlsx",
}

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 240)
pd.set_option("display.max_colwidth", 28)

for name, fname in FILES.items():
    path = os.path.join(DATA, fname)
    eng = "openpyxl" if fname.endswith(".xlsx") else "xlrd"
    df = pd.read_excel(path, engine=eng)
    print(f"\n{'='*100}\n{name}: {fname}\nshape={df.shape}\n{'='*100}")
    print("ALL COLUMNS:")
    for i, c in enumerate(df.columns):
        nn = df[c].notna().sum()
        print(f"  [{i:2d}] {c!r:40s} non-null={nn}/{len(df)}")
    print("\nFIRST 3 ROWS:")
    print(df.head(3).to_string())
