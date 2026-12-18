"""Answer the business questions from the analytics Parquet and draw charts. Usage: python scripts/analyze_results.py 2019 2020 2021"""
import glob, json, sys
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def load(table, root="data"):
    parts = []
    for f in glob.glob(f"{root}/analytics/{table}/year=*/*.parquet"):
        d = pd.read_parquet(f); d["year"] = f.split("year=")[1].split("/")[0]; parts.append(d)
    return pd.concat(parts, ignore_index=True)

years = sys.argv[1:] or ["2019", "2020", "2021"]
Path("docs/charts").mkdir(parents=True, exist_ok=True)
t = load("collisions_by_time"); c = load("collisions_by_conditions"); p = load("persons_by_user_age")
md = ["# Results from the real NCDB files", "", "Descriptive only: fatal and injury collisions, police-reported, no cause claims.", ""]

# Q1 fatal share by hour
h = t[t.year.isin(years)].dropna(subset=["collision_hour"]).groupby("collision_hour")[["collisions", "fatal_collisions"]].sum()
h["pct_fatal"] = (100 * h.fatal_collisions / h.collisions).round(2)
fig, ax = plt.subplots(figsize=(8, 4)); ax.bar(h.index, h.pct_fatal)
ax.set_xlabel("Hour of day"); ax.set_ylabel("% of collisions that are fatal")
ax.set_title(f"Fatal share by hour ({', '.join(years)} combined)"); fig.tight_layout(); fig.savefig("docs/charts/fatal_share_by_hour.png", dpi=130); plt.close(fig)
top = h.sort_values("pct_fatal", ascending=False).head(5)
md += ["## 1. Fatal share by hour (all years combined)", "", "Highest five hours:", "", top.reset_index().to_markdown(index=False), ""]

# Q2 weather x surface
w = c[c.year.isin(years)].groupby(["weather_label", "road_surface_label"])[["collisions", "fatal_collisions"]].sum().reset_index()
w = w[w.collisions >= 200]; w["pct_fatal"] = (100 * w.fatal_collisions / w.collisions).round(2)
md += ["## 2. Weather x road surface, groups with >= 200 collisions (top 10 by fatal share)", "", w.sort_values("pct_fatal", ascending=False).head(10).to_markdown(index=False), ""]

# Q3 killed by user type
u = p[p.year.isin(years)].groupby("user_type_label")[["person_records", "injured", "killed"]].sum()
u["pct_killed"] = (100 * u.killed / u.person_records).round(2)
u = u.sort_values("killed", ascending=False)
fig, ax = plt.subplots(figsize=(8, 4)); ax.barh(u.index[::-1], u.killed[::-1])
ax.set_xlabel("Persons killed"); ax.set_title(f"Fatalities by road user type ({', '.join(years)} combined)"); fig.tight_layout()
fig.savefig("docs/charts/killed_by_user_type.png", dpi=130); plt.close(fig)
md += ["## 3. Persons killed by road user type", "", u.reset_index().to_markdown(index=False), ""]

# Q4 age unknown by user type
a = p[p.year.isin(years)].copy(); a["unk"] = a.person_records.where(a.age_band == "Unknown", 0)
g = a.groupby("user_type_label")[["unk", "person_records"]].sum(); g["pct_age_unknown"] = (100 * g.unk / g.person_records).round(1)
md += ["## 4. Share of records with unknown age, by road user type", "", g[["pct_age_unknown"]].sort_values("pct_age_unknown", ascending=False).reset_index().to_markdown(index=False), ""]

# Q5 per-year totals + data-quality rates
rows = []; rates = {}
for y in years:
    s = json.load(open(f"data/run_logs/summary_{y}.json"))
    rows.append({"year": y, "source_rows": s["source_rows"], "rejected": s["rejected_rows"], "collisions": s["collisions"],
                 "agg_total": int(t[t.year == y].collisions.sum()), "killed_persons": int(p[p.year == y].killed.sum())})
    rates[y] = s["status_rates_pct"]
md += ["## 5. Reconciliation and killed persons per year", "", "agg_total must equal collisions.", "", pd.DataFrame(rows).to_markdown(index=False), "",
       "Compare killed_persons with Transport Canada's published fatalities for the same year and document any gap (not done here).", ""]

# chart: share of unknown / other / not applicable by field for latest year
y = years[-1]; r = rates[y]
df = pd.DataFrame({f: {k: v for k, v in d.items() if k != "missing"} for f, d in r.items()}).T.fillna(0)
df["total"] = df.sum(axis=1); df = df.sort_values("total")
df.drop(columns="total").plot(kind="barh", stacked=True, figsize=(9, 6)); plt.xlabel(f"% of records ({y})")
plt.title(f"Special-code share by field, {y}"); plt.tight_layout(); plt.savefig("docs/charts/special_code_share_by_field.png", dpi=130); plt.close()
md += [f"## 6. Special-code rates by field, {y}", "", df.round(1).reset_index().rename(columns={"index": "field"}).to_markdown(index=False), ""]
Path("docs/results.md").write_text("\n".join(md))
print("\n".join(md))
