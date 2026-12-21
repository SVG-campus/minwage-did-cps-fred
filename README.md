# minwage-did-cps-fred

> **Princeton IRS / Public Finance Flagship** | **Format:** Pure Code + Math + LaTeX/KaTeX Working Paper + AEA Replication | **Status:** **100% Complete (v2.1 + X10 Kaitz + X27 AEA Checklist)**

Combines **6.18 million IPUMS CPS records** across **all 51 U.S. jurisdictions**:
- **v1.0 — CPS ASEC (2014–2025; `2,036,923` rows):** Annual earnings reference years `2013–2024` (exposes division bias & booming-state confounding in `BA+` placebo `+0.0175, p=0.0062`).
- **v2.0 — CPS Basic Monthly ORG (`MISH=4,8`, 2014–2025; `4,142,199` rows; `745,328` valid direct `HOURWAGE`):** Eliminates `BA+` confounding (`+0.0024, WCB p=0.7510`) and `Q90` drift (`+0.0019, p=0.9262`).
- **v2.1 — Modern Staggered Robustness:** **Sun & Abraham (2021) IW**, **Synthetic DiD (2017 cohort)**, **Rambachan & Roth (2023) `Δ^RM(M̄)`**, **No-Tip-Credit (7 states) vs. Tip-Credit (44 jurisd.) `Q10`**, and drop-COVID 2020 check.
- **X10 — Continuous Kaitz & Log-MW Elasticities** (fixed 2014 median hourly wage denominator, balanced `2014–2022`, `459` cells).
- **X27 — AEA Data Editor 2026 Replication Checklist** (`REPLICATION_AEA_CHECKLIST.md`).

> **RA Data-Audit Catch (April 2023 Census Break):** Unrounded direct `HOURWAGE` stops cleanly after **March 2023** (`Jan=5,880, Feb=5,538, Mar=5,566, Apr–Dec=0`; replaced by rounded `HOURWAGE2`). Balanced **`2014–2022`** (`459` cells) confirms every headline result.

## Headline Results (`G = 51` Jurisdictions: `31` Treated, `20` Clean Controls)

| Estimator / Margin | Food Service (`IND1990=641`) | Young `18–25 ≤HS` | Retail (`580–691`) / `BA+` Placebo |
| --- | ---: | ---: | ---: |
| **TWFE (`Δ log w`, Webb WCB)** | **`+0.0371`** (`p=0.0025`, WCB `0.0170`) | **`+0.0290`** (WCB `0.0020`) | Retail **`+0.0232`** (`p=0.0004`) / `BA+` **`+0.0024`** (`p=0.741`) |
| **Callaway & Sant'Anna (2021)** | **`+0.0558`** (`p_boot<0.0001`, pre `|t|=1.847`) | `+0.0326` (`p_boot=0.0013`, pre `|t|=2.47`) | — |
| **Sun & Abraham (2021) IW** | **`+0.0452`** (`p_boot<0.0001`) | **`+0.0291`** (`p_boot=0.0011`) | — |
| **Synthetic DiD (2017, `n=5` vs 20)** | **`+0.0626`** (`p_plac=0.0397`, 16.98 eff.) | **`+0.0561`** (`p_plac=0.0066`, 17.71 eff.) | — |
| **Rambachan–Roth `Δ^RM(M̄)` (`k=+2`)** | **`M̄ = 1.50`** | `M̄ = 0.25` | — |
| **X10 `log(mw_real)` Elasticity** | **`+0.1866`** (`t=4.87`, `p<0.0001`) | — | Retail **`+0.1236`** (`t=6.64`) / `BA+` `+0.0302` (`p=0.218`) |
| **X10 Kaitz Semi-Elasticity** | **`+0.2467`** (`t=6.16`, `p<0.0001`) | — | Retail **`+0.1605`** (`t=7.57`) / `BA+` `+0.0372` (`p=0.243`) |

- **No-Tip-Credit (7 states: `AK, CA, MN, MT, NV, OR, WA`) vs. Tip-Credit (44 jurisd.) `Q10`:** SE cuts nearly in half (`0.0319` vs. `0.0610`).
- **Extensive Employment (`≤HS`, `n=921,394`):** `+0.0014 (p=0.699)`; **Hours (`Food 641`, `n=54,955`):** `−0.178 hrs (p=0.516)`.
- **Drop-COVID 2020 Food `641`:** **`+0.0383 (p=0.0021)`**.

## Working Paper, Figures & Replication Files
- **KaTeX Working Paper PDF (v2.1 + X10, visually QA'd):** [`paper/minwage_51state_working_paper_KaTeX.pdf`](paper/minwage_51state_working_paper_KaTeX.pdf)
- **AEA Replication Checklist (`X27`):** [`REPLICATION_AEA_CHECKLIST.md`](REPLICATION_AEA_CHECKLIST.md)
- **Figures:** `fig1–fig3` (v1.0), `fig4_v2_org_cs2021_event_study.png`, `fig5_v2_org_bunching_and_ddd.png`, `fig6_v21_tipped_and_synthdid.png`
- **Receipts:** `results/v2_org_hourwage_ind1990_receipt.json`, `results/v2_org_balanced_2014_2022_check.json`, `results/v21_upgrades_receipt.json`, `results/x10_kaitz_continuous_did.json`

*Privacy:* Raw IPUMS CPS microdata (`cps_00001.csv.gz`, `cps_00002.csv.gz`) are **never** redistributed in this repository per IPUMS license.
