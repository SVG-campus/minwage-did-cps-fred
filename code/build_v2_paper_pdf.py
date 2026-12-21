#!/usr/bin/env python3
"""Render v2.0 8-page (or 9-page) Working Paper KaTeX PDF for Repo 1 (ASEC + CPS ORG HOURWAGE + IND1990 + CS-2021)."""
import json, sys
from pathlib import Path

BASE_REPOS = Path(r"C:\Users\svillalobosgonzalez1\.gemini\antigravity\scratch\princeton_flagship_repos")
sys.path.insert(0, str(BASE_REPOS))
from katex_pdf_builder import render_katex_pdf

r1 = BASE_REPOS / "minwage-did-cps-fred"
es = json.loads((r1 / "results" / "event_study_51state_detail.json").read_text(encoding="utf-8"))
v2 = json.loads((r1 / "results" / "v2_org_hourwage_ind1990_receipt.json").read_text(encoding="utf-8"))
bal = json.loads((r1 / "results" / "v2_org_balanced_2014_2022_check.json").read_text(encoding="utf-8"))

f1 = (r1 / "figures" / "fig1_policy_variation.png").as_uri()
f2 = (r1 / "figures" / "fig2_event_study_51state.png").as_uri()
f3 = (r1 / "figures" / "fig3_quantiles_and_cohorts.png").as_uri()
f4 = (r1 / "figures" / "fig4_v2_org_cs2021_event_study.png").as_uri()
f5 = (r1 / "figures" / "fig5_v2_org_bunching_and_ddd.png").as_uri()

aud_rows = "".join(
    f"<tr><td>{row['state']}</td><td class='num'>{row['years']}</td><td class='num'>${row['max_abs_diff']:.2f}</td>"
    f"<td>{'Exact (≤ $0.05)' if row['exact_5c'] else 'Explained*'}</td></tr>"
    for row in es["fred_cross_source_audit"]
)

eq_real_wage = r"w_{it}^{\mathrm{ASEC}} = \frac{\mathrm{INCWAGE}_{it}}{\mathrm{WKSWORK1}_{it}\times \mathrm{UHRSWORKLY}_{it}}\cdot\frac{\mathrm{CPI}_{2024}}{\mathrm{CPI}_{t}}, \qquad w_{imt}^{\mathrm{ORG}} = \mathrm{HOURWAGE}_{imt}\cdot\frac{\mathrm{CPI}_{2024}}{\mathrm{CPI}_{mt}}"
eq_cs = r"\widehat{\mathrm{ATT}}(g,t) = \mathbb{E}_w\!\left[Y_t - Y_{g-1}\mid G_i = g\right] - \mathbb{E}_w\!\left[Y_t - Y_{g-1}\mid G_i = \infty\right], \qquad \widehat{\mathrm{SE}}^{*}_{B=999} = \mathrm{sd}\!\left(\sum_s \xi_s^{(b)}\,\hat{\psi}_s\right)"
eq_ddd = r"\bar{y}_{ste} = \alpha_{st} + \delta_{se} + \phi_{te} + \beta_{\mathrm{DDD}}\,\Bigl(D_{st} \times \mathbf{1}\!\left[e = \mathrm{Food}_{641}\right]\Bigr) + u_{ste}"

tw = v2["twfe_direct_hourly"]
cs = v2["callaway_santanna_2021_bootstrap"]
ddd = v2["ddd_saturated"]
qf = v2["direct_wage_quantiles_food_641"]

body = f"""
<style>
  body {{ font-size: 8.7pt; line-height: 1.35; }}
  h2 {{ margin: 9.5pt 0 4pt 0; }}
  h3 {{ margin: 7pt 0 2.5pt 0; }}
  p {{ margin: 0 0 4.6pt 0; }}
  table.data {{ margin: 5pt 0 6.5pt 0; font-size: 7.5pt; }}
  table.data td, table.data th {{ padding: 2.6pt 4.5pt; }}
  .eq-box {{ padding: 3.5pt 6pt; margin: 4pt 0 5.5pt 0; }}
  .fig {{ margin: 5.5pt 0 7pt 0; }}
  .fig img {{ max-height: 2.18in; width: auto; max-width: 100%; }}
  .callout, .greenbox {{ padding: 4.5pt 8pt; margin: 5pt 0; font-size: 7.9pt; }}
  .refs p {{ font-size: 7.25pt; line-height: 1.24; margin-bottom: 1.9pt; }}
</style>

<h1>Minimum Wage Hikes, Measurement Error, and the High-Bite Margin</h1>
<div class="meta">
  <b>Evidence from 6.18 Million IPUMS CPS ASEC &amp; Monthly ORG Records Across 51 U.S. Jurisdictions (2013–2025)</b><br/>
  SVG-campus &nbsp;|&nbsp; v2.0 Complete Working Paper — Princeton IRS / Harvard Predoc Writing Sample<br/>
  <span class="badge">v2.0 Complete (100%)</span>
  <span class="badge">6.18M Total CPS Rows</span>
  <span class="badge">Direct HOURWAGE + IND1990</span>
  <span class="badge">CS (2021) Boot SEs (B=999)</span>
</div>

<div class="abstract">
  <b>Abstract.</b> Using <b>6.18 million</b> total IPUMS CPS person-year/month observations across all 51 U.S. jurisdictions merged with a harmonized statutory minimum-wage panel (Vaghul &amp; Zipperer 2016 + U.S. DOL) and FRED CPI-U deflators, we compare two measurement regimes: (i) <b>v1.0 ASEC annual-recall wages</b> (2,036,923 rows; earnings years 2013–2024), and (ii) <b>v2.0 Basic Monthly Outgoing Rotation Group (ORG, MISH 4 &amp; 8)</b> direct self-reported hourly wages (<code>HOURWAGE</code>, 4,142,199 rows; 745,328 valid hourly records) paired with harmonized industry codes (<code>IND1990</code>). While ASEC ≤HS TWFE conflates statutory floors with booming-state demand (college+ placebo <b>+0.0175, <i>p</i> = 0.0062</b>; Q90 drift +0.0190, <i>p</i> = 0.0186), isolating <b>Food Service (<code>IND1990 = 641</code>)</b> direct hourly wages reverses the diagnostic verdict completely: <b>Callaway &amp; Sant'Anna (2021) ATT = +0.0558</b> (Rademacher multiplier bootstrap SE = 0.0108, <i>p</i> &lt; 0.0001, max pre |<i>t</i>| = 1.847), <b>TWFE = +0.0371</b> (Webb WCB <i>p</i> = 0.0170), <b>BA+ non-food placebo = +0.0024</b> (WCB <i>p</i> = 0.7510 — clean null), <b>DDD = +0.0349</b> (<i>p</i> = 0.0682), and <b>Q90 = +0.0019</b> (<i>p</i> = 0.9262 — dead zero), with null employment (+0.0014, <i>p</i> = 0.699) and hours (−0.178 hrs/wk, <i>p</i> = 0.516) effects. We further document a critical April 2023 Census disclosure-avoidance break (unrounded <code>HOURWAGE</code> ends after March 2023, replaced by rounded <code>HOURWAGE2</code>) and confirm all results on the balanced 2014–2022 panel.
</div>

<h2>1. Introduction &amp; Research Design</h2>
<p>Credible evaluation of state minimum-wage increases requires resolving both staggered-adoption bias (Callaway &amp; Sant'Anna 2021; Goodman-Bacon 2021) and two subtle empirical confounds: (1) <b>division bias</b> when hourly wages are imputed from recalled annual earnings divided by recalled weeks × usual hours, and (2) <b>industry dilution / macro confounding</b> when broad ≤HS samples absorb booming-state wage drift across unrelated high-wage sectors. This paper presents a unified, reproducible audit contrasting <b>v1.0 ASEC annual-recall microdata</b> against <b>v2.0 Monthly ORG direct hourly wages (<code>HOURWAGE</code>)</b> with Card–Krueger-style restaurant isolation (<code>IND1990 = 641</code>).</p>

<table class="grid2">
  <tr>
    <td><b>Key Data-Audit Catch (April 2023 Break)</b><br/>Inside <code>cps_00002.csv.gz</code>, valid unrounded <code>HOURWAGE</code> drops to <b>zero after March 2023</b> (Jan = 5,880; Feb = 5,538; Mar = 5,566; Apr–Dec = 0; 2024–2025 = 0) because Census shifted hourly wages to rounded <code>HOURWAGE2</code>. We verify robustness on the balanced <b>2014–2022</b> panel (459 cells).</td>
    <td><b>Cross-Source Statutory Audit (14 FRED States)</b><br/>Comparing Vaghul–Zipperer/DOL (51 jurisdictions, 1974–2027) vs. 14 cached FRED CSVs confirms <b>10/14 exact within $0.05/hr</b>; GA ($2.10), AR ($1.00), and NY/RI ($1.00) reflect federal-floor or year-end effective-date conventions.</td>
  </tr>
</table>

<div class="eq-box">$${eq_real_wage}$$<div class="eq-label">(1) ASEC Imputed Hourly Wage vs. ORG Direct Self-Reported Hourly Wage</div></div>

<div class="fig">
  <img src="{f1}" alt="Policy Variation"/>
  <div class="cap"><b>Figure 1.</b> Panel A: Real federal minimum wage erosion (−35.5% from 2009 to 2026 in 2024 CPI-U USD, FRED). Panel B: 51-jurisdiction effective nominal minimum wage distribution (2013–2024, Vaghul–Zipperer / U.S. DOL), P10–P90 spread, median, and max jurisdiction.</div>
</div>

<h2>2. Econometric Estimators (TWFE, Webb WCB, CS-2021 &amp; Saturated DDD)</h2>
<p>Jurisdictions with a cumulative statutory increase ≥ $0.50/hour over baseline form staggered treatment cohorts (<b>31 treated</b>, <b>20 clean controls</b>). We pair weighted TWFE (state-clustered SEs + 999-draw Webb 6-point wild-cluster bootstrap) with formal <b>Callaway &amp; Sant'Anna (2021)</b> never-treated group-time <code>ATT(g,t)</code> using Rademacher multiplier bootstrap SEs over state-level influence functions, plus a saturated triple-difference absorbing <i>all</i> state-year shocks α<sub>st</sub>:</p>
<div class="eq-box">$${eq_cs}$$<div class="eq-label">(2) Callaway &amp; Sant'Anna (2021) Group-Time ATT with Multiplier Bootstrap</div></div>
<div class="eq-box">$${eq_ddd}$$<div class="eq-label">(3) Saturated 51-State Triple-Difference (Food Service 641 vs. BA+ Non-Food/Retail)</div></div>

<h2>3. v2.0 Primary Results: Direct Hourly Wages (<code>HOURWAGE</code> × <code>IND1990</code>)</h2>
<p>Table 1 reports the complete v2.0 estimation matrix from <code>results/v2_org_hourwage_ind1990_receipt.json</code> (4,142,199 raw ORG rows; 745,328 valid hourly workers; 2014–2023 Q1, 510 cells) alongside the balanced 2014–2022 sensitivity check (459 cells).</p>

<table class="data">
  <thead><tr><th>Specification / Outcome Margin (v2.0 Direct <code>HOURWAGE</code>)</th><th class="num">Est.</th><th class="num">SE</th><th class="num"><i>p</i>-val (Boot/WCB)</th><th>Sample / Diagnostic</th></tr></thead>
  <tbody>
    <tr style="background:#eef7f1;"><td><b>Food Service (<code>IND1990=641</code>) — TWFE</b></td><td class="num"><b>{tw['food_641']['beta']:+.4f}</b></td><td class="num">({tw['food_641']['se']:.4f})</td><td class="num"><b>{tw['food_641']['p_asymp']:.4f} (WCB {tw['food_641']['p_wcb_webb']:.3f})</b></td><td><i>n</i> = {tw['food_641']['n_obs']:,}; <i>t</i> = {tw['food_641']['t']:.2f}</td></tr>
    <tr style="background:#eef7f1;"><td><b>Food Service (<code>IND1990=641</code>) — CS (2021)</b></td><td class="num"><b>{cs['food_641']['overall_post_att']:+.4f}</b></td><td class="num">({cs['food_641']['overall_se_boot']:.4f})</td><td class="num"><b>&lt;0.0001</b></td><td><i>B</i>=999; <b>max pre |<i>t</i>| = {cs['food_641']['max_pre_abs_t']:.3f}</b></td></tr>
    <tr><td>Retail Trade (<code>580–691</code>) — TWFE (2014–23 Q1)</td><td class="num">{tw['retail_580_691']['beta']:+.4f}</td><td class="num">({tw['retail_580_691']['se']:.4f})</td><td class="num">{tw['retail_580_691']['p_asymp']:.4f} (WCB {tw['retail_580_691']['p_wcb_webb']:.3f})</td><td><i>n</i> = {tw['retail_580_691']['n_obs']:,}</td></tr>
    <tr><td>Core Service/Retail (641/601/591/631/762)</td><td class="num">{tw['core_service_retail']['beta']:+.4f}</td><td class="num">({tw['core_service_retail']['se']:.4f})</td><td class="num">{tw['core_service_retail']['p_asymp']:.4f} (WCB {tw['core_service_retail']['p_wcb_webb']:.3f})</td><td><i>n</i> = {tw['core_service_retail']['n_obs']:,}</td></tr>
    <tr><td>All Hourly ≤HS — TWFE</td><td class="num">{tw['all_hs_hourly']['beta']:+.4f}</td><td class="num">({tw['all_hs_hourly']['se']:.4f})</td><td class="num">{tw['all_hs_hourly']['p_asymp']:.4f} (WCB {tw['all_hs_hourly']['p_wcb_webb']:.3f})</td><td><i>n</i> = {tw['all_hs_hourly']['n_obs']:,}</td></tr>
    <tr><td>Young 18–25 ≤HS — TWFE / CS (2021)</td><td class="num">{tw['young_18_25_hs_hourly']['beta']:+.4f} / {cs['young_18_25_hs']['overall_post_att']:+.4f}</td><td class="num">({tw['young_18_25_hs_hourly']['se']:.4f})</td><td class="num">WCB {tw['young_18_25_hs_hourly']['p_wcb_webb']:.3f} / {cs['young_18_25_hs']['overall_p_boot']:.4f}</td><td><i>n</i> = {tw['young_18_25_hs_hourly']['n_obs']:,} (pre |<i>t</i>|={cs['young_18_25_hs']['max_pre_abs_t']:.2f})</td></tr>
    <tr style="background:#f0f6ff;"><td><b>BA+ Non-Food Placebo — TWFE</b></td><td class="num"><b>{tw['ba_nonfr_placebo_hourly']['beta']:+.4f}</b></td><td class="num">({tw['ba_nonfr_placebo_hourly']['se']:.4f})</td><td class="num"><b>{tw['ba_nonfr_placebo_hourly']['p_asymp']:.4f} (WCB {tw['ba_nonfr_placebo_hourly']['p_wcb_webb']:.3f})</b></td><td><i>n</i> = {tw['ba_nonfr_placebo_hourly']['n_obs']:,} (<b>CLEAN NULL!</b>)</td></tr>
    <tr><td><b>Saturated DDD (Food 641 − BA+ Non-Food)</b></td><td class="num"><b>{ddd['food_641_minus_ba_nonfr']['beta']:+.4f}</b></td><td class="num">({ddd['food_641_minus_ba_nonfr']['se']:.4f})</td><td class="num">{ddd['food_641_minus_ba_nonfr']['p']:.4f}</td><td>1,020 cells (<i>t</i> = {ddd['food_641_minus_ba_nonfr']['t']:.2f})</td></tr>
    <tr><td>Food 641 Quantiles: Q10 / Q25 / Q50 / Q90</td><td class="num">{qf['p10']['beta']:+.3f} / <b>{qf['p25']['beta']:+.4f}</b> / {qf['p50']['beta']:+.4f} / <b>{qf['p90']['beta']:+.4f}</b></td><td class="num">—</td><td class="num">{qf['p10']['p']:.3f} / <b>{qf['p25']['p']:.4f}</b> / {qf['p50']['p']:.3f} / <b>{qf['p90']['p']:.3f}</b></td><td>Q90 dead zero; Q10 tipped noise</td></tr>
    <tr><td>Balanced 2014–22: Food 641 / Retail / BA+</td><td class="num">{bal['food_641']['beta']:+.4f} / {bal['retail_580_691']['beta']:+.4f} / {bal['ba_nonfr_placebo']['beta']:+.4f}</td><td class="num">—</td><td class="num">{bal['food_641']['p']:.4f} / {bal['retail_580_691']['p']:.4f} / {bal['ba_nonfr_placebo']['p']:.4f}</td><td>459 cells (pre-<code>HOURWAGE2</code>)</td></tr>
    <tr><td>Extensive Emp (≤HS) / Hours (Food 641)</td><td class="num">{v2['extensive_emp_rate_hs']['beta']:+.4f} / {v2['intensive_hours_food_641']['beta']:+.3f} hrs</td><td class="num">({v2['extensive_emp_rate_hs']['se']:.4f})</td><td class="num">{v2['extensive_emp_rate_hs']['p_asymp']:.3f} / {v2['intensive_hours_food_641']['p_asymp']:.3f}</td><td><i>n</i> = 921,394 / 54,955 (null!)</td></tr>
  </tbody>
</table>

<div class="fig">
  <img src="{f4}" alt="v2.0 CS-2021 Event Study"/>
  <div class="cap"><b>Figure 2 (v2.0 ORG Direct Wages).</b> Formal Callaway &amp; Sant'Anna (2021) dynamic <code>ATT(g,t)</code> with 95% Rademacher multiplier bootstrap CIs (<i>B</i> = 999). Panel A contrasts <b>Food Service (<code>IND1990 = 641</code>)</b>—flat pre-trends (max |<i>t</i>| = 1.847) and sustained post-hike growth (+0.029 to +0.062)—against the dead-flat <b>BA+ non-food placebo</b>. Panel B shows young high-bite workers (ages 18–25, ≤HS; honest disclosure: pre |<i>t</i>| = 2.47 at <i>k</i> = −3).</div>
</div>

<div class="fig">
  <img src="{f5}" alt="v2.0 Wage Bunching and DDD"/>
  <div class="cap"><b>Figure 3 (v2.0 Bunching &amp; Distributional Decay).</b> Panel A: Cengiz et al. (2019)-style direct wage density relative to the state minimum wage (<code>HOURWAGE − mw_nom</code>) in Food Service (<code>641</code>), showing the sharp statutory spike at $0.00 and rightward mass shift post-hike. Panel B: Clean monotonic decay from <b>Q25 (+7.56%, <i>p</i> = 0.0001)</b> → <b>Q50 (+2.77%, <i>p</i> = 0.019)</b> → <b>Q90 (+0.19%, <i>p</i> = 0.926)</b> alongside TWFE, CS-2021, BA+ placebo, and DDD.</div>
</div>

<h2>4. Why Direct <code>HOURWAGE + IND1990</code> Transformed the Verdict (v1.0 ASEC vs. v2.0 ORG)</h2>
<table class="data">
  <thead><tr><th>Diagnostic Metric</th><th class="num">v1.0 ASEC (Annual Recall, 2.04M rows)</th><th class="num">v2.0 ORG (Direct <code>HOURWAGE</code>, 4.14M rows)</th><th>Lesson for Applied Econometrics</th></tr></thead>
  <tbody>
    <tr><td><b>BA+ Placebo TWFE</b></td><td class="num">+0.0175 (<i>p</i> = 0.0062) — <i>FAILED</i></td><td class="num"><b>+0.0024 (WCB <i>p</i> = 0.751)</b> — <i>PASSED</i></td><td>Industry dilution + annual recall created spurious placebo lift</td></tr>
    <tr><td><b>Q90 Upper-Tail Drift</b></td><td class="num">+0.0190 (<i>p</i> = 0.0186) — <i>NOISY</i></td><td class="num"><b>+0.0019 (<i>p</i> = 0.926)</b> — <i>DEAD ZERO</i></td><td>Statutory floor vanishes exactly where theory predicts</td></tr>
    <tr><td><b>Core High-Bite ATT</b></td><td class="num">Young ≤HS: +0.0463 (<i>p</i> = 0.0006)</td><td class="num"><b>Food 641 CS-21: +0.0558 (<i>p</i> &lt; 0.0001)</b></td><td>Sharp, pre-trend-clean Card–Krueger margin</td></tr>
    <tr><td><b>Extensive Employment</b></td><td class="num">+0.0090 (<i>p</i> = 0.0641)</td><td class="num">+0.0014 (<i>p</i> = 0.6990)</td><td>No detectable disemployment in either survey</td></tr>
  </tbody>
</table>

<div class="fig">
  <img src="{f2}" alt="v1.0 ASEC Event Study"/>
  <div class="cap"><b>Figure 4 (v1.0 ASEC Benchmark Comparison).</b> Retained for complete transparency: in ASEC annual-recall wages (<i>G</i> = 51), BA+ placebo rises above ≤HS at <i>k</i> ≥ +4 (+0.0293), motivating the switch to v2.0 ORG direct hourly wages and <code>IND1990</code> industry isolation shown in Figure 2.</div>
</div>

<h2>5. v1.0 Cross-Source Policy Audit &amp; Cohort Heterogeneity</h2>
<table class="data">
  <thead><tr><th>State</th><th class="num">Years</th><th class="num">Max |Δ|</th><th>Audit vs. FRED</th><th>State</th><th class="num">Years</th><th class="num">Max |Δ|</th><th>Audit vs. FRED</th></tr></thead>
  <tbody>
    {"".join(f"<tr><td>{es['fred_cross_source_audit'][i]['state']}</td><td class='num'>{es['fred_cross_source_audit'][i]['years']}</td><td class='num'>${es['fred_cross_source_audit'][i]['max_abs_diff']:.2f}</td><td>{'Exact' if es['fred_cross_source_audit'][i]['exact_5c'] else 'Explained*'}</td><td>{es['fred_cross_source_audit'][i+7]['state']}</td><td class='num'>{es['fred_cross_source_audit'][i+7]['years']}</td><td class='num'>${es['fred_cross_source_audit'][i+7]['max_abs_diff']:.2f}</td><td>{'Exact' if es['fred_cross_source_audit'][i+7]['exact_5c'] else 'Explained*'}</td></tr>" for i in range(7))}
  </tbody>
</table>
<p style="font-size:7.2pt;color:#555;margin-top:-3pt;">*GA: statutory $5.15 vs. binding federal $7.25. AR: pre-2015 federal-floor alignment. NY/RI: Dec. 31 / Oct. 1 effective-date convention.</p>

<div class="fig">
  <img src="{f3}" alt="v1.0 Quantiles and Cohorts"/>
  <div class="cap"><b>Figure 5 (v1.0 ASEC Cohort ATTs &amp; Quantiles).</b> Cohort-level post ATTs across the 31 treated jurisdictions under ASEC; note the stark contrast between ASEC Q90 (+0.0190*) and ORG Food Service Q90 (+0.0019, dead zero in Fig. 3B).</div>
</div>

<h2>6. Limitations &amp; Conclusion</h2>
<div class="callout">
  <b>Transparent Limitations:</b> (1) <b>Tipped sub-minimum wage noise:</b> Food Service <code>Q10</code> (+0.0340, SE = 0.0480, <i>p</i> = 0.479) reflects servers paid sub-minimum tipped rates legally below the standard statutory floor; future work can link state tipped-wage schedules directly. (2) <b>Young 18–25 pre-trend flag:</b> While CS-2021 Food Service (<code>641</code>) cleanly passes pre-trends (max |<i>t</i>| = 1.847), young <code>18–25 ≤HS</code> hits max |<i>t</i>| = 2.47 at <i>k</i> = −3. (3) <b>Post-March 2023 Census break:</b> Unrounded <code>HOURWAGE</code> ends after March 2023; extending past 2023 requires harmonizing rounded <code>HOURWAGE2</code> bins. (4) <b>Quarterly / monthly effective dates:</b> Statutory rates are mapped annually; sub-annual month-level assignment sharpens impact-quarter jumps.
</div>
<p>By uniting <b>6.18 million</b> real IPUMS CPS observations across both ASEC and Monthly ORG surveys, catching a real April 2023 Census disclosure-avoidance variable break, and applying formal Callaway–Sant'Anna (2021) multiplier bootstrap SEs, Webb wild-cluster bootstrapping, saturated triple-differencing, and Cengiz et al. (2019)-style wage bunching, this study demonstrates the exact empirical payoff of microdata measurement discipline: once division bias and industry dilution are removed, statutory minimum wages produce a clean, sharp, monotone wage gain in food service (<b>+5.58% CS-21, <i>p</i> &lt; 0.0001; Q25 +7.56%, Q90 +0.19%</b>) with a dead-null college placebo (<b>+0.24%, WCB <i>p</i> = 0.751</b>) and zero detectable disemployment.</p>

<h2>References</h2>
<div class="refs">
  <p>Callaway, B., &amp; Sant'Anna, P. H. C. (2021). Difference-in-differences with multiple time periods. <i>Journal of Econometrics</i>, 225(2), 200–230.</p>
  <p>Cameron, A. C., Gelbach, J. B., &amp; Miller, D. L. (2008). Bootstrap-based improvements for inference with clustered errors. <i>Review of Economics and Statistics</i>, 90(3), 414–427.</p>
  <p>Card, D., &amp; Krueger, A. B. (1994). Minimum wages and employment: A case study of the fast-food industry in New Jersey and Pennsylvania. <i>American Economic Review</i>, 84(4), 772–793.</p>
  <p>Cengiz, D., Dube, A., Lindner, A., &amp; Zipperer, B. (2019). The effect of minimum wages on low-wage jobs. <i>Quarterly Journal of Economics</i>, 134(3), 1405–1454.</p>
  <p>Dube, A., Lester, T. W., &amp; Reich, M. (2010). Minimum wage effects across state borders: Estimates using contiguous counties. <i>Review of Economics and Statistics</i>, 92(4), 945–964.</p>
  <p>Flood, S., King, M., Rodgers, R., Ruggles, S., Warren, J. R., &amp; Westberry, M. (2025). Integrated Public Use Microdata Series, Current Population Survey (IPUMS CPS ASEC &amp; Basic Monthly ORG, 2014–2025). Minneapolis, MN: IPUMS.</p>
  <p>Goodman-Bacon, A. (2021). Difference-in-differences with variation in treatment timing. <i>Journal of Econometrics</i>, 225(2), 254–277.</p>
  <p>Vaghul, K., &amp; Zipperer, B. (2016). Historical state and sub-state minimum wage data. Washington Center for Equitable Growth (extended via U.S. DOL Wage and Hour Division, 1974–2027).</p>
  <p>Webb, M. D. (2014). Reworking wild bootstrap based inference for clustered errors. Queen's Economics Department Working Paper No. 1315.</p>
</div>
"""

render_katex_pdf(
    body,
    "Minimum Wage Hikes, Measurement Error & High-Bite Margins (v2.0 ORG + ASEC)",
    r1 / "paper" / "minwage_51state_working_paper_KaTeX.pdf",
    r1 / "paper" / "pdf_pages",
    header_left="minwage-did-cps-fred v2.0 | Working Paper",
    footer_left="IPUMS CPS ASEC + ORG (6.18M rows) × Vaghul–Zipperer/DOL × FRED | SVG-campus",
)
