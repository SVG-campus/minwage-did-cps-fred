# minwage-did-cps-fred

> **Princeton IRS / Public Finance Flagship** | **Format:** Pure Code + Math + LaTeX/KaTeX Working Paper + AEA Replication | **Status:** **~98% Complete**

Real **IPUMS CPS ASEC (2014–2025; `2,036,923` raw rows)** merged with a harmonized **51-jurisdiction statutory minimum-wage panel** (Vaghul & Zipperer 2016 + U.S. DOL Wage and Hour Division updates, `1974–2027`) and **FRED `CPIAUCSL`** (income reference year `earn_year = YEAR - 1` = `2013–2024`, `ASECWT` weighted, deflated to `2024 USD`).

## Cross-Source Audit (Vaghul–Zipperer/DOL vs. 14 Cached FRED State Series)
- **`10 / 14` states exact (`max |Δ| ≤ $0.05/hr`):** `AZ, DE, ID, KY, ME, NC, ND, NM, PA, UT`.
- **4 benign explained differences:** `GA` (`$2.10` statutory `$5.15` vs. binding federal `$7.25`), `AR` (`$1.00` pre-2015 federal-floor convention), `NY` & `RI` (`$1.00` Dec. 31 / Oct. 1 effective-date convention).

## Verified Results (Real Data, `G = 51` Jurisdictions: `31` Treated, `20` Clean Controls)

| Specification / Margin | Est. (`Δ log wage`) | Clustered SE | `p`-value | Sample / Diagnostic |
| --- | ---: | ---: | ---: | --- |
| `≤HS` — Weighted TWFE DiD | `+0.0108` | `(0.0076)` | `0.1537` | `264,270` workers; **Webb WCB `p=0.1782`** |
| `≤HS` — Cohort-Aligned CS-Style DiD | `+0.0307` | — | — | `max pre \|t\| = 1.819` |
| **College+ (`BA+`) Placebo TWFE** | **`+0.0175`** | `(0.0064)` | **`0.0062`** | `311,004` workers (**booming-state confounding!**) |
| **Saturated DDD (`≤HS − BA+`)** | **`-0.0062`** | `(0.0106)` | **`0.5594`** | `1,224` cells (`α_st, δ_se, φ_te`) |
| Quantile `Q10 / Q25 / Q50 / Q90` (`≤HS`) | `+0.0166 / +0.0155* / +0.0085 / +0.0190*` | — | `0.130 / 0.007 / 0.179 / 0.019` | `Q90` confirms macro shock |
| **High-Bite: Age 18–25, `≤HS`** | **`+0.0463`** | `(0.0134)` | **`0.0006`** | **`43,547` workers (strong bite!)** |
| Extensive Margin: Employment Rate | `+0.0090` | `(0.0049)` | `0.0641` | `465,514` adults (no disemployment) |
| Intensive: Weekly Hrs / Annual Wks | `+0.0783 / +0.1619` | `(0.100) / (0.115)` | `0.435 / 0.159` | Null |

*Note:* Scaling from the earlier `G=14` subsample (where `BA+` placebo was `+0.0024, p=0.846`) to `G=51` exposed booming-state wage confounding — triggering our pre-registered **PIVOT** to saturated DDD and high-bite young workers.

## Working Paper & Figures
- **LaTeX Source (Overleaf-ready):** [`paper/minwage_51state_working_paper.tex`](paper/minwage_51state_working_paper.tex)
- **KaTeX-Typeset Working Paper PDF:** [`paper/minwage_51state_working_paper_KaTeX.pdf`](paper/minwage_51state_working_paper_KaTeX.pdf) (visually QA'd page-by-page)
- **Figures:** `figures/fig1_policy_variation.png`, `figures/fig2_event_study_51state.png`, `figures/fig3_quantiles_and_cohorts.png`
- **Receipts:** `results/full_51state_ipums_dol_receipt.json`, `results/event_study_51state_detail.json`, `results/full_51state_ddd_receipt.json`, `results/full_51state_distributional_receipt.json`

## Remaining 2% (Thesis-Stage Upgrade)
- Swap ASEC annual recall wages for **CPS ORG monthly `HOURWAGE`** + industry bite (`IND1990` food service/retail) + R `did` / `fixest` / `synthdid` multiplier bootstrap SEs.

*Privacy:* Raw IPUMS CPS microdata is **never** redistributed in this repository per IPUMS license.
