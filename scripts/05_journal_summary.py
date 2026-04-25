"""Summarize 분개장 by 계정 (account) to identify revenue/expense lines."""
import pandas as pd
import numpy as np
pd.set_option("display.max_rows", 200)
pd.set_option("display.width", 200)

j = pd.read_csv("reports/staging/journal.csv")
# Drop totals (전표계) rows where 일자 is NaN
mask = j["일자"].notna()
j = j[mask].copy()
print(f"분개장 정상 행: {len(j)}")

# Convert to numeric
for c in ["차변금액", "대변금액", "차변계정", "대변계정"]:
    j[c] = pd.to_numeric(j[c], errors="coerce")

# Summarize by 계정 - 차변
print("\n=== 차변(Debit) 계정과목 합계 (TOP 30 by amount) ===")
deb = j.groupby(["차변계정","차변계정과목명"], dropna=True).agg(
    n=("차변금액","count"), 합계=("차변금액","sum")
).reset_index().sort_values("합계", ascending=False)
print(deb.head(30).to_string(index=False))

print("\n=== 대변(Credit) 계정과목 합계 (TOP 30 by amount) ===")
cre = j.groupby(["대변계정","대변계정과목명"], dropna=True).agg(
    n=("대변금액","count"), 합계=("대변금액","sum")
).reset_index().sort_values("합계", ascending=False)
print(cre.head(30).to_string(index=False))

print("\n=== 거래코드/적요 분포 ===")
print(j.groupby(["거래코드","적요명"]).size().sort_values(ascending=False).head(40).to_string())
