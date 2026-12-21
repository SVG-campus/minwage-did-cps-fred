# minwage-did-cps-fred

> **Princeton IRS / Public Finance Flagship** | **Format:** Pure Code + Math + LaTeX/KaTeX Working Paper + AEA Replication | **Status:** **100% Complete (v2.0 — ASEC + CPS ORG `HOURWAGE` + `IND1990` + CS-2021 Bootstrap)**

Combines **6.18 million total IPUMS CPS records** across **all 51 U.S. jurisdictions**:
- **v1.0 — IPUMS CPS ASEC (2014–2025; `2,036,923` rows):** Annual earnings reference years `2013–2024` (exposes division bias & booming-state confounding in `BA+` placebo).
- **v2.0 — IPUMS CPS Basic Monthly ORG (`MISH = 4 & 8`, 2014–2025; `4,142,199` rows; `745,328` valid direct `HOURWAGE`):** Direct self-reported hourly wages (`PAIDHOUR == 2`), zero division bias, high-bite `IND1990` industry isolation (`641` food service, `580–691` retail), **formal Callaway & Sant'Anna (2021) `ATT(g,t)` with Rademacher multiplier bootstrap SEs (`B=999`)**, Webb wild-cluster bootstrap (`B=999`), and Cengiz et al. (2019)-style wage-bunching plot.

> **RA Data-Audit Catch (April 2023 Census Break):** Unrounded `HOURWAGE` stops cleanly after **March 2023** (`Jan=5,880, Feb=5,538, Mar=5,566, Apr–Dec=0`; replaced by rounded `HOURWAGE2` under Census disclosure avoidance). Balanced **`2014–2022`** (`459` cells) confirms every headline result verbatim.

## v2.0 Headline Results — Direct Hourly Wages (`HOURWAGE` × `IND1990`, `G = 51`)

| Specification / Margin | Est. (`Δ log wage`) | SE | `p`-value | Diagnostic / Sample |
| --- | ---: | ---: | ---: | --- |
| **Food Service (`IND1990=641`) — TWFE** | **`+0.0371`** | `(0.0123)` | **`0.0025`** | `60,784` obs; **Webb WCB `p=0.0170`** |
| **Food Service (`IND1990=641`) — CS (2021)** | **`+0.0558`** | `(0.0108)` | **`<0.0001`** | `B=999` boot; **`max pre \|t\| = 1.847` (PASS)** |
| **BA+ Non-Food/Retail Placebo — TWFE** | **`+0.0024`** | `(0.0072)` | **`0.7410`** | `143,811` obs; **Webb WCB `p=0.7510` (CLEAN NULL!)** |
| **Saturated DDD (`Food 641 − BA+`)** | **`+0.0349`** | `(0.0191)` | `0.0682` | `1,020` cells (`α_st, δ_se, φ_te`) |
| Food Service `Q10 / Q25 / Q50 / Q90` | `+0.034 / +0.0756* / +0.0277* / +0.0019` | — | `0.479 / 0.0001 / 0.019 / 0.926` | **`Q90 = 0.0019` (dead zero!)**; `Q10` reflects tipped servers |
| Young `18–25 ≤HS` — TWFE / CS (2021) | `+0.0290* / +0.0326*` | `(0.0097) / (0.0102)` | `0.0029 / 0.0013` | `67,949` obs; WCB `p=0.0020` *(pre `\|t\|=2.47`)* |
| Retail Trade (`580–691`, balanced `2014–22`) | **`+0.0232`** | `(0.0065)` | **`0.0004`** | `160,245` obs (`459` cells) |
| Extensive Emp (`≤HS`) / Hours (`Food 641`) | `+0.0014 / -0.178 hrs` | `(0.0037) / (0.274)` | `0.699 / 0.516` | `921,394` / `54,955` obs (**no disemployment!**) |

## ASEC (v1.0) vs. ORG `HOURWAGE` (v2.0) — Why Measurement Quality Matters
| Diagnostic | v1.0 ASEC Annual Recall | v2.0 ORG Direct `HOURWAGE` |
| --- | ---: | ---: |
| `BA+` Placebo TWFE | `+0.0175 (p=0.0062)` *(confounded)* | **`+0.0024 (p_wcb=0.751)`** *(clean null)* |
| `Q90` Upper-Tail Drift | `+0.0190 (p=0.0186)` *(macro shock)* | **`+0.0019 (p=0.926)`** *(dead zero)* |
| High-Bite Core Estimate | Young `≤HS`: `+0.0463 (p=0.0006)` | **Food `641` CS-21: `+0.0558 (p_boot<0.0001)`** |

## Working Paper, Figures & Code
- **KaTeX Working Paper PDF:** [`paper/minwage_51state_working_paper_KaTeX.pdf`](paper/minwage_51state_working_paper_KaTeX.pdf) (visually QA'd page-by-page)
- **LaTeX Source (Overleaf-ready):** [`paper/minwage_51state_working_paper.tex`](paper/minwage_51state_working_paper.tex)
- **v2.0 Figures:** `figures/fig4_v2_org_cs2021_event_study.png`, `figures/fig5_v2_org_bunching_and_ddd.png` (plus v1.0 `fig1–fig3`)
- **Code:** `code/run_v2_org_analysis.py`, `code/generate_paper_figures.py`
- **Receipts:** `results/v2_org_hourwage_ind1990_receipt.json`, `results/v2_org_balanced_2014_2022_check.json`, `results/full_51state_ipums_dol_receipt.json`

*Privacy:* Raw IPUMS CPS microdata (`cps_00001.csv.gz`, `cps_00002.csv.gz`) are **never** redistributed in this repository per IPUMS license.
