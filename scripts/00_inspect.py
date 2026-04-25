"""Inspect file structure - read first sheets and show columns/sample rows."""
import os
import sys
import pandas as pd

DATA = "/home/user/test/data"

files = sorted(os.listdir(DATA))
for f in files:
    path = os.path.join(DATA, f)
    print(f"\n{'='*80}\nFILE: {f}\n{'='*80}")
    try:
        # Try xlsx first
        if f.endswith(".xlsx"):
            xl = pd.ExcelFile(path, engine="openpyxl")
        else:
            # Old xls binary - try xlrd
            try:
                xl = pd.ExcelFile(path, engine="xlrd")
            except Exception as e1:
                # Maybe HTML disguised as xls
                print(f"  xlrd failed: {e1}")
                try:
                    dfs = pd.read_html(path)
                    print(f"  read_html: {len(dfs)} tables")
                    for i, df in enumerate(dfs[:2]):
                        print(f"  Table {i}: shape={df.shape}")
                        print(df.head(3).to_string())
                except Exception as e2:
                    print(f"  read_html failed: {e2}")
                continue
        print(f"  Sheets: {xl.sheet_names}")
        for s in xl.sheet_names[:3]:
            df = xl.parse(s, nrows=5)
            print(f"  Sheet '{s}': shape head={df.shape}, cols={list(df.columns)[:15]}")
    except Exception as e:
        print(f"  ERROR: {e}")
