"""Inspect holdings (자산명세) for 03/31 and 04/20."""
import pandas as pd
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 260)
pd.set_option("display.max_colwidth", 30)

KEEP = [
    "처리일자", "자산구분", "자산구별코드명", "구분", "발행기관명",
    "종목코드", "종목명", "주수/계약수/액면", "취득가", "행사가격/종가",
    "손익", "장부평가액", "시가평가액", "발행일자", "상환일자", "최종매입일자",
    "표면%", "적용%", "매입%", "듀레이션", "수정듀레이션", "최종등급",
    "적용단가", "종목비(순)", "수익률", "종목비",
    "순자산", "기준가", "매매처명", "미수이자", "선급비용",
]

for d in ["0331", "0420"]:
    print(f"\n{'='*100}\nHOLDINGS {d}\n{'='*100}")
    df = pd.read_csv(f"reports/staging/holdings_{d}.csv")
    print(f"shape={df.shape}")
    print(f"순자산 = {df['순자산'].iloc[0]:,.0f}")
    print(f"기준가 = {df['기준가'].iloc[0]:,.4f}")
    sub = df[KEEP].copy()
    print(sub.to_string())
    print(f"\n자산구분 합계:")
    print(df.groupby("자산구분").agg({"시가평가액":"sum","장부평가액":"sum","손익":"sum","미수이자":"sum"}).to_string())
    print(f"\n구분 분포:")
    print(df.groupby("구분").agg({"시가평가액":"sum","손익":"sum"}).to_string())
