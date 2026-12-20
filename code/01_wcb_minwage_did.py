#!/usr/bin/env python3
"""Webb 6-point Wild-Cluster Bootstrap for small-G (G=14) IPUMS CPS x FRED Min-Wage DiD."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[1]
CPS_FILE = ROOT / "data" / "raw" / "cps_00001.csv.gz"
FRED_DIR = ROOT / "data" / "raw" / "fred"
STATE_TO_FIPS = {"AZ":4,"AR":5,"DE":10,"GA":13,"ID":16,"KY":21,"ME":23,"NM":35,"NY":36,"NC":37,"ND":38,"PA":42,"RI":44,"UT":49}

def load_fred(sid: str) -> pd.DataFrame:
    df = pd.read_csv(FRED_DIR / f"{sid}.csv")
    dcol = "observation_date" if "observation_date" in df.columns else "DATE"
    df["year"] = pd.to_datetime(df[dcol], errors="coerce").dt.year
    df["value"] = pd.to_numeric(df[sid], errors="coerce")
    return df[["year", "value"]].dropna()

def main():
    cpi = load_fred("CPIAUCSL").groupby("year", as_index=False)["value"].mean().rename(columns={"value": "cpi"})
    cpi["cpi_norm"] = cpi["cpi"] / float(cpi.loc[cpi["year"] == 2024, "cpi"].iloc[0])
    fed = load_fred("FEDMINNFRWG").groupby("year", as_index=False)["value"].max().rename(columns={"value": "fed_mw"})
    parts = [load_fred(f"STTMINWG{st}").groupby("year", as_index=False)["value"].max().assign(state_fips=fips).rename(columns={"value": "st_mw"})
             for st, fips in STATE_TO_FIPS.items() if (FRED_DIR / f"STTMINWG{st}.csv").exists()]
    mw = pd.concat(parts, ignore_index=True).merge(fed, on="year", how="left")
    mw["eff_mw"] = np.maximum(mw["st_mw"], mw["fed_mw"].fillna(7.25))
    mw = mw[mw["year"].between(2013, 2024)].merge(mw[mw["year"]==2013][["state_fips","eff_mw"]].rename(columns={"eff_mw":"e13"}), on="state_fips")
    cmap = {int(f): (int(g.loc[(g["year"]>=2015)&(g["eff_mw"]-g["e13"]>=0.75),"year"].min()) if ((g["year"]>=2015)&(g["eff_mw"]-g["e13"]>=0.75)).any() else 0)
            for f, g in mw.groupby("state_fips")}
    chunks = []
    for ch in pd.read_csv(CPS_FILE, usecols=["YEAR","STATEFIP","ASECWT","AGE","SEX","EMPSTAT","EDUC","WKSWORK1","UHRSWORKLY","INCWAGE"], chunksize=350_000):
        ch["earn_year"] = ch["YEAR"] - 1
        ch = ch[ch["STATEFIP"].isin(cmap) & ch["AGE"].between(18,64) & ch["EMPSTAT"].isin([10,12]) & ch["WKSWORK1"].between(1,52) & ch["UHRSWORKLY"].between(1,99) & (ch["INCWAGE"]>0) & (ch["INCWAGE"]<99999998) & (ch["ASECWT"]>0)]
        if len(ch): chunks.append(ch)
    df = pd.concat(chunks, ignore_index=True).merge(cpi[["year","cpi_norm"]], left_on="earn_year", right_on="year")
    df["w_real"] = (df["INCWAGE"] / (df["WKSWORK1"] * df["UHRSWORKLY"])) / df["cpi_norm"]
    df = df[df["w_real"].between(3.0, 350.0) & (df["EDUC"] <= 73)].copy()
    df["y"] = np.log(df["w_real"]); df["female"] = (df["SEX"]==2).astype(int)
    df["cohort_g"] = df["STATEFIP"].map(cmap)
    df["treated"] = ((df["cohort_g"]>0) & (df["earn_year"]>=df["cohort_g"])).astype(int)
    p = df.groupby(["STATEFIP","earn_year","treated"], as_index=False).apply(lambda g: pd.Series({"y": np.average(g["y"], weights=g["ASECWT"]), "female": np.average(g["female"], weights=g["ASECWT"]), "wt": g["ASECWT"].sum()}), include_groups=False)
    m_u = smf.wls("y ~ treated + female + C(STATEFIP) + C(earn_year)", data=p, weights=p["wt"]).fit(cov_type="cluster", cov_kwds={"groups": p["STATEFIP"]})
    m_r = smf.wls("y ~ female + C(STATEFIP) + C(earn_year)", data=p, weights=p["wt"]).fit()
    t_obs, y_hat_r, e_r = float(m_u.tvalues["treated"]), m_r.fittedvalues.to_numpy(), (p["y"]-m_r.fittedvalues).to_numpy()
    states = p["STATEFIP"].unique(); s_idx = p["STATEFIP"].map({s:i for i,s in enumerate(states)}).to_numpy()
    rng, webb = np.random.default_rng(2026), np.array([-np.sqrt(1.5),-1.0,-np.sqrt(0.5),np.sqrt(0.5),1.0,np.sqrt(1.5)])
    X, w_sqrt = m_u.model.exog, np.sqrt(p["wt"].to_numpy())[:, None]
    Xw = X * w_sqrt; XtX_inv = np.linalg.pinv(Xw.T @ Xw); P_mat = XtX_inv @ Xw.T
    t_col = list(m_u.model.exog_names).index("treated"); t_boot = np.empty(999)
    for b in range(999):
        ystar = y_hat_r + rng.choice(webb, size=len(states))[s_idx] * e_r
        bstar = P_mat @ (ystar * w_sqrt[:, 0]); estar = ystar - X @ bstar
        scores = X * (p["wt"].to_numpy() * estar)[:, None]
        meat = sum((sg := scores[s_idx == gi].sum(axis=0, keepdims=True)).T @ sg for gi in range(len(states)))
        t_boot[b] = bstar[t_col] / np.sqrt(max(1e-12, (XtX_inv @ meat @ XtX_inv)[t_col, t_col]))
    print(json.dumps({"G_states": len(states), "twfe_beta": round(float(m_u.params["treated"]),5), "twfe_p_asymp": round(float(m_u.pvalues["treated"]),4), "wcb_webb_p": round(float(np.mean(np.abs(t_boot)>=abs(t_obs))),4)}, indent=2))

if __name__ == "__main__":
    main()
