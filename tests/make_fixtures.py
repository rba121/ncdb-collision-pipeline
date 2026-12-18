"""Slice a few REAL collisions out of the raw NCDB files into tests/fixtures/ (public data, OGL-Canada).
Run once: python tests/make_fixtures.py   (needs data/raw/ncdb/year=YYYY/ populated)"""
import pandas as pd

def load(y, enc):
    return pd.read_csv(f"data/raw/ncdb/year={y}/ncdb_{y}.csv", dtype=str, encoding=enc, keep_default_na=False)

def pick(df, mask_cases, first=8):
    case = df.columns[-1]
    cases = list(dict.fromkeys(df[case].head(2000)))[:first] + mask_cases
    cases = list(dict.fromkeys(cases))
    return df[df[case].isin(cases)]

d20 = load("2020", "utf-8"); case = "C_CASE"
dup_case = d20[d20.duplicated(keep=False)][case].iloc[0]                      # case with identical full rows
star_veh = d20[d20.C_VEHS == "**"][case].iloc[0]                             # '**' in C_VEHS
star_id = d20[d20.V_ID == "*"][case].iloc[0]                                 # '*' in V_ID
conflict = d20.groupby(case)["C_VEHS"].nunique(); conflict = conflict[conflict > 1].index[0]
fatal = d20[d20.C_SEV == "1"][case].iloc[0]
pick(d20, [dup_case, star_veh, star_id, conflict, fatal]).to_csv("tests/fixtures/real_2020.csv", index=False)
d19 = load("2019", "utf-8")
pick(d19, [], first=6).to_csv("tests/fixtures/real_2019.csv", index=False)
d21 = load("2021", "latin-1")
pick(d21, [], first=6).to_csv("tests/fixtures/real_2021_fr.csv", index=False, encoding="latin-1")
print({"dup_case": dup_case, "star_veh": star_veh, "star_id": star_id, "conflict": conflict, "fatal": fatal})
