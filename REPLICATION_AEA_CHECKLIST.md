# AEA Data Editor Replication-Package Checklist (`X27`)

- [x] **Data availability & privacy statement:** Raw IPUMS CPS microdata (`cps_00001.csv.gz`, `cps_00002.csv.gz`) excluded via `.gitignore` per IPUMS license; exact extract specs documented in `README.md`.
- [x] **Public auxiliary data documented:** Vaghul–Zipperer / U.S. DOL 51-jurisdiction panel, FRED `CPIAUCSL`/`FEDMINNFRWG`/`STTMINWG*` (14 cross-audit states), Opportunity Atlas, Social Capital Atlas.
- [x] **Data-audit anomalies disclosed:** April 2023 Census `HOURWAGE → HOURWAGE2` disclosure-avoidance break (verified cutoff March 2023) + `GA/AR/NY/RI` statutory coding notes + tipped-wage `Q10` noise.
- [x] **Deterministic RNG seeds:** Fixed NumPy/PyTorch seeds across all bootstrap (`B=999` Webb WCB, `B=999` CS-2021 multiplier bootstrap, `B=499` Sun–Abraham IW, `B=500` EB rank CIs).
- [x] **Output receipts committed:** Every table and figure maps 1-to-1 to a committed JSON receipt under `results/`.
- [x] **Formal verification & tests:** Lean `4.37.1` + Mathlib4 `v4.37.1` (`0` errors, `0` `sorry`s, `leanprover/lean-action@v1` CI) and `pytest` (`6/6` passed locally).
- [x] **Claim-ceiling separation:** `C1` (stylized simulations / `v4000` rubric / `N04` GE) clearly separated from `C2` (descriptive real data / OI × SC) and `C2/C3` (real quasi-experimental CPS DiD/DDD/CS-21/SA-21/SynthDiD).
