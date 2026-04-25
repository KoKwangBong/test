"""Get every 5xxx (expense) and 6xxx (revenue) account total."""
import pandas as pd
pd.set_option("display.max_rows", 200)
pd.set_option("display.width", 200)

j = pd.read_csv("reports/staging/journal.csv")
j = j[j["일자"].notna()].copy()
for c in ["차변금액","대변금액","차변계정","대변계정"]:
    j[c] = pd.to_numeric(j[c], errors="coerce")

# All 5xxxx 차변 (expenses)
d5 = j[(j["차변계정"]>=50000) & (j["차변계정"]<60000)]
print("=== 차변 5xxxx (비용) 모든 계정 ===")
print(d5.groupby(["차변계정","차변계정과목명"]).agg(n=("차변금액","count"), 합계=("차변금액","sum")).reset_index().sort_values("합계",ascending=False).to_string(index=False))

# All 6xxxx 대변 (revenues)
c6 = j[(j["대변계정"]>=60000) & (j["대변계정"]<70000)]
print("\n=== 대변 6xxxx (수익) 모든 계정 ===")
print(c6.groupby(["대변계정","대변계정과목명"]).agg(n=("대변금액","count"), 합계=("대변금액","sum")).reset_index().sort_values("합계",ascending=False).to_string(index=False))

# Reverse direction (refunds/reversals)
d6 = j[(j["차변계정"]>=60000) & (j["차변계정"]<70000)]
print("\n=== 차변 6xxxx (수익차감/환입) ===")
print(d6.groupby(["차변계정","차변계정과목명"]).agg(n=("차변금액","count"), 합계=("차변금액","sum")).reset_index().sort_values("합계",ascending=False).to_string(index=False))

c5 = j[(j["대변계정"]>=50000) & (j["대변계정"]<60000)]
print("\n=== 대변 5xxxx (비용차감/환입) ===")
print(c5.groupby(["대변계정","대변계정과목명"]).agg(n=("대변금액","count"), 합계=("대변금액","sum")).reset_index().sort_values("합계",ascending=False).to_string(index=False))

# Now key fee accounts: search for 보수/수수료
print("\n=== 모든 계정 중 '보수','수수료' 포함 ===")
all_acc = pd.concat([
    j[["차변계정","차변계정과목명","차변금액"]].rename(columns={"차변계정":"계정","차변계정과목명":"과목명","차변금액":"금액"}).assign(side="차변"),
    j[["대변계정","대변계정과목명","대변금액"]].rename(columns={"대변계정":"계정","대변계정과목명":"과목명","대변금액":"금액"}).assign(side="대변"),
])
fee = all_acc[all_acc["과목명"].astype(str).str.contains("보수|수수료|이자|손익|평가", na=False)]
print(fee.groupby(["side","계정","과목명"]).agg(n=("금액","count"), 합계=("금액","sum")).reset_index().sort_values(["과목명","side"]).to_string(index=False))
