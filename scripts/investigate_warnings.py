"""Reproduce the evidence behind the vehicle-count and '*' warnings. Usage: python scripts/investigate_warnings.py
Reads data/curated/*/year=YYYY and data/raw/ncdb/year=YYYY (run `make run` first)."""
import pandas as pd

YEARS = {"2019": "utf-8", "2020": "utf-8", "2021": "windows-1252"}
L = lambda t, y: pd.read_parquet(f"data/curated/{t}/year={y}")

print("== 1. Declared (C_VEHS) vs observed (distinct vehicle ids in person rows)")
for y in YEARS:
    c, p = L("collisions", y), L("persons", y)
    ok = c.vehicles_declared.notna() & (c.vehicles_declared < 99)
    m = c[ok & (c.vehicles_declared != c.vehicles_observed)]
    pos = m[m.vehicles_declared > m.vehicles_observed]
    ids = (p[p.vehicle_kind == "vehicle"].assign(v=lambda d: d.vehicle_ref.astype(int))
           .groupby("case_id").v.agg(lambda s: sorted(set(s))))
    none_seen = int((pos.vehicles_observed == 0).sum())
    contiguous = int(pos.case_id.map(lambda k: k in ids.index and max(ids[k]) == len(ids[k])).sum())
    uninj = p.assign(u=p.injury_severity == 1).groupby("case_id").u.sum()
    print(f"{y}: mismatches {len(m)} ({100*len(m)/len(c):.2f}% of {len(c)}) | declared>observed {len(pos)} "
          f"(of which +1: {int((pos.vehicles_declared - pos.vehicles_observed == 1).sum())}) | "
          f"declared<observed {len(m)-len(pos)} | positive cases: no vehicle id seen at all {none_seen}, ids 1..n with no gap {contiguous}")
    print(f"      uninjured persons overall {100*(p.injury_severity==1).mean():.1f}% | positive-gap collisions with NO uninjured person "
          f"{100*(uninj[pos.case_id]==0).mean():.0f}% vs {100*(uninj[~uninj.index.isin(pos.case_id)]==0).mean():.0f}% elsewhere")

print("\n== 2. Undocumented vehicle id / vehicle count values in the RAW files")
cols = ["C_YEAR","C_MNTH","C_WDAY","C_HOUR","C_SEV","C_VEHS","C_CONF","C_RCFG","C_WTHR","C_RSUR","C_RALN","C_TRAF",
        "V_ID","V_TYPE","V_YEAR","P_ID","P_SEX","P_AGE","P_PSN","P_ISEV","P_SAFE","P_USER","C_CASE"]
for y, enc in YEARS.items():
    r = pd.read_csv(f"data/raw/ncdb/year={y}/ncdb_{y}.csv", dtype=str, encoding=enc, keep_default_na=False)
    r.columns = cols
    badid = r.V_ID[~r.V_ID.str.match(r"^(0?[1-9]|[1-9][0-9]|UU)$")].value_counts().to_dict()
    badveh = r.C_VEHS[r.C_VEHS.str.startswith("*")].value_counts().to_dict()
    odd = r[r.V_ID.isin(badid) | r.C_VEHS.isin(badveh)]
    print(f"{y}: V_ID outside the dictionary {badid} | C_VEHS asterisks {badveh} | "
          f"{len(odd)} rows in {odd.C_CASE.nunique()} collisions | rows with real V_TYPE: "
          f"{100*(~odd.V_TYPE.isin(['NN','UU','QQ'])).mean() if len(odd) else 0:.0f}%")
