#!/usr/bin/env python3
"""
X10: Continuous Kaitz Index (min_wage / baseline median state hourly wage) DiD
on real CPS ORG (MISH 4 & 8, 2014-2022 balanced, direct HOURWAGE) x IND1990=641.
Measures wage elasticity directly with respect to statutory bite!
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm

BASE = Path(r"C:\Users\svillalobosgonzalez1\.gemini\antigravity\scratch\econ-ra-replication-portfolio")
REPO1 = Path(r"C:\Users\svillalobosgonzalez1\.gemini\antigravity\scratch\princeton_flagship_repos\minwage-did-cps-fred")

cpi = pd.read_csv(BASE / "data/raw/fred/CPIAUCSL.csv")
cpi["dt"] = pd.to_datetime(cpi[cpi.columns[0]])
cpi_ym = cpi.groupby([cpi["dt"].dt.year, cpi["dt"].dt.month])["CPIAUCSL"].mean().to_dict()
cpi_yr = cpi.groupby(cpi["dt"].dt.year)["CPIAUCSL"].mean().to_dict()
cpi_2024 = float(cpi_yr[2024])

mw = pd.read_csv(BASE / "data/raw/minwage_open/state_minimum_wage_1974_2027.csv")
mw = mw[(mw["year"] >= 2014) & (mw["year"] <= 2022)].copy()
mw["fips"] = mw["state_fips"].astype(int)
mw["mw_eff"] = np.maximum(pd.to_numeric(mw["state_maximum"], errors="coerce").fillna(0),
                          pd.to_numeric(mw["federal_maximum"], errors="coerce").fillna(7.25))
mw_lookup = mw.set_index(["fips", "year"])["mw_eff"].to_dict()

df = pd.read_csv(BASE / "data/raw/cps_00002.csv.gz",
                 usecols=["YEAR", "MONTH", "STATEFIP", "AGE", "EDUC", "IND1990", "EARNWT", "HOURWAGE", "PAIDHOUR"])
df = df[(df["YEAR"] <= 2022) & (df["AGE"] >= 18) & (df["AGE"] <= 64) & (df["EARNWT"] > 0) &
        (df["PAIDHOUR"] == 2) & (df["HOURWAGE"] >= 2.0) & (df["HOURWAGE"] <= 150.0)].copy()
df["fips"] = df["STATEFIP"].astype(int)
df["cpi"] = [cpi_ym.get((int(y), int(m)), cpi_yr[int(y)]) for y, m in zip(df["YEAR"].values, df["MONTH"].values)]
df["mw_nom"] = [mw_lookup.get((int(f), int(y)), 7.25) for f, y in zip(df["fips"].values, df["YEAR"].values)]
df["real_hw"] = df["HOURWAGE"] * (cpi_2024 / df["cpi"])
df["lw"] = np.log(df["real_hw"])

# Fixed 2014 baseline median hourly wage per state (avoids endogenous denominator!)
med_2014 = df[df["YEAR"] == 2014].groupby("fips")["HOURWAGE"].median().to_dict()
df["kaitz_fixed14"] = df["mw_nom"] / df["fips"].map(med_2014)
df["log_mw_real"] = np.log(df["mw_nom"] * (cpi_2024 / df["cpi"]))

def continuous_twfe(sub, xcol):
    g = sub.groupby(["fips", "YEAR"]).apply(
        lambda d: pd.Series({
            "y": np.average(d["lw"], weights=d["EARNWT"]),
            "x": float(d[xcol].mean()),
            "w": d["EARNWT"].sum(),
        }),
        include_groups=False
    ).reset_index()
    states = sorted(g["fips"].unique()); years = sorted(g["YEAR"].unique())
    st_i = {s: i for i, s in enumerate(states)}; yr_i = {y: i for i, y in enumerate(years)}
    G, T, N = len(states), len(years), len(g)
    X = np.zeros((N, 1 + (G - 1) + (T - 1) + 1)); X[:, 0] = g["x"].values; X[:, -1] = 1.0
    for i, (s, y) in enumerate(zip(g["fips"].values, g["YEAR"].values)):
        if st_i[s] > 0: X[i, 1 + st_i[s] - 1] = 1.0
        if yr_i[y] > 0: X[i, 1 + (G - 1) + yr_i[y] - 1] = 1.0
    sw = np.sqrt(g["w"].values / g["w"].mean()); Xw = X * sw[:, None]; yw = g["y"].values * sw
    inv = np.linalg.pinv(Xw.T @ Xw); b = inv @ (Xw.T @ yw); r = yw - Xw @ b
    meat = np.zeros((X.shape[1], X.shape[1])); sa = g["fips"].values
    for s in states:
        idx = sa == s; sc = Xw[idx].T @ r[idx]; meat += np.outer(sc, sc)
    dof = (G / (G - 1)) * ((N - 1) / max(1, N - X.shape[1]))
    se = float(np.sqrt(max(1e-12, (dof * inv @ meat @ inv)[0, 0])))
    bv = float(b[0]); p = float(2 * (1 - norm.cdf(abs(bv / se))))
    return {"n": int(len(sub)), "cells": N, "beta": round(bv, 5), "se": round(se, 5), "t": round(bv / se, 2), "p": round(p, 4)}

food = df[df["IND1990"] == 641]
retail = df[(df["IND1990"] >= 580) & (df["IND1990"] <= 691)]
ba = df[(df["EDUC"] >= 111) & (~df["IND1990"].isin([641, 601, 591, 762]))]

out = {
    "method": "Continuous TWFE Elasticity (balanced 2014-2022 CPS ORG direct HOURWAGE, 459 state-year cells)",
    "kaitz_definition": "mw_nom(s,t) / median_2014_hourly_wage(s)  [fixed 2014 denominator -> avoids endogeneity!]",
    "food_641_log_mw_elasticity": continuous_twfe(food, "log_mw_real"),
    "retail_log_mw_elasticity": continuous_twfe(retail, "log_mw_real"),
    "ba_placebo_log_mw_elasticity": continuous_twfe(ba, "log_mw_real"),
    "food_641_kaitz_semi_elasticity": continuous_twfe(food, "kaitz_fixed14"),
    "retail_kaitz_semi_elasticity": continuous_twfe(retail, "kaitz_fixed14"),
    "ba_placebo_kaitz_semi_elasticity": continuous_twfe(ba, "kaitz_fixed14"),
    "kaitz_summary_2014_vs_2022": {
        "mean_2014": round(float(df[df["YEAR"] == 2014].groupby("fips")["kaitz_fixed14"].first().mean()), 4),
        "mean_2022": round(float(df[df["YEAR"] == 2022].groupby("fips")["kaitz_fixed14"].first().mean()), 4),
        "max_2022": round(float(df[df["YEAR"] == 2022].groupby("fips")["kaitz_fixed14"].first().max()), 4),
    },
}
(REPO1 / "results" / "x10_kaitz_continuous_did.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2))
