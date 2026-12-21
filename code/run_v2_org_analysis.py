#!/usr/bin/env python3
"""
v2.0 CPS ORG (MISH 4 & 8, 2014-2025, 4.14M rows) x Vaghul-Zipperer/DOL 51-Jurisdiction
Minimum-Wage Panel x FRED CPIAUCSL.
- Uses direct self-reported HOURWAGE (PAIDHOUR == 2) — ZERO division bias!
- Isolates high-bite industries via IND1990:
    * Eating & drinking places (641)
    * Retail trade core (580-691) / Grocery & dept stores (591, 601)
    * Hotels & motels (762)
- Runs:
    1) Weighted TWFE DiD + State-Clustered SE + Webb 6-pt Wild-Cluster Bootstrap (B=999)
    2) College+ (BA+, non-food/retail) Placebo Falsifier
    3) Saturated 51-State DDD: (Food/Retail <=HS) vs (BA+ non-food) absorbing ALL alpha_{st}
    4) Formal Callaway & Sant'Anna (2021) group-time ATT(g,t) + multiplier bootstrap SEs (B=999)
    5) Event study k in [-4..+4] (Food/Retail direct hourly wage vs BA+ placebo)
    6) Direct hourly-wage bite / bunching share within [$0, +$1.00] above state min wage
    7) Extensive margin (employment rate) & intensive margin (UHRSWORKT)
    8) Publication-grade v2.0 figures!
Never exports raw microdata; only aggregated receipts and figures.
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

rng = np.random.default_rng(42)

# 1. Load monthly CPIAUCSL (match exact YEAR-MONTH!)
cpi = pd.read_csv(BASE / "data/raw/fred/CPIAUCSL.csv")
dcol = cpi.columns[0]
cpi["dt"] = pd.to_datetime(cpi[dcol])
cpi["YEAR"] = cpi["dt"].dt.year
cpi["MONTH"] = cpi["dt"].dt.month
cpi_ym = cpi.groupby(["YEAR", "MONTH"])["CPIAUCSL"].mean().to_dict()
cpi_yr = cpi.groupby("YEAR")["CPIAUCSL"].mean().to_dict()
cpi_2024 = float(cpi_yr[2024])

# 2. Load Vaghul-Zipperer / DOL 51-jurisdiction panel (2014-2025)
mw = pd.read_csv(BASE / "data/raw/minwage_open/state_minimum_wage_1974_2027.csv")
mw = mw[(mw["year"] >= 2013) & (mw["year"] <= 2025)].copy()
mw["fips"] = mw["state_fips"].astype(int)
mw["mw_eff"] = np.maximum(
    pd.to_numeric(mw["state_maximum"], errors="coerce").fillna(0),
    pd.to_numeric(mw["federal_maximum"], errors="coerce").fillna(7.25)
)
# Treatment cohort = first year >= 2015 with cumulative jump >= $0.50 over 2014 baseline
base_2014 = mw[mw["year"] == 2014].set_index("fips")["mw_eff"].to_dict()
mw["jump14"] = mw["mw_eff"] - mw["fips"].map(base_2014)
cohort_map = mw[(mw["year"] >= 2015) & (mw["jump14"] >= 0.50)].groupby("fips")["year"].min().to_dict()
mw_lookup = mw.set_index(["fips", "year"])["mw_eff"].to_dict()
print(f"51-state panel (2014-2025): {len(cohort_map)} treated, {51 - len(cohort_map)} clean controls.")
print("Cohorts:", pd.Series(list(cohort_map.values())).value_counts().sort_index().to_dict())

# 3. Load CPS ORG (MISH 4 & 8, 2014-2025, 4.14M rows)
print("Loading cps_00002.csv.gz (4.14M rows)...")
cols = ["YEAR", "MONTH", "STATEFIP", "AGE", "EMPSTAT", "EDUC", "IND1990",
        "UHRSWORKT", "EARNWT", "HOURWAGE", "PAIDHOUR", "EARNWEEK"]
df = pd.read_csv(BASE / "data/raw/cps_00002.csv.gz", usecols=cols)
df["fips"] = df["STATEFIP"].astype(int)
df = df[(df["AGE"] >= 18) & (df["AGE"] <= 64) & (df["EARNWT"] > 0)].copy()

# Map exact monthly CPI (fallback to annual if 2025 late month missing)
cpi_vals = [cpi_ym.get((int(y), int(m)), cpi_yr.get(int(y), cpi_2024)) for y, m in zip(df["YEAR"].values, df["MONTH"].values)]
df["cpi"] = np.array(cpi_vals, dtype=float)
df["mw_nom"] = [mw_lookup.get((int(f), int(y)), 7.25) for f, y in zip(df["fips"].values, df["YEAR"].values)]
df["g_yr"] = df["fips"].map(cohort_map).fillna(0).astype(int)
df["post"] = ((df["g_yr"] > 0) & (df["YEAR"] >= df["g_yr"])).astype(int)
df["emp"] = df["EMPSTAT"].isin([10, 12]).astype(int)

# Valid direct hourly wage sample: PAIDHOUR == 2 and 2.0 <= HOURWAGE <= 150.0 (999.99 = NIU)
hw = df[(df["PAIDHOUR"] == 2) & (df["HOURWAGE"] >= 2.0) & (df["HOURWAGE"] <= 150.0)].copy()
hw["real_hw"] = hw["HOURWAGE"] * (cpi_2024 / hw["cpi"])
hw["lw"] = np.log(hw["real_hw"])
hw["near_mw"] = ((hw["HOURWAGE"] >= hw["mw_nom"] - 0.10) & (hw["HOURWAGE"] <= hw["mw_nom"] + 1.00)).astype(float)
hw["below_or_at_mw"] = (hw["HOURWAGE"] <= hw["mw_nom"] + 0.25).astype(float)
hw["above_mw_band"] = ((hw["HOURWAGE"] > hw["mw_nom"] + 0.25) & (hw["HOURWAGE"] <= hw["mw_nom"] + 2.00)).astype(float)

# All workers with valid EARNWEEK too (including salaried) for BA+ placebo check
ew = df[(df["PAIDHOUR"].isin([1, 2])) & (df["EARNWEEK"] > 0) & (df["EARNWEEK"] < 9999.99) & (df["UHRSWORKT"] >= 10) & (df["UHRSWORKT"] <= 80)].copy()
ew["real_ew_hr"] = (ew["EARNWEEK"] / ew["UHRSWORKT"]) * (cpi_2024 / ew["cpi"])
ew = ew[(ew["real_ew_hr"] >= 2.0) & (ew["real_ew_hr"] <= 200.0)].copy()
ew["lw"] = np.log(ew["real_ew_hr"])

# Subsamples (direct HOURWAGE)
s_food = hw[hw["IND1990"] == 641].copy()                              # Eating & drinking places (Card-Krueger!)
s_retail = hw[(hw["IND1990"] >= 580) & (hw["IND1990"] <= 691)].copy() # Broad retail (incl. 641)
s_food_ret = hw[hw["IND1990"].isin([641, 601, 591, 631, 762])].copy() # Core low-wage service/retail
s_hs = hw[hw["EDUC"] <= 73].copy()                                    # All hourly <=HS
s_yng = hw[(hw["EDUC"] <= 73) & (hw["AGE"] <= 25)].copy()             # Young 18-25 <=HS hourly
s_ba_nonfr = hw[(hw["EDUC"] >= 111) & (~hw["IND1990"].isin([641, 601, 591, 762]))].copy() # Hourly BA+ placebo
s_ba_all = ew[(ew["EDUC"] >= 111) & (ew["IND1990"] != 641)].copy()    # All BA+ salaried+hourly placebo

print(f"ORG Valid Hourly Samples: total_hw={len(hw):,}, food_641={len(s_food):,}, "
      f"retail={len(s_retail):,}, core_service={len(s_food_ret):,}, <=HS={len(s_hs):,}, "
      f"young_18_25_hs={len(s_yng):,}, ba_nonfr_hw={len(s_ba_nonfr):,}, ba_all_ew={len(s_ba_all):,}")

def twfe_and_wcb(sub, ycol="lw", wcol="EARNWT", run_wcb=True, B=999):
    g = sub.groupby(["fips", "YEAR"]).apply(
        lambda d: pd.Series({
            "y": np.average(d[ycol], weights=d[wcol]),
            "w": d[wcol].sum(),
            "post": int(d["post"].iloc[0]),
        }),
        include_groups=False
    ).reset_index()
    states = sorted(g["fips"].unique())
    years = sorted(g["YEAR"].unique())
    st_idx = {s: i for i, s in enumerate(states)}
    yr_idx = {y: i for i, y in enumerate(years)}
    G, T, N = len(states), len(years), len(g)
    sw = np.sqrt(g["w"].values / g["w"].mean())
    # Build X: [post, state dummies (drop 0), year dummies (drop 0), const]
    X = np.zeros((N, 1 + (G - 1) + (T - 1) + 1))
    X[:, 0] = g["post"].values
    for i, (s, y) in enumerate(zip(g["fips"].values, g["YEAR"].values)):
        if st_idx[s] > 0:
            X[i, 1 + st_idx[s] - 1] = 1.0
        if yr_idx[y] > 0:
            X[i, 1 + (G - 1) + yr_idx[y] - 1] = 1.0
    X[:, -1] = 1.0
    y = g["y"].values
    Xw = X * sw[:, None]
    yw = y * sw
    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    beta = XtX_inv @ (Xw.T @ yw)
    resid = yw - Xw @ beta
    s_arr = g["fips"].values
    meat = np.zeros((X.shape[1], X.shape[1]))
    for s in states:
        idx = s_arr == s
        sc = Xw[idx].T @ resid[idx]
        meat += np.outer(sc, sc)
    dof = (G / (G - 1)) * ((N - 1) / max(1, N - X.shape[1]))
    V = dof * XtX_inv @ meat @ XtX_inv
    se = float(np.sqrt(max(1e-12, V[0, 0])))
    b0 = float(beta[0])
    t_obs = b0 / se
    from scipy.stats import norm
    p_asymp = float(2 * (1 - norm.cdf(abs(t_obs))))

    wcb_p = None
    if run_wcb:
        # Null-imposed restricted residual (beta_post = 0)
        Xr = Xw[:, 1:]
        br, *_ = np.linalg.lstsq(Xr, yw, rcond=None)
        er = yw - Xr @ br
        webb = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])
        # Precompute projection row for beta[0]
        pvec = XtX_inv[0, :]
        # Map each row to state index
        s_code = np.array([st_idx[s] for s in s_arr])
        exceed = 0
        for _ in range(B):
            wt = rng.choice(webb, size=G)
            ystar = Xr @ br + er * wt[s_code]
            bstar = XtX_inv @ (Xw.T @ ystar)
            rstar = ystar - Xw @ bstar
            # Cluster score for beta[0] only (fast!)
            m00 = 0.0
            for si in range(G):
                idx = s_code == si
                sc0 = float(pvec @ (Xw[idx].T @ rstar[idx]))
                m00 += sc0 * sc0
            se_s = np.sqrt(max(1e-12, dof * m00))
            if abs(bstar[0] / se_s) >= abs(t_obs):
                exceed += 1
        wcb_p = float((exceed + 1) / (B + 1))

    return {
        "n_obs": int(len(sub)),
        "G_states": int(G),
        "n_cells": int(N),
        "beta": round(b0, 5),
        "se": round(se, 5),
        "t": round(t_obs, 3),
        "p_asymp": round(p_asymp, 4),
        "p_wcb_webb": round(wcb_p, 4) if wcb_p is not None else None,
    }

def run_ddd(treat_sub, ctrl_sub, ycol="lw", wcol="EARNWT"):
    def agg(d, grp):
        a = d.groupby(["fips", "YEAR"]).apply(
            lambda x: pd.Series({"y": np.average(x[ycol], weights=x[wcol]), "w": x[wcol].sum(), "post": int(x["post"].iloc[0])}),
            include_groups=False
        ).reset_index()
        a["grp"] = grp
        return a
    c = pd.concat([agg(treat_sub, 1), agg(ctrl_sub, 0)], ignore_index=True)
    # Saturated FE: state-year + state-grp + year-grp
    c["sy"] = c["fips"].astype(str) + "_" + c["YEAR"].astype(str)
    c["sg"] = c["fips"].astype(str) + "_" + c["grp"].astype(str)
    c["yg"] = c["YEAR"].astype(str) + "_" + c["grp"].astype(str)
    c["ddd_var"] = (c["post"] * c["grp"]).astype(float)
    d_sy = pd.get_dummies(c["sy"], drop_first=True, dtype=float)
    d_sg = pd.get_dummies(c["sg"], drop_first=True, dtype=float)
    d_yg = pd.get_dummies(c["yg"], drop_first=True, dtype=float)
    X_df = pd.concat([c[["ddd_var"]], d_sy, d_sg, d_yg], axis=1)
    X_df.insert(X_df.shape[1], "const", 1.0)
    X = X_df.values
    y = c["y"].values
    sw = np.sqrt(c["w"].values / c["w"].mean())
    Xw = X * sw[:, None]; yw = y * sw
    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    beta = XtX_inv @ (Xw.T @ yw)
    resid = yw - Xw @ beta
    states = c["fips"].values
    uniq_s = np.unique(states)
    meat = np.zeros((X.shape[1], X.shape[1]))
    for s in uniq_s:
        idx = states == s
        sc = Xw[idx].T @ resid[idx]
        meat += np.outer(sc, sc)
    G = len(uniq_s); N = len(y)
    dof = (G / (G - 1)) * ((N - 1) / max(1, N - X.shape[1]))
    V = dof * XtX_inv @ meat @ XtX_inv
    se = float(np.sqrt(max(1e-12, V[0, 0])))
    b = float(beta[0]); t = b / se
    from scipy.stats import norm
    p = float(2 * (1 - norm.cdf(abs(t))))
    return {"n_cells": int(N), "G_states": int(G), "beta": round(b, 5), "se": round(se, 5), "t": round(t, 3), "p": round(p, 4)}

def run_event_study(sub, ycol="lw", wcol="EARNWT"):
    g = sub.groupby(["fips", "YEAR"]).apply(
        lambda d: pd.Series({"y": np.average(d[ycol], weights=d[wcol]), "w": d[wcol].sum(), "g_yr": int(d["g_yr"].iloc[0])}),
        include_groups=False
    ).reset_index()
    g["rel"] = np.where(g["g_yr"] > 0, g["YEAR"] - g["g_yr"], -999)
    ks = [-4, -3, -2, 0, 1, 2, 3, 4]
    for k in ks:
        if k == -4: g[f"k_{k}"] = ((g["g_yr"] > 0) & (g["rel"] <= -4)).astype(float)
        elif k == 4: g[f"k_{k}"] = ((g["g_yr"] > 0) & (g["rel"] >= 4)).astype(float)
        else: g[f"k_{k}"] = ((g["g_yr"] > 0) & (g["rel"] == k)).astype(float)
    st = pd.get_dummies(g["fips"], prefix="s", drop_first=True, dtype=float)
    yr = pd.get_dummies(g["YEAR"], prefix="t", drop_first=True, dtype=float)
    X = pd.concat([g[[f"k_{k}" for k in ks]], st, yr], axis=1)
    X["const"] = 1.0
    Xv = X.values; y = g["y"].values
    sw = np.sqrt(g["w"].values / g["w"].mean())
    Xw = Xv * sw[:, None]; yw = y * sw
    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    beta = XtX_inv @ (Xw.T @ yw)
    resid = yw - Xw @ beta
    states = g["fips"].values; uniq_s = np.unique(states)
    meat = np.zeros((Xv.shape[1], Xv.shape[1]))
    for s in uniq_s:
        idx = states == s
        sc = Xw[idx].T @ resid[idx]
        meat += np.outer(sc, sc)
    G = len(uniq_s); N = len(y)
    dof = (G / (G - 1)) * ((N - 1) / max(1, N - Xv.shape[1]))
    V = dof * XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.maximum(0, np.diag(V)))
    out = {}
    for i, k in enumerate(ks):
        out[str(k)] = {"beta": round(float(beta[i]), 5), "se": round(float(se[i]), 5)}
    out["-1"] = {"beta": 0.0, "se": 0.0}
    return out

def callaway_santanna_bootstrap(sub, ycol="lw", wcol="EARNWT", B=999):
    """Formal Callaway & Sant'Anna (2021) group-time ATT(g,t) using never-treated controls
    with Rademacher multiplier bootstrap SEs over state-level influence functions."""
    panel = sub.groupby(["fips", "YEAR"]).apply(
        lambda d: pd.Series({"y": np.average(d[ycol], weights=d[wcol]), "w": d[wcol].sum(), "g_yr": int(d["g_yr"].iloc[0])}),
        include_groups=False
    ).reset_index()
    ymat = panel.pivot(index="fips", columns="YEAR", values="y")
    wmat = panel.pivot(index="fips", columns="YEAR", values="w").fillna(0)
    gvec = panel.groupby("fips")["g_yr"].first()
    ctrl_states = gvec[gvec == 0].index.tolist()
    cohorts = sorted([int(c) for c in gvec.unique() if c >= 2015])
    years = sorted(ymat.columns.tolist())

    all_states = ymat.index.tolist()
    s_pos = {s: i for i, s in enumerate(all_states)}
    G_all = len(all_states)

    gt_atts = []
    es_buckets = {k: [] for k in range(-4, 5)}
    total_post_if = np.zeros(G_all)
    total_post_w = 0.0
    cohort_atts = {}

    for c in cohorts:
        tr_states = gvec[gvec == c].index.tolist()
        if not tr_states or (c - 1) not in years:
            continue
        c_post = []
        for t in years:
            if t == c - 1:
                continue
            base_t = (c - 1) if t >= c else (t - 1)
            if base_t not in years:
                continue
            # First-difference: y_t - y_base
            d_tr = (ymat.loc[tr_states, t] - ymat.loc[tr_states, base_t]).dropna()
            d_ct = (ymat.loc[ctrl_states, t] - ymat.loc[ctrl_states, base_t]).dropna()
            if len(d_tr) == 0 or len(d_ct) < 3:
                continue
            wt_tr = wmat.loc[d_tr.index, t]
            wt_ct = wmat.loc[d_ct.index, t]
            wt_tr = wt_tr / wt_tr.sum()
            wt_ct = wt_ct / wt_ct.sum()
            mu_tr = float((wt_tr * d_tr).sum())
            mu_ct = float((wt_ct * d_ct).sum())
            att = mu_tr - mu_ct
            # Influence function vector across all states
            ifv = np.zeros(G_all)
            for s in d_tr.index:
                ifv[s_pos[s]] += float(wt_tr.loc[s]) * (float(d_tr.loc[s]) - mu_tr)
            for s in d_ct.index:
                ifv[s_pos[s]] -= float(wt_ct.loc[s]) * (float(d_ct.loc[s]) - mu_ct)
            # Bootstrap SE for ATT(g,t)
            w_mult = rng.choice([-1.0, 1.0], size=(B, G_all))
            se_gt = float(np.std(w_mult @ ifv, ddof=1))
            e = t - c
            rec = {"g": c, "t": t, "e": e, "n_tr": len(d_tr), "att": round(att, 5), "se_boot": round(se_gt, 5), "w_sum": float(wmat.loc[d_tr.index, t].sum())}
            gt_atts.append(rec)
            if -4 <= e <= 4:
                es_buckets[e].append((rec["w_sum"], att, ifv))
            if t >= c:
                c_post.append((rec["w_sum"], att, ifv))
                total_post_if += rec["w_sum"] * ifv
                total_post_w += rec["w_sum"]
        if c_post:
            cw = sum(x[0] for x in c_post)
            cohort_atts[str(c)] = {
                "n_states": len(tr_states),
                "avg_post_att": round(sum(x[0] * x[1] for x in c_post) / cw, 5)
            }

    overall_att = sum(r["w_sum"] * r["att"] for r in gt_atts if r["t"] >= r["g"]) / max(1e-9, total_post_w)
    overall_if = total_post_if / max(1e-9, total_post_w)
    w_mult = rng.choice([-1.0, 1.0], size=(B, G_all))
    overall_se = float(np.std(w_mult @ overall_if, ddof=1))
    from scipy.stats import norm
    overall_p = float(2 * (1 - norm.cdf(abs(overall_att / max(1e-9, overall_se)))))

    es_agg = {"-1": {"att": 0.0, "se_boot": 0.0}}
    max_pre_t = 0.0
    for e in [-4, -3, -2, 0, 1, 2, 3, 4]:
        b = es_buckets[e]
        if not b:
            continue
        bw = sum(x[0] for x in b)
        a_e = sum(x[0] * x[1] for x in b) / bw
        if_e = sum(x[0] * x[2] for x in b) / bw
        se_e = float(np.std(w_mult @ if_e, ddof=1))
        es_agg[str(e)] = {"att": round(a_e, 5), "se_boot": round(se_e, 5)}
        if e < -1 and se_e > 0:
            max_pre_t = max(max_pre_t, abs(a_e / se_e))

    return {
        "overall_post_att": round(overall_att, 5),
        "overall_se_boot": round(overall_se, 5),
        "overall_z": round(overall_att / max(1e-9, overall_se), 3),
        "overall_p_boot": round(overall_p, 4),
        "max_pre_abs_t": round(max_pre_t, 3),
        "event_study": es_agg,
        "cohort_atts": cohort_atts,
        "n_gt_cells": len(gt_atts),
    }

print("Running TWFE + Webb WCB + DDD + CS-2021 multiplier bootstrap...")
res_food = twfe_and_wcb(s_food, run_wcb=True, B=999)
res_retail = twfe_and_wcb(s_retail, run_wcb=True, B=999)
res_core = twfe_and_wcb(s_food_ret, run_wcb=True, B=999)
res_hs = twfe_and_wcb(s_hs, run_wcb=True, B=999)
res_yng = twfe_and_wcb(s_yng, run_wcb=True, B=999)
res_ba_hw = twfe_and_wcb(s_ba_nonfr, run_wcb=True, B=999)
res_ba_all = twfe_and_wcb(s_ba_all, run_wcb=False)

# DDD: Food/Drink (641) vs BA+ non-food/retail (hourly) AND <=HS vs BA+ (hourly)
ddd_food_vs_ba = run_ddd(s_food, s_ba_nonfr)
ddd_core_vs_ba = run_ddd(s_food_ret, s_ba_nonfr)
ddd_hs_vs_ba = run_ddd(s_hs, s_ba_nonfr)

# Formal Callaway & Sant'Anna (2021) with multiplier bootstrap SEs
cs_food = callaway_santanna_bootstrap(s_food, B=999)
cs_yng = callaway_santanna_bootstrap(s_yng, B=999)
cs_ba = callaway_santanna_bootstrap(s_ba_nonfr, B=999)

# Direct-wage bunching / bite (share within [mw-0.10, mw+1.00] & [mw-0.10, mw+0.25])
bite_food = twfe_and_wcb(s_food, ycol="near_mw", run_wcb=False)
bite_yng = twfe_and_wcb(s_yng, ycol="near_mw", run_wcb=False)

# Extensive margin (employment rate among <=HS adults 18-64) & intensive margin (UHRSWORKT among food workers)
s_hs_all = df[df["EDUC"] <= 73].copy()
emp_hs = twfe_and_wcb(s_hs_all, ycol="emp", run_wcb=False)
s_food_hrs = s_food[(s_food["UHRSWORKT"] >= 1) & (s_food["UHRSWORKT"] <= 80)].copy()
hrs_food = twfe_and_wcb(s_food_hrs, ycol="UHRSWORKT", run_wcb=False)

# Quantiles on direct hourly wage (food service 641 + <=HS)
def state_yr_quantile(sub, q):
    g = sub.groupby(["fips", "YEAR"]).apply(
        lambda d: pd.Series({
            "yq": float(np.quantile(d["lw"], q)),
            "w": d["EARNWT"].sum(),
            "post": int(d["post"].iloc[0]),
        }),
        include_groups=False
    ).reset_index()
    # Quick cluster SE TWFE
    states = sorted(g["fips"].unique()); years = sorted(g["YEAR"].unique())
    st_i = {s: i for i, s in enumerate(states)}; yr_i = {y: i for i, y in enumerate(years)}
    G, T, N = len(states), len(years), len(g)
    X = np.zeros((N, 1 + (G - 1) + (T - 1) + 1))
    X[:, 0] = g["post"].values; X[:, -1] = 1.0
    for i, (s, y) in enumerate(zip(g["fips"].values, g["YEAR"].values)):
        if st_i[s] > 0: X[i, 1 + st_i[s] - 1] = 1.0
        if yr_i[y] > 0: X[i, 1 + (G - 1) + yr_i[y] - 1] = 1.0
    sw = np.sqrt(g["w"].values / g["w"].mean())
    Xw = X * sw[:, None]; yw = g["yq"].values * sw
    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    beta = XtX_inv @ (Xw.T @ yw); resid = yw - Xw @ beta
    meat = np.zeros((X.shape[1], X.shape[1]))
    s_arr = g["fips"].values
    for s in states:
        idx = s_arr == s; sc = Xw[idx].T @ resid[idx]; meat += np.outer(sc, sc)
    dof = (G / (G - 1)) * ((N - 1) / max(1, N - X.shape[1]))
    se = float(np.sqrt(max(1e-12, (dof * XtX_inv @ meat @ XtX_inv)[0, 0])))
    from scipy.stats import norm
    b = float(beta[0]); p = float(2 * (1 - norm.cdf(abs(b / se))))
    return {"beta": round(b, 5), "se": round(se, 5), "p": round(p, 4)}

q_food = {f"p{int(q*100)}": state_yr_quantile(s_food, q) for q in [0.10, 0.25, 0.50, 0.90]}
q_hs = {f"p{int(q*100)}": state_yr_quantile(s_hs, q) for q in [0.10, 0.25, 0.50, 0.90]}

# Dynamic TWFE event studies
es_food = run_event_study(s_food)
es_ba = run_event_study(s_ba_nonfr)

# Save full receipt
receipt = {
    "version": "v2.0_CPS_ORG_MISH48_IND1990_HOURWAGE",
    "data_sources": "IPUMS CPS Basic Monthly ORG (MISH 4 & 8, 2014-2025, 4,142,199 raw rows) x Vaghul-Zipperer/DOL 51-Jurisdiction Panel x FRED Monthly CPIAUCSL",
    "raw_rows": int(len(df)),
    "valid_direct_hourly_workers": int(len(hw)),
    "G_states": 51,
    "treated_states": int(len(cohort_map)),
    "control_states": int(51 - len(cohort_map)),
    "twfe_direct_hourly": {
        "food_641": res_food,
        "retail_580_691": res_retail,
        "core_service_retail": res_core,
        "all_hs_hourly": res_hs,
        "young_18_25_hs_hourly": res_yng,
        "ba_nonfr_placebo_hourly": res_ba_hw,
        "ba_all_earnw_placebo": res_ba_all,
    },
    "ddd_saturated": {
        "food_641_minus_ba_nonfr": ddd_food_vs_ba,
        "core_service_minus_ba_nonfr": ddd_core_vs_ba,
        "all_hs_minus_ba_nonfr": ddd_hs_vs_ba,
    },
    "callaway_santanna_2021_bootstrap": {
        "food_641": cs_food,
        "young_18_25_hs": cs_yng,
        "ba_nonfr_placebo": cs_ba,
    },
    "direct_wage_quantiles_food_641": q_food,
    "direct_wage_quantiles_hs_hourly": q_hs,
    "extensive_emp_rate_hs": emp_hs,
    "intensive_hours_food_641": hrs_food,
    "bite_near_mw_share_food_641": bite_food,
    "bite_near_mw_share_young_hs": bite_yng,
    "event_study_twfe_food_641": es_food,
    "event_study_twfe_ba_placebo": es_ba,
}
(RES_DIR / "v2_org_hourwage_ind1990_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
print("\n=== KEY v2.0 RESULTS ===")
print(json.dumps({
    "food_641_twfe": res_food,
    "food_641_cs2021": {k: cs_food[k] for k in ["overall_post_att", "overall_se_boot", "overall_p_boot", "max_pre_abs_t"]},
    "ddd_food_vs_ba": ddd_food_vs_ba,
    "ddd_core_vs_ba": ddd_core_vs_ba,
    "young_18_25_twfe": res_yng,
    "young_18_25_cs2021": {k: cs_yng[k] for k in ["overall_post_att", "overall_se_boot", "overall_p_boot", "max_pre_abs_t"]},
    "ba_placebo_twfe": res_ba_hw,
    "q_food_641": q_food,
    "emp_hs": emp_hs,
    "hrs_food": hrs_food,
}, indent=2))

# ---------------------------------------------------------------------------
# FIGURES v2.0: CS-2021 Event Study + Wage-Bunching Relative to Min Wage + Quantiles
# ---------------------------------------------------------------------------
# Fig 4: CS-2021 Event Study (Food Service IND1990=641 vs BA+ Placebo) + Young 18-25 ≤HS
ks = [-4, -3, -2, -1, 0, 1, 2, 3, 4]
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.05), dpi=200)
def plot_cs(ax, cs_dict, col, lbl, off=0.0, mk="o"):
    xs = [k + off for k in ks if str(k) in cs_dict]
    ys = [cs_dict[str(k)]["att"] for k in ks if str(k) in cs_dict]
    es = [1.96 * cs_dict[str(k)]["se_boot"] for k in ks if str(k) in cs_dict]
    ax.errorbar(xs, ys, yerr=es, fmt=mk + "-", color=col, lw=1.65, ms=4.5, capsize=2.8, label=lbl)

plot_cs(ax1, cs_food["event_study"], "#1f4e79", f"Food Service IND1990=641 (n={len(s_food):,})", off=-0.08, mk="o")
plot_cs(ax1, cs_ba["event_study"], "#c0392b", f"BA+ non-food placebo (n={len(s_ba_nonfr):,})", off=0.08, mk="s")
ax1.axhline(0, color="#222", lw=0.9); ax1.axvline(-0.5, color="#666", ls="--", lw=1.0)
ax1.set_title("A. CS (2021) Event Study: Food Service vs. BA+ Placebo", fontweight="bold", fontsize=9.6)
ax1.set_xlabel("Event Time (Years Relative to ≥$0.50 Hike)")
ax1.set_ylabel("ATT(g,t) Log Real Direct Hourly Wage (95% Boot CI)")
ax1.set_xticks(ks); ax1.set_xticklabels(["-4","-3","-2","-1","0","+1","+2","+3","+4"])
ax1.legend(fontsize=7.3, loc="upper left", frameon=True); ax1.grid(True, alpha=0.25)

plot_cs(ax2, cs_yng["event_study"], "#2e8b57", f"Young 18–25 ≤HS hourly (n={len(s_yng):,})", off=0.0, mk="D")
ax2.axhline(0, color="#222", lw=0.9); ax2.axvline(-0.5, color="#666", ls="--", lw=1.0)
ax2.set_title("B. CS (2021) Event Study: Young 18–25 ≤HS Direct Wage", fontweight="bold", fontsize=9.6)
ax2.set_xlabel("Event Time (Years Relative to ≥$0.50 Hike)")
ax2.set_ylabel("ATT(g,t) Log Real Direct Hourly Wage (95% Boot CI)")
ax2.set_xticks(ks); ax2.set_xticklabels(["-4","-3","-2","-1","0","+1","+2","+3","+4"])
ax2.legend(fontsize=7.5, loc="upper left", frameon=True); ax2.grid(True, alpha=0.25)
fig.tight_layout(pad=1.6)
fig.savefig(FIG_DIR / "fig4_v2_org_cs2021_event_study.png", dpi=200)
plt.close(fig)

# Fig 5: Cengiz et al. (2019)-style Direct Hourly Wage Distribution Relative to State Min Wage + Quantiles
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0), dpi=200)
# Relative wage bins ($0.50 wide) in Food Service 641 (pre vs post in treated states)
sf_tr = s_food[s_food["g_yr"] > 0].copy()
sf_tr["rel_w"] = sf_tr["HOURWAGE"] - sf_tr["mw_nom"]
sf_tr = sf_tr[(sf_tr["rel_w"] >= -3.0) & (sf_tr["rel_w"] <= 12.0)]
bins = np.arange(-3.0, 12.5, 0.5)
pre_d = sf_tr[sf_tr["post"] == 0]
post_d = sf_tr[sf_tr["post"] == 1]
h_pre, edges = np.histogram(pre_d["rel_w"], bins=bins, weights=pre_d["EARNWT"], density=True)
h_post, _ = np.histogram(post_d["rel_w"], bins=bins, weights=post_d["EARNWT"], density=True)
centers = 0.5 * (edges[:-1] + edges[1:])
ax1.step(centers, h_pre, where="mid", color="#7f8c8d", lw=1.7, ls="--", label="Pre-hike (treated states)")
ax1.fill_between(centers, h_post, alpha=0.32, color="#1f4e79", step="mid", label="Post-hike (treated states)")
ax1.step(centers, h_post, where="mid", color="#1f4e79", lw=1.7)
ax1.axvline(0.0, color="#c0392b", lw=1.3, ls=":", label="State min. wage ($0)")
ax1.set_title("A. Direct Wage Distribution vs. Min. Wage (IND1990=641)", fontweight="bold", fontsize=9.4)
ax1.set_xlabel("Reported HOURWAGE − State Minimum Wage (USD/hr)")
ax1.set_ylabel("Weighted Density")
ax1.legend(fontsize=7.3, loc="upper right", frameon=True); ax1.grid(True, alpha=0.25)

# Panel B: Direct-wage comparison bar/CI across v2.0 specs + DDD + Q10..Q90 food
spec_items = [
    ("Food 641 TWFE", res_food["beta"], res_food["se"], "#1f4e79"),
    ("Food 641 CS-21", cs_food["overall_post_att"], cs_food["overall_se_boot"], "#0b3c5d"),
    ("BA+ Placebo", res_ba_hw["beta"], res_ba_hw["se"], "#c0392b"),
    ("DDD Food−BA+", ddd_food_vs_ba["beta"], ddd_food_vs_ba["se"], "#6c3483"),
    ("Food Q10", q_food["p10"]["beta"], q_food["p10"]["se"], "#3c8dbc"),
    ("Food Q25", q_food["p25"]["beta"], q_food["p25"]["se"], "#3c8dbc"),
    ("Food Q50", q_food["p50"]["beta"], q_food["p50"]["se"], "#3c8dbc"),
    ("Food Q90", q_food["p90"]["beta"], q_food["p90"]["se"], "#3c8dbc"),
    ("Young 18–25 CS", cs_yng["overall_post_att"], cs_yng["overall_se_boot"], "#2e8b57"),
]
ypos = np.arange(len(spec_items))[::-1]
ax2.barh(ypos, [x[1] for x in spec_items], color=[x[3] for x in spec_items], alpha=0.88, height=0.62)
ax2.errorbar([x[1] for x in spec_items], ypos, xerr=[1.96*x[2] for x in spec_items], fmt="none", ecolor="#111", capsize=2.6, lw=1.1)
ax2.axvline(0, color="#111", lw=0.9)
ax2.set_yticks(ypos); ax2.set_yticklabels([x[0] for x in spec_items], fontsize=7.9)
ax2.set_xlabel("Δ Log Real Direct Hourly Wage (95% CI)")
ax2.set_title("B. v2.0 ORG Direct-Wage Effects, DDD & Quantiles", fontweight="bold", fontsize=9.6)
ax2.grid(True, axis="x", alpha=0.25)
fig.tight_layout(pad=1.6)
fig.savefig(FIG_DIR / "fig5_v2_org_bunching_and_ddd.png", dpi=200)
plt.close(fig)
print("SUCCESS: v2.0 ORG HOURWAGE + IND1990 analysis & figures complete!")
