# minwage-did-cps-fred

> **Princeton IRS / Public Finance Flagship** | **Format:** Pure Code + Math + AEA Replication (**No dashboard needed — no Lean 4 needed**) | **Status:** **~80% Complete**

Real **IPUMS CPS ASEC (2014–2025; `2,036,923` raw rows)** merged with **real FRED state minimum wages & `CPIAUCSL`** (income reference year `earn_year = YEAR - 1` = `2013–2024`, `ASECWT` weighted, deflated to `2024 USD`).

## Verified Results (Real Data, `G = 14` States Currently Loaded)

| Specification | Est. (`Δ log wage`) | SE | `p`-value | Diagnostic |
| --- | ---: | ---: | ---: | --- |
| HS or Less — Weighted TWFE DiD | `+0.0081` | `(0.0149)` | `0.5871` | `66,418` workers |
| HS or Less — Cohort-Aligned DiD | **`+0.0323`** | — | — | Max pre `\|t\| = 1.245` (**PASS**) |
| HS or Less — Webb 6-pt Wild-Cluster Bootstrap (`B=999`) | `+0.0129` | `(0.0188)` | **`0.6777`** | Asymp. `p=0.4939` → WCB corrects small `G=14`! |
| **College+ (Placebo Falsifier)** — Weighted TWFE | **`+0.0024`** | `(0.0126)` | **`0.8457`** | `74,190` workers (clean null) |

## Pre-Registered Go / Pivot / Kill Gate
- **GO:** Pre-trend `max|t| < 1.96` AND College+ placebo `p > 0.20` AND low-educ ATT stays positive & significant under WCB once `G ≥ 40` states.
- **PIVOT:** Shift outcome to **employment / hours** (`WKSWORK1`, `UHRSWORKLY`) or **teen/food-service bite** if aggregate HS wage effect stays noisy.
- **KILL:** Parallel trends fail (`max|t| > 2.5`) or College+ placebo jumps significantly.

## Steps to Reach 100%
1. Add the remaining 36 FRED state series (`CA`, `NJ`, `WA`, `MA`, `IL`, `FL`, `TX`, etc.) into `data/raw/fred/` to scale `G = 14 → 45+`.
2. Add formal Callaway–Sant'Anna (2021) bootstrap SEs + Sun–Abraham (2021) + SynthDiD check in `code/stata/` / `code/r/`.
3. Draft 8–12 page working-paper PDF in LaTeX/Overleaf.

*Privacy:* Raw IPUMS CPS microdata is **never** redistributed in this repository per IPUMS license.
