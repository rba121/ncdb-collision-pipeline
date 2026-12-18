"""Profile one NCDB file BEFORE building on it. Usage: python ingestion/profile_year.py FILE [encoding]"""
import sys
import pandas as pd
CODES = {"unknown": ["U", "UU", "UUUU"], "not_provided": ["X", "XX", "XXXX"],
         "other": ["Q", "QQ"], "not_applicable": ["N", "NN", "NNNN"]}
def main(path, encoding="utf-8"):
    df = pd.read_csv(path, dtype=str, encoding=encoding, keep_default_na=False)
    cols = df.columns.tolist()
    case, veh, per = cols[-1], cols[12], cols[15]
    print(f"{len(df)} rows, {len(cols)} columns\n{cols}")
    blocks = (df[case] != df[case].shift()).sum()
    print(f"distinct cases: {df[case].nunique()} | contiguous blocks: {blocks}")
    for c in cols[:12]:
        varies = (df.groupby(case)[c].nunique() > 1).sum()
        if varies:
            print(f"collision column {c} varies inside {varies} cases")
    print("rows sharing (case, vehicle id, person id):", df.duplicated([case, veh, per], keep=False).sum())
    for name, vals in CODES.items():
        rates = {c: float(round(df[c].isin(vals).mean() * 100, 1)) for c in cols if df[c].isin(vals).any()}
        print(name, rates)
    print("sample distinct values (first 12 cols):")
    for c in cols[:12]:
        print(" ", c, sorted(df[c].unique())[:30])
    print("C_CASE length set:", sorted(df[case].str.len().unique()))
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "utf-8")
