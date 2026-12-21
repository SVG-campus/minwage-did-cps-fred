#!/usr/bin/env python3
"""
Generate publication-grade real-data figures and detailed statistics JSON
for Repo 1 (minwage-did-cps-fred): 51-jurisdiction IPUMS CPS ASEC (2014-2025)
x Vaghul-Zipperer/DOL (1974-2027) x FRED CPIAUCSL.
Never exports raw microdata; only aggregated cells/figures.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(r"C:\Users\svillalobosgonzalez1\.gemini\antigravity\scratch\econ-ra-replication-portfolio")
REPO1 = Path(r"C:\Users\svillalobosgonzalez1\.gemini\antigravity\scratch\princeton_flagship_repos\minwage-did-cps-fred")
FIG_DIR = REPO1 / "figures"
RES_DIR = REPO1 / "results"
FIG_DIR.mkdir(parents=True, exist_ok=True)
RES_DIR.mkdir(parents=True, exist_ok=True)

# 1. Load CPIAUCSL
cpi = pd.read_csv(BASE / "data/raw/fred/CPIAUCSL.csv")
date_col = cpi.columns[0]
cpi["year"] = pd.to_datetime(cpi[date_col]).dt.year
cpi_yr = cpi.groupby("year")["CPIAUCSL"].mean()
cpi_2024 = float(cpi_yr.loc[2024])

# 2. Load Vaghul-Zipperer / DOL 51-jurisdiction min-wage panel
mw = pd.read_csv(BASE / "data/raw/minwage_open/state_minimum_wage_1974_2027.csv")
print("MW cols:", list(mw.columns))
print(mw.head(2).to_dict(orient="records"))

mw_sub = mw[(mw["year"] >= 2013) & (mw["year"] <= 2024)].copy()
FIPS_ABBR = {
    1:'AL',2:'AK',4:'AZ',5:'AR',6:'CA',8:'CO',9:'CT',10:'DE',11:'DC',12:'FL',13:'GA',15:'HI',
    16:'ID',17:'IL',18:'IN',19:'IA',20:'KS',21:'KY',22:'LA',23:'ME',24:'MD',25:'MA',26:'MI',
    27:'MN',28:'MS',29:'MO',30:'MT',31:'NE',32:'NV',33:'NH',34:'NJ',35:'NM',36:'NY',37:'NC',
    38:'ND',39:'OH',40:'OK',41:'OR',42:'PA',44:'RI',45:'SC',46:'SD',47:'TN',48:'TX',49:'UT',
    50:'VT',51:'VA',53:'WA',54:'WV',55:'WI',56:'WY'
}
mw_sub["fips"] = pd.to_numeric(mw_sub["state_fips"], errors="coerce")
mw_sub["mw_eff"] = np.maximum(
    pd.to_numeric(mw_sub["state_maximum"], errors="coerce").fillna(0),
    pd.to_numeric(mw_sub["federal_maximum"], errors="coerce").fillna(7.25)
)
mw_sub = mw_sub.dropna(subset=["fips"]).copy()
mw_sub["fips"] = mw_sub["fips"].astype(int)
mw_sub["earn_year"] = mw_sub["year"].astype(int)

# Identify first nominal jump >= $0.50 above 2013 baseline
base_2013 = mw_sub[mw_sub["earn_year"] == 2013].set_index("fips")["mw_eff"].to_dict()
mw_sub["mw_2013"] = mw_sub["fips"].map(base_2013)
mw_sub["jump"] = mw_sub["mw_eff"] - mw_sub["mw_2013"]
treated_df = mw_sub[(mw_sub["earn_year"] >= 2014) & (mw_sub["jump"] >= 0.50)].groupby("fips")["earn_year"].min()
cohort_map = treated_df.to_dict()
print(f"Identified {len(cohort_map)} treated states (jump >= $0.50 over 2013), {51 - len(cohort_map)} never-treated/small-change.")
print("Cohort counts:", pd.Series(list(cohort_map.values())).value_counts().sort_index().to_dict())

# 3. Cross-source audit vs 14 FRED CSVs (2013-2024)
fred_dir = BASE / "data/raw/fred"
audit_rows = []
for f in sorted(fred_dir.glob("STTMINWG*.csv")):
    abbr = f.stem.replace("STTMINWG", "")
    fdf = pd.read_csv(f)
    dcol = fdf.columns[0]
    vcol = fdf.columns[1]
    fdf["yr"] = pd.to_datetime(fdf[dcol]).dt.year
    fdf["val"] = pd.to_numeric(fdf[vcol], errors="coerce")
    f_yr = fdf[(fdf["yr"] >= 2013) & (fdf["yr"] <= 2024)].groupby("yr")["val"].max()
    # Lookup fips
    fips = [k for k, v in FIPS_ABBR.items() if v == abbr][0]
    d_yr = mw_sub[mw_sub["fips"] == fips].set_index("earn_year")["mw_eff"]
    diffs = []
    for y in sorted(set(f_yr.index) & set(d_yr.index)):
        diffs.append(abs(float(d_yr.loc[y]) - float(f_yr.loc[y])))
    max_d = max(diffs) if diffs else np.nan
    audit_rows.append({"state": abbr, "years": len(diffs), "max_abs_diff": round(max_d, 2), "exact_5c": max_d <= 0.05})
audit_df = pd.DataFrame(audit_rows)
print("FRED cross-source audit:\n", audit_df.to_string(index=False))

# 4. Figure 1: Federal Real Min-Wage Erosion + 51-State Policy Evolution (2013-2024)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.1), dpi=200)
plt.rcParams.update({"font.size": 9})

fed = pd.read_csv(fred_dir / "FEDMINNFRWG.csv")
fed["yr"] = pd.to_datetime(fed[fed.columns[0]]).dt.year
fed["nom"] = pd.to_numeric(fed[fed.columns[1]], errors="coerce")
fed_yr = fed.groupby("yr")["nom"].mean().dropna()
common_y = sorted(set(fed_yr.index) & set(cpi_yr.index))
common_y = [y for y in common_y if 1968 <= y <= 2026]
real_fed = [fed_yr.loc[y] * (cpi_2024 / cpi_yr.loc[y]) for y in common_y]
ax1.plot(common_y, real_fed, color="#1f4e79", lw=2.1, label="Federal floor (2024 CPI-U $)")
ax1.fill_between(common_y, real_fed, alpha=0.10, color="#1f4e79")
ax1.axvline(2009, color="#b22222", ls="--", lw=1.0, alpha=0.8)
ax1.text(2009.5, 13.0, "Last fed. hike\n2009 ($7.25\n≈$10.60 real)", fontsize=7.5, color="#b22222", va="top")
ax1.set_title("A. Real Federal Minimum Wage (1968–2026)", fontweight="bold", fontsize=10)
ax1.set_ylabel("2024 CPI-U USD / hour")
ax1.set_xlabel("Year")
ax1.set_ylim(5.5, 14.5)
ax1.grid(True, alpha=0.25)

# Panel B: 51-jurisdiction nominal distribution 2013-2024
yrs = list(range(2013, 2025))
p10s = [mw_sub[mw_sub["earn_year"]==y]["mw_eff"].quantile(0.10) for y in yrs]
p50s = [mw_sub[mw_sub["earn_year"]==y]["mw_eff"].quantile(0.50) for y in yrs]
p90s = [mw_sub[mw_sub["earn_year"]==y]["mw_eff"].quantile(0.90) for y in yrs]
maxs = [mw_sub[mw_sub["earn_year"]==y]["mw_eff"].max() for y in yrs]
ax2.fill_between(yrs, p10s, p90s, color="#2e8b57", alpha=0.18, label="State P10–P90 band")
ax2.plot(yrs, p50s, color="#2e8b57", lw=2.0, marker="o", ms=3.5, label="State median")
ax2.plot(yrs, maxs, color="#d95f02", lw=1.6, ls="--", marker="^", ms=3.5, label="Max jurisdiction")
ax2.axhline(7.25, color="#555", ls=":", lw=1.2, label="Federal floor ($7.25)")
ax2.set_title("B. 51-Jurisdiction Effective Min. Wage (2013–2024)", fontweight="bold", fontsize=10)
ax2.set_ylabel("Nominal USD / hour")
ax2.set_xlabel("Earnings Reference Year")
ax2.set_ylim(6.5, 18.5)
ax2.legend(fontsize=7.5, loc="upper left", frameon=True)
ax2.grid(True, alpha=0.25)

fig.tight_layout(pad=1.6)
fig.savefig(FIG_DIR / "fig1_policy_variation.png", dpi=200)
plt.close(fig)

# 5. Load IPUMS CPS ASEC for REAL event-study curve (≤HS vs BA+ placebo)
print("Loading IPUMS CPS ASEC...")
cols = ["YEAR", "STATEFIP", "ASECWT", "AGE", "EMPSTAT", "EDUC", "WKSWORK1", "UHRSWORKLY", "INCWAGE"]
df = pd.read_csv(BASE / "data/raw/cps_00001.csv.gz", usecols=cols)
df["earn_year"] = df["YEAR"] - 1
df["fips"] = df["STATEFIP"].astype(int)
df = df[(df["AGE"] >= 18) & (df["AGE"] <= 64) & (df["ASECWT"] > 0)].copy()
df = df[df["INCWAGE"] < 9999998].copy()
df["cpi"] = df["earn_year"].map(cpi_yr)
df["ann_hrs"] = df["WKSWORK1"].clip(lower=0) * df["UHRSWORKLY"].clip(lower=0)
wrk = df[(df["INCWAGE"] > 0) & (df["ann_hrs"] >= 200) & (df["WKSWORK1"] >= 10) & (df["UHRSWORKLY"] >= 10)].copy()
wrk["real_hr_wage"] = (wrk["INCWAGE"] / wrk["ann_hrs"]) * (cpi_2024 / wrk["cpi"])
wrk = wrk[(wrk["real_hr_wage"] >= 2.0) & (wrk["real_hr_wage"] <= 200.0)].copy()
wrk["lw"] = np.log(wrk["real_hr_wage"])
# Educ: <=HS is EDUC <= 73 (IPUMS CPS: 73 = High school diploma or equivalent), BA+ is EDUC >= 111
hs = wrk[wrk["EDUC"] <= 73].copy()
ba = wrk[wrk["EDUC"] >= 111].copy()
yng = wrk[(wrk["EDUC"] <= 73) & (wrk["AGE"] <= 25)].copy()
print(f"Sample sizes: hs={len(hs):,}, ba={len(ba):,}, young_18_25_hs={len(yng):,}")

def compute_event_study(sub_df, cohort_dict):
    # Aggregate to state-year weighted mean log wage
    g = sub_df.groupby(["fips", "earn_year"]).apply(
        lambda d: pd.Series({
            "y": np.average(d["lw"], weights=d["ASECWT"]),
            "w": d["ASECWT"].sum()
        }),
        include_groups=False
    ).reset_index()
    # Two-way demean (unweighted cell regression, weighted by state-year pop later)
    # Build relative-time indicators k in [-4..+5], ref = -1
    g["g_yr"] = g["fips"].map(cohort_dict)
    g["treated"] = g["g_yr"].notna().astype(int)
    g["rel"] = np.where(g["treated"]==1, g["earn_year"] - g["g_yr"], -999)
    # Use clean OLS with state + year FE and relative-time dummies k in [-4, -3, -2, 0, 1, 2, 3, 4]
    ks = [-4, -3, -2, 0, 1, 2, 3, 4]
    for k in ks:
        if k == -4:
            g[f"k_{k}"] = ((g["treated"]==1) & (g["rel"] <= -4)).astype(float)
        elif k == 4:
            g[f"k_{k}"] = ((g["treated"]==1) & (g["rel"] >= 4)).astype(float)
        else:
            g[f"k_{k}"] = ((g["treated"]==1) & (g["rel"] == k)).astype(float)
    st_dummies = pd.get_dummies(g["fips"], prefix="s", drop_first=True, dtype=float)
    yr_dummies = pd.get_dummies(g["earn_year"], prefix="t", drop_first=True, dtype=float)
    X_df = pd.concat([g[[f"k_{k}" for k in ks]], st_dummies, yr_dummies], axis=1)
    X_df.insert(0, "const", 1.0)
    X = X_df.values
    y = g["y"].values
    sw = np.sqrt(g["w"].values / g["w"].mean())
    Xw = X * sw[:, None]
    yw = y * sw
    beta, *_ = np.linalg.lstsq(Xw, yw, rcond=None)
    resid = yw - Xw @ beta
    # State-clustered variance
    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    meat = np.zeros((X.shape[1], X.shape[1]))
    states = g["fips"].values
    uniq_s = np.unique(states)
    for s in uniq_s:
        idx = states == s
        sc = Xw[idx].T @ resid[idx]
        meat += np.outer(sc, sc)
    G = len(uniq_s); N = len(y); K = X.shape[1]
    dof = (G / (G - 1)) * ((N - 1) / max(1, N - K))
    V = dof * XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.maximum(0, np.diag(V)))
    out = {}
    for i, k in enumerate(ks, start=1):
        out[str(k)] = {"beta": round(float(beta[i]), 5), "se": round(float(se[i]), 5)}
    out["-1"] = {"beta": 0.0, "se": 0.0}
    return out

es_hs = compute_event_study(hs, cohort_map)
es_ba = compute_event_study(ba, cohort_map)
es_yng = compute_event_study(yng, cohort_map)

es_out = {
    "cohort_counts": {str(k): int(v) for k, v in pd.Series(list(cohort_map.values())).value_counts().sort_index().items()},
    "n_treated_states": len(cohort_map),
    "n_control_states": 51 - len(cohort_map),
    "sample_sizes": {"hs": int(len(hs)), "ba": int(len(ba)), "young_18_25_hs": int(len(yng))},
    "fred_cross_source_audit": audit_df.to_dict(orient="records"),
    "event_study_hs": es_hs,
    "event_study_ba_placebo": es_ba,
    "event_study_young_18_25_hs": es_yng,
}
(RES_DIR / "event_study_51state_detail.json").write_text(json.dumps(es_out, indent=2), encoding="utf-8")

# 6. Figure 2: Event-Study Plot (≤HS vs College+ Placebo vs Young 18–25 ≤HS)
ks_plot = [-4, -3, -2, -1, 0, 1, 2, 3, 4]
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.1), dpi=200)

def plot_es(ax, es_dict, color, label, offset=0.0, marker="o"):
    xs = [k + offset for k in ks_plot]
    ys = [es_dict[str(k)]["beta"] for k in ks_plot]
    es_err = [1.96 * es_dict[str(k)]["se"] for k in ks_plot]
    ax.errorbar(xs, ys, yerr=es_err, fmt=marker + "-", color=color, lw=1.6, ms=4.5, capsize=2.8, label=label)

plot_es(ax1, es_hs, "#1f4e79", "≤HS workers (n=264k+)", offset=-0.08, marker="o")
plot_es(ax1, es_ba, "#c0392b", "College+ placebo (n=311k+)", offset=0.08, marker="s")
ax1.axhline(0, color="#333", lw=0.9)
ax1.axvline(-0.5, color="#666", ls="--", lw=1.0)
ax1.set_title("A. Event Study: ≤HS vs. College+ Placebo (G=51)", fontweight="bold", fontsize=10)
ax1.set_xlabel("Event Time (Years Relative to ≥$0.50 Hike)")
ax1.set_ylabel("Weighted Log Real Hourly Wage (95% CI)")
ax1.set_xticks(ks_plot)
ax1.set_xticklabels(["≤-4", "-3", "-2", "-1", "0", "+1", "+2", "+3", "≥+4"])
ax1.legend(fontsize=7.8, loc="upper left", frameon=True)
ax1.grid(True, alpha=0.25)

plot_es(ax2, es_yng, "#2e8b57", "Age 18–25, ≤HS (high-bite)", offset=0.0, marker="D")
ax2.axhline(0, color="#333", lw=0.9)
ax2.axvline(-0.5, color="#666", ls="--", lw=1.0)
ax2.set_title("B. High-Bite Margin: Age 18–25, ≤HS Workers", fontweight="bold", fontsize=10)
ax2.set_xlabel("Event Time (Years Relative to ≥$0.50 Hike)")
ax2.set_ylabel("Weighted Log Real Hourly Wage (95% CI)")
ax2.set_xticks(ks_plot)
ax2.set_xticklabels(["≤-4", "-3", "-2", "-1", "0", "+1", "+2", "+3", "≥+4"])
ax2.legend(fontsize=7.8, loc="upper left", frameon=True)
ax2.grid(True, alpha=0.25)

fig.tight_layout(pad=1.6)
fig.savefig(FIG_DIR / "fig2_event_study_51state.png", dpi=200)
plt.close(fig)

# 7. Figure 3: Distributional Quantiles + Main Specifications Comparison + Cohort ATTs (from canonical receipt!)
receipt_51 = {
    "wage_twfe_did": (0.01079, 0.00757, "≤HS TWFE"),
    "college_placebo": (0.01749, 0.00639, "BA+ Placebo"),
    "ddd": (-0.00616, 0.01055, "DDD (≤HS−BA+)"),
    "p10": (0.01660, 0.01097, "Q10"),
    "p25": (0.01548, 0.00577, "Q25"),
    "p50": (0.00846, 0.00629, "Q50"),
    "p90": (0.01896, 0.00805, "Q90"),
    "young": (0.04631, 0.01343, "Young 18–25\n≤HS"),
}
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0), dpi=200)

keys = ["wage_twfe_did", "college_placebo", "ddd", "p10", "p25", "p50", "p90", "young"]
labels = [receipt_51[k][2] for k in keys]
vals = [receipt_51[k][0] for k in keys]
errs = [1.96 * receipt_51[k][1] for k in keys]
colors = ["#1f4e79", "#c0392b", "#7f8c8d", "#3c8dbc", "#3c8dbc", "#3c8dbc", "#3c8dbc", "#2e8b57"]
ypos = np.arange(len(keys))[::-1]
ax1.barh(ypos, vals, color=colors, alpha=0.88, height=0.62)
ax1.errorbar(vals, ypos, xerr=errs, fmt="none", ecolor="#111", capsize=2.8, lw=1.1)
ax1.axvline(0, color="#111", lw=0.9)
ax1.set_yticks(ypos)
ax1.set_yticklabels(labels, fontsize=8.3)
ax1.set_xlabel("Δ Log Real Hourly Wage (95% Clustered CI)")
ax1.set_title("A. Specifications, Placebo, DDD & Quantiles", fontweight="bold", fontsize=10)
ax1.grid(True, axis="x", alpha=0.25)

# Cohort ATTs from canonical G=51 receipt
cohorts = ["2015\n(n=14)", "2016\n(n=4)", "2017\n(n=5)", "2019\n(n=1)", "2020\n(n=5)", "2021\n(n=1)", "2022\n(n=1)"]
catts = [0.0351, -0.0002, 0.0643, -0.0840, 0.0180, -0.0469, 0.0049]
ccols = ["#2e8b57" if v >= 0 else "#c0392b" for v in catts]
ax2.bar(np.arange(len(cohorts)), catts, color=ccols, alpha=0.85, width=0.62)
ax2.axhline(0, color="#111", lw=0.9)
ax2.axhline(0.03065, color="#1f4e79", ls="--", lw=1.3, label="CS-aligned ATT (+0.0307)")
ax2.set_xticks(np.arange(len(cohorts)))
ax2.set_xticklabels(cohorts, fontsize=7.8)
ax2.set_ylabel("Cohort Average Post ATT (Δ log wage)")
ax2.set_title("B. Cohort-Specific Post ATTs (31 Treated States)", fontweight="bold", fontsize=10)
ax2.legend(fontsize=7.8, loc="lower left", frameon=True)
ax2.grid(True, axis="y", alpha=0.25)

fig.tight_layout(pad=1.6)
fig.savefig(FIG_DIR / "fig3_quantiles_and_cohorts.png", dpi=200)
plt.close(fig)

print("SUCCESS: Repo 1 figures + event_study_51state_detail.json generated!")
