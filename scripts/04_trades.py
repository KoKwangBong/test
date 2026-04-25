"""Inspect trades and CP trades fully."""
import pandas as pd
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 280)
pd.set_option("display.max_colwidth", 32)

t = pd.read_csv("reports/staging/trades.csv")
print(f"\n=== 거래원장 (n={len(t)}) ===")
KEEP = ["처리일자","수도결제일자","종목코드","종목명","거래코드","거래코드명","매매처명",
        "액면금액","표면이율","매매수익률","매도단가","수수료","결제금액"]
print(t[KEEP].to_string())

print("\n--- 거래코드별 합계 ---")
print(t.groupby(["거래코드","거래코드명"]).agg(
    n=("액면금액","count"),
    액면합=("액면금액","sum"),
    결제금액합=("결제금액","sum"),
    수수료합=("수수료","sum"),
).to_string())

cp = pd.read_csv("reports/staging/cp_trades.csv")
print(f"\n\n=== CP거래내역 (n={len(cp)}) ===")
KEEP2 = ["proc_date","itms_code","itms_name","cash_kind_name","trpl_name","slby_name",
         "trns_code_name","srfc_inrt","slby_rnrt","face_amt","tot_rpym_amt","fee","trns_amt",
         "isue_date","rpym_date","issuco_name"]
print(cp[KEEP2].to_string())

print("\n--- CP slby_name별 합계 ---")
print(cp.groupby("slby_name").agg(
    n=("trns_amt","count"),
    총상환액=("tot_rpym_amt","sum"),
    거래액=("trns_amt","sum"),
    수수료=("fee","sum"),
).to_string())
