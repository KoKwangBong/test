"""
DS증권 손익차등 트러스트인컴 일반사모투자신탁 제8호(전문) - 성과 5축 귀속 분석.

5축:
  1) 거래건별 (per-transaction)
  2) 종목별 (per-security)
  3) 자산유형별 (per asset type)
  4) 레버리지 효과 (REPO 차입)
  5) 비용분석 (운용·차입·수수료·평가보수)
"""
import os, sys
import pandas as pd
import numpy as np

OUT = "/home/user/test/reports"
os.makedirs(OUT, exist_ok=True)

# ----------------------------------------------------------------------------
# Load
# ----------------------------------------------------------------------------
H1 = pd.read_csv(f"{OUT}/staging/holdings_0331.csv")
H2 = pd.read_csv(f"{OUT}/staging/holdings_0420.csv")
T  = pd.read_csv(f"{OUT}/staging/trades.csv")
CP = pd.read_csv(f"{OUT}/staging/cp_trades.csv")
J  = pd.read_csv(f"{OUT}/staging/journal.csv")

J = J[J["일자"].notna()].copy()
for c in ["차변금액","대변금액","차변계정","대변계정"]:
    J[c] = pd.to_numeric(J[c], errors="coerce")
J["일자"] = pd.to_datetime(J["일자"])

# ----------------------------------------------------------------------------
# Helper: standardize trades (regular + CP) into one ledger
# ----------------------------------------------------------------------------
T["원천"] = "거래원장"
T["방향"] = T["거래코드명"].map(lambda s: "매입" if "매입" in str(s) else ("매도" if "매도" in str(s) else "기타"))
T_std = T.rename(columns={
    "처리일자":"거래일", "수도결제일자":"결제일", "종목코드":"종목코드", "종목명":"종목명",
    "거래코드명":"거래유형", "매매처명":"거래상대방", "액면금액":"액면", "표면이율":"표면금리",
    "매매수익률":"체결금리", "매도단가":"단가", "수수료":"수수료", "결제금액":"결제금액",
})[["원천","거래일","결제일","종목코드","종목명","방향","거래유형","거래상대방",
    "액면","표면금리","체결금리","단가","수수료","결제금액"]]

CP["방향"] = CP["slby_name"].astype(str)
CP_std = CP.rename(columns={
    "proc_date":"거래일",
    "rpym_date":"결제일_만기",
    "itms_code":"종목코드", "itms_name":"종목명", "trns_code_name":"거래유형",
    "trpl_name":"거래상대방", "tot_rpym_amt":"액면(상환액)",
    "srfc_inrt":"표면금리", "slby_rnrt":"체결금리",
    "fee":"수수료", "trns_amt":"거래액",
})
CP_std["원천"] = "CP거래"
CP_std["액면"] = CP_std["액면(상환액)"]
CP_std["단가"] = CP_std["거래액"] / CP_std["액면"].replace(0, np.nan) * 10000
CP_std["결제일"] = CP_std["거래일"]  # CP는 보통 당일결제
CP_std["결제금액"] = CP_std["거래액"]
CP_std = CP_std[["원천","거래일","결제일","종목코드","종목명","방향","거래유형","거래상대방",
                 "액면","표면금리","체결금리","단가","수수료","결제금액"]]
# CP에서 매도건은 액면이 0이라 거래액으로 대체
CP_std.loc[CP_std["방향"]=="매도","액면"] = CP_std.loc[CP_std["방향"]=="매도","결제금액"]

ALL = pd.concat([T_std, CP_std], ignore_index=True)
ALL["거래일"] = pd.to_datetime(ALL["거래일"])

# ----------------------------------------------------------------------------
# 1) 거래건별 분석 - per transaction P&L
#   매도거래: 실현손익 = 매도결제금액 - 평균매입원가 × 액면비율
#   FIFO 가정으로 실현손익 계산
# ----------------------------------------------------------------------------
def realized_pnl_per_security(df):
    """For each 종목코드, walk through trades and compute per-sell realized P&L using FIFO."""
    out_rows = []
    for code, g in df.sort_values(["종목코드","거래일"]).groupby("종목코드"):
        lots = []  # list of (qty, unit_price)
        for _, r in g.iterrows():
            if r["방향"] == "매입":
                lots.append([r["액면"], r["결제금액"]/r["액면"] if r["액면"] else 0, r])
            elif r["방향"] == "매도":
                qty_to_sell = r["액면"]
                sell_unit = r["결제금액"]/r["액면"] if r["액면"] else 0
                pnl = 0; cost = 0
                while qty_to_sell > 0 and lots:
                    lot = lots[0]
                    take = min(qty_to_sell, lot[0])
                    cost += take * lot[1]
                    pnl  += take * (sell_unit - lot[1])
                    lot[0] -= take
                    qty_to_sell -= take
                    if lot[0] == 0:
                        lots.pop(0)
                out_rows.append({
                    "종목코드": code, "종목명": r["종목명"],
                    "거래일": r["거래일"], "거래유형": r["거래유형"],
                    "거래상대방": r["거래상대방"], "액면": r["액면"],
                    "체결금리": r["체결금리"], "결제금액": r["결제금액"],
                    "매입원가": cost, "매도금액": r["결제금액"], "실현손익": pnl,
                })
    return pd.DataFrame(out_rows)

REAL = realized_pnl_per_security(ALL)
REAL.to_csv(f"{OUT}/01_per_transaction.csv", index=False)
print(f"[1] 거래건별: 매도건수 = {len(REAL)}, 실현손익 합계 = {REAL['실현손익'].sum():,.0f}")

# ----------------------------------------------------------------------------
# 2) 종목별 분석 - aggregate per security
# ----------------------------------------------------------------------------
buy_sum  = ALL[ALL["방향"]=="매입"].groupby(["종목코드","종목명"]).agg(
    매입건수=("결제금액","count"), 매입액면=("액면","sum"), 매입금액=("결제금액","sum"),
    평균체결금리=("체결금리","mean"),
).reset_index()
sell_sum = ALL[ALL["방향"]=="매도"].groupby(["종목코드","종목명"]).agg(
    매도건수=("결제금액","count"), 매도액면=("액면","sum"), 매도금액=("결제금액","sum"),
).reset_index()
real_sum = REAL.groupby("종목코드").agg(실현손익=("실현손익","sum")).reset_index()

SEC = buy_sum.merge(sell_sum, on=["종목코드","종목명"], how="outer").merge(real_sum, on="종목코드", how="left")
for c in ["매입건수","매입액면","매입금액","매도건수","매도액면","매도금액","실현손익"]:
    SEC[c] = SEC[c].fillna(0)

# 종목별 이자수입 from journal: 종목코드 매칭
INT_SEC = J[J["대변계정"].isin([60501,60502,60503,60507])].groupby(["종목코드","대변계정과목명"]).agg(
    이자수입=("대변금액","sum")).reset_index()
INT_SEC = INT_SEC.groupby("종목코드")["이자수입"].sum().reset_index()
SEC = SEC.merge(INT_SEC, on="종목코드", how="left")
SEC["이자수입"] = SEC["이자수입"].fillna(0)

# 잔여 보유 평가액 (3/31)
H1_sec = H1.groupby(["종목코드","종목명"]).agg(_3m31_시가=("시가평가액","sum"), _3m31_손익=("손익","sum")).reset_index()
SEC = SEC.merge(H1_sec[["종목코드","_3m31_시가","_3m31_손익"]], on="종목코드", how="left")

SEC["종목총손익"] = SEC["실현손익"] + SEC["이자수입"]
SEC = SEC.sort_values("종목총손익", ascending=False)
SEC.to_csv(f"{OUT}/02_per_security.csv", index=False)
print(f"[2] 종목별: 종목수 = {len(SEC)}, 실현+이자 합계 = {SEC['종목총손익'].sum():,.0f}")

# ----------------------------------------------------------------------------
# 3) 자산유형별 분석
#   3/31 holdings 기준 자산유형 (구분) 매핑하고, 종목별 분석 결과를 합침
# ----------------------------------------------------------------------------
type_map = pd.concat([
    H1[["종목코드","구분"]].dropna(),
    H2[["종목코드","구분"]].dropna(),
]).drop_duplicates("종목코드")
# CP의 자산유형은 기업어음으로
cp_codes = CP["itms_code"].unique()
cp_type_df = pd.DataFrame({"종목코드": cp_codes, "구분": "기업어음(CP)"})
type_map = pd.concat([type_map, cp_type_df]).drop_duplicates("종목코드")

SEC_T = SEC.merge(type_map, on="종목코드", how="left")
SEC_T["구분"] = SEC_T["구분"].fillna("미분류")
ASSET = SEC_T.groupby("구분").agg(
    종목수=("종목코드","nunique"),
    매입금액=("매입금액","sum"), 매도금액=("매도금액","sum"),
    실현손익=("실현손익","sum"), 이자수입=("이자수입","sum"),
    총손익=("종목총손익","sum"),
).reset_index().sort_values("총손익", ascending=False)
ASSET.to_csv(f"{OUT}/03_per_asset_type.csv", index=False)
print(f"[3] 자산유형별: {len(ASSET)} types")

# ----------------------------------------------------------------------------
# 4) 레버리지 효과 - REPO 분석
#   - REPO지급이자 (51503) = 차입이자 비용
#   - REPO수수료 (51908)
#   - 자산수익률 vs 차입금리 spread
# ----------------------------------------------------------------------------
repo_int    = J[(J["차변계정"]==51503)]["차변금액"].sum()
repo_fee_d  = J[(J["차변계정"]==51908)]["차변금액"].sum()
repo_fee_c  = J[(J["대변계정"]==51908)]["대변금액"].sum()
repo_int_in = J[(J["대변계정"]==60507)]["대변금액"].sum()
repo_fee_net = repo_fee_d - repo_fee_c
repo_total_cost = repo_int + repo_fee_net - repo_int_in

# REPO 매도(차입) 잔액 평균 (3/31 holdings 차입합계로 근사)
borrow_balance = H1[H1["자산구분"]=="차입"]["시가평가액"].sum()

# 분개장의 REPO매도 누적 (24001 차변/대변)
repo_borrow_total = J[J["차변계정"]==24001]["차변금액"].sum()  # 차입 발생 누적
repo_repay_total  = J[J["대변계정"]==24001]["대변금액"].sum()  # 상환 누적

LEV = pd.DataFrame([{
    "REPO매도 누적차입": repo_borrow_total,
    "REPO매도 누적상환": repo_repay_total,
    "차입 평균잔액(3/31스냅샷)": borrow_balance,
    "REPO 지급이자(차입비용)": repo_int,
    "REPO 수수료(순)": repo_fee_net,
    "REPO 수입이자": repo_int_in,
    "레버리지 순비용": repo_total_cost,
}])
LEV.T.to_csv(f"{OUT}/04_leverage.csv", header=["금액"])
print(f"[4] 레버리지: REPO 누적차입 {repo_borrow_total:,.0f}, 순비용 {repo_total_cost:,.0f}")

# ----------------------------------------------------------------------------
# 5) 비용분석
# ----------------------------------------------------------------------------
EXP = []
EXP.append(["REPO 지급이자", repo_int, "차입(레버리지) 이자비용"])
EXP.append(["REPO 수수료(순)", repo_fee_net, "차입거래 수수료"])
EXP.append(["대차관련수수료", J[J["차변계정"]==51903]["차변금액"].sum(), "채권대차 관련"])
EXP.append(["채권평가보수", J[J["차변계정"]==51902]["차변금액"].sum(), "외부평가사 보수"])
EXP.append(["상장채권상환손실", J[J["차변계정"]==50201]["차변금액"].sum(), "매매실현손실(상장)"])
exp_50202_d = J[J["차변계정"]==50202]["차변금액"].sum()
exp_50202_c = J[J["대변계정"]==50202]["대변금액"].sum()
EXP.append(["비상장채권상환손실(순)", exp_50202_d - exp_50202_c, "매매실현손실(비상장)"])
EXP_df = pd.DataFrame(EXP, columns=["항목","금액","비고"])
EXP_df["비중%"] = EXP_df["금액"] / EXP_df["금액"].sum() * 100
EXP_df.to_csv(f"{OUT}/05_cost_analysis.csv", index=False)

REV = []
REV.append(["상장채권 이자수입", J[J["대변계정"]==60502]["대변금액"].sum() - J[J["차변계정"]==60502]["차변금액"].sum()])
REV.append(["비상장채권 이자수입", J[J["대변계정"]==60503]["대변금액"].sum() - J[J["차변계정"]==60503]["차변금액"].sum()])
REV.append(["현금수입이자(예금)", J[J["대변계정"]==60501]["대변금액"].sum() - J[J["차변계정"]==60501]["차변금액"].sum()])
REV.append(["상장채권 매매이익", J[J["대변계정"]==60201]["대변금액"].sum()])
REV.append(["비상장채권 매매이익", J[J["대변계정"]==60202]["대변금액"].sum()])
REV.append(["REPO 수입이자", J[J["대변계정"]==60507]["대변금액"].sum()])
REV_df = pd.DataFrame(REV, columns=["항목","금액"])
REV_df.to_csv(f"{OUT}/06_revenue.csv", index=False)

print("\n=== 비용 ===")
print(EXP_df.to_string(index=False))
print(f"비용합계: {EXP_df['금액'].sum():,.0f}")
print("\n=== 수익 ===")
print(REV_df.to_string(index=False))
print(f"수익합계: {REV_df['금액'].sum():,.0f}")
print(f"\n순손익 ≈ {REV_df['금액'].sum() - EXP_df['금액'].sum():,.0f}")

# ----------------------------------------------------------------------------
# 종합 요약
# ----------------------------------------------------------------------------
print("\n" + "="*70)
print("종합 요약")
print("="*70)
nav_3m31 = H1["순자산"].iloc[0]
nav_4m20 = H2["순자산"].iloc[0]
px_3m31 = H1["기준가"].iloc[0]
px_4m20 = H2["기준가"].iloc[0]
print(f"기준가: 1,000.00 (설정 25/10/22) → {px_3m31:.4f} (26/3/31) → {px_4m20:.4f} (26/4/20)")
print(f"누적수익률 (설정~04/20): {(px_4m20/1000-1)*100:.2f}%")
print(f"순자산: 11,330,000,000 (설정) → {nav_3m31:,.0f} (3/31) → {nav_4m20:,.0f} (4/20)")

SUMMARY = {
    "설정일": "2025-10-22",
    "분석기준일": "2026-04-22 (분개장 마감일)",
    "운용역": "손형철",
    "펀드코드": "ZD022",
    "설정원본": 11_330_000_000,
    "순자산_3m31": int(nav_3m31),
    "순자산_4m20": int(nav_4m20),
    "기준가_설정": 1000.0,
    "기준가_3m31": float(px_3m31),
    "기준가_4m20": float(px_4m20),
    "누적수익률_4m20": float(px_4m20/1000-1),
    "거래건수_총": int(len(ALL)),
    "거래건수_매입": int((ALL["방향"]=="매입").sum()),
    "거래건수_매도": int((ALL["방향"]=="매도").sum()),
    "실현손익_매매(거래원장+CP)": float(REAL["실현손익"].sum()),
    "이자수입_총": float(REV_df.loc[REV_df["항목"].str.contains("이자수입|수입이자"),"금액"].sum()),
    "매매이익_분개장": float(REV_df.loc[REV_df["항목"].str.contains("매매이익"),"금액"].sum()),
    "매매손실_분개장": float(EXP_df.loc[EXP_df["항목"].str.contains("상환손실"),"금액"].sum()),
    "REPO_지급이자": float(repo_int),
    "REPO_수수료_순": float(repo_fee_net),
    "수익총합": float(REV_df["금액"].sum()),
    "비용총합": float(EXP_df["금액"].sum()),
    "순손익": float(REV_df["금액"].sum() - EXP_df["금액"].sum()),
}
pd.Series(SUMMARY).to_csv(f"{OUT}/00_summary.csv", header=["값"])
print("\nFiles written to reports/")
for f in sorted(os.listdir(OUT)):
    if not os.path.isdir(f"{OUT}/{f}"):
        print(f"  - {f}")
