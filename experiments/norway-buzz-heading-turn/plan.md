# Plan: Do companion foraging buzzes or regular clicks predict minute-scale heading turns off Norway?

- **Track:** `[NEW]` (follow-up to [T-3847](../../theories/current/norway-heading.md) and [T-401](../../theories/failed/norway-pair-separation.md))
- **Owner:** `@hstlx` (with Gemini)
- **Status:** Frozen pre-scoring plan (paired-tag heading outcomes sealed prior to this commit)
- **Date:** 2026-12-29

## Goal and competing explanations

This study directly tests the open next step of [T-3847](../../theories/current/norway-heading.md) (*"Use the table `headings.csv.gz` to ask whether a whale changes its way after a sound"*): **when one tagged male sperm whale off Norway ($A$) emits a foraging buzz (`BUZZ`, primary arm) or active regular search clicks (`RC`, secondary arm) during minute $t$, does another simultaneously tagged whale ($B$) make a larger minute-scale compass heading turn ($|\Delta\text{heading}|$) in the following minute $t+1$, beyond $B$'s own prior turning rate, own foraging state, pitch, and depth?**

- **Listener response explanation:** If whale $B$ hears whale $A$'s feeding buzz or regular click train and alters its search trajectory (turning toward, away from, or reorienting around $A$), then adding $A$'s strictly past acoustic cue $X^{\text{cue}}_t$ to $B$'s own prior-behavior model $M_0$ will reduce out-of-day Leave-One-Day-Out (LODO) mean squared error (MSE) for $Y_{t+1}$, beat within-day circular time-shifts of $A$'s timeline, beat a future-cue placebo ($X^{\text{cue}}_{t+2}$), and appear more strongly in proximate/uncertain-range pairs than in distant negative-control pairs (23–59 km apart).
- **Strongest competing explanation (shared foraging periodicity & own-state autocorrelation):** Tagged males off Norway exhibit ~50–60 min foraging dive cycles ([T-401](../../theories/failed/norway-pair-separation.md)) and turn sharply during their own foraging bouts. Any raw correlation between $A$'s buzzes and $B$'s turns can arise from synchronized dive phases or $B$'s own ongoing foraging rather than acoustic reception. Under this rival, $M_1 = M_0 + X^{\text{cue}}_t$ will fail to beat $M_0$ out-of-day, fail against circular time shifts or the future-cue placebo, or behave no differently on distant pairs (23–59 km apart, where buzzes are physically inaudible).

## Closest study, shared encounters, and progress-bar scope

- **Closest studies:** [T-3847](../../theories/current/norway-heading.md) (built `headings.csv.gz` and tested simultaneous heading alignment without clicks; undecided), [T-4258](../../theories/failed/turn-to-hunter.md) (tested bearing turns toward buzzes on Blake Escarpment landers >1 km apart; retired for large prompt turns), and [T-401](../../theories/failed/norway-pair-separation.md) (audited inter-whale separation across all 2005–2019 Norwegian paired tags).
- **Shared encounters and progress-bar check:** Reuses `S2648R` Norwegian deployments (2005, 2017, 2019), already used in `T-401`, `T-1655`, `T-2002`, and `T-3847`, though `headings.csv.gz` has not previously been scored against companion `BUZZ`/`RC` events. Because these encounters are reused and only one pair (`sw19_241a/b`) has verified sustained proximity, **this study cannot pass any Stage 4 (Listener) progress-bar check** even if positive; its purpose is to test whether the new `T-3847` minute-heading table contains any candidate acoustic turn response that would justify targeted follow-up on fresh proximate multi-tag deployments.

## Inputs and version verification

Both inputs are audited, CC BY 4.0 derived tables already committed in this repository from [S2648R](../../SOURCES.md#s2648r-norwegian-sound-intervals) (Alec Burslem, Patrick Miller, and Saana Isojunno, OSF `g698z`, crediting the Andenes 2005 and 3S field teams):

| File | SHA-256 | Role |
| --- | --- | --- |
| `experiments/tagged-course/norway/headings.csv.gz` | `40861bc52ad8806c68e23821bbb3bee837b227b464123b85f6d0d28b3433759b` | Minute-by-minute compass heading (`heading_deg`), `pitch_deg`, `least_depth_m`, `sonar`, `session`, `usable` ([T-3847](../../theories/current/norway-heading.md)) |
| `experiments/dc-blackfish-audit/extract/s2648r_audit_rc_buzz.csv.gz` | `68d88fb970c1ad06bb1cf91c164db3cca8798b9c39ae91916c93977f2cc6a52d` | Second-level `GMTtime`, `duration`, and `label` (`RC`, `BUZZ`) from `S2648R` ([double-clicks-as-blackfish](../../discoveries/double-clicks-as-blackfish.md)) |

Both files share the exact `S2648R` clock frame (including the uniform `-7,200 s` offset on 2005 tags, so caller and listener timestamps align directly within each deployment day).

## Exact eligibility, panels, and exclusions

1. **Excluded tags:**
   - Same-whale double deployments (`sw19_248a/b`, `sw19_250a/b`, per [T-95/#164](../../theories/failed/two-tags.md)).
   - Broken-compass tags (`usable == 'no'`: all 2016 tags including `sw16_134a/b`, and `sw17_184a`, per `T-3847`).
   - Non-overlapping pair (`sw19_253b/c`, separated by >2 h).
   - Depth-sensor-failed tag `sw19_255d` is omitted from the depth-controlled primary panel and reported separately in a depth-free sensitivity check.
2. **Primary Panel (5 deployment days, 13 directed caller → listener pairs):**
   - `2019-08-29`: `sw19_241b → sw19_241a` (`usable=yes`; **sole pair with positive proximity evidence** in `T-401`: 3.34 km at tag-on, *"Diving synchronously"*, parallel NW tracks; `241b` has acoustic audit rows while `241a` has checked compass headings).
   - `2019-09-16`: `sw19_259a ↔ sw19_259b` (`usable=yes`; 4.79 km at tag-on, baseline-only, range uncertain).
   - `2019-09-12`: `sw19_255b ↔ sw19_255c` (`usable=yes`; 6.36 km at tag-on, diverging to ≥5.28 km during exposure).
   - `2017-07-01`: `sw17_182a ↔ sw17_182b` (`usable=care`; constant +5.5° true-north offset cancels identically in $\Delta\text{heading}$; `S299R` Baseline range 5.3–22.8 km).
   - `2005-07-18`: `sw05_199a ↔ sw05_199b ↔ sw05_199c` (6 directed pairs; `usable=care`; unlocalized, `199a/b` seen within a few hundred metres once).
3. **Distant Negative Control Panel (3 deployment-pair groups, 8 directed pairs, 23–59 km apart per `T-401`):**
   - `2017-07-05`: `sw17_186a ↔ sw17_186b` (`usable=yes`; 40.4–54.1 km in Baseline).
   - `2019-09-02`: `sw19_244a ↔ sw19_245a` (`usable=yes`; 21.2–30 km).
   - `2019-09-12-X`: `sw19_254a ↔ sw19_255b`, `sw19_254a ↔ sw19_255c` (`usable=yes`; 52.2–58.6 km, separate experiments CEE08 vs CEE09).
4. **Eligible minute $t$ for directed pair $(A \to B)$:**
   - Listener $B$ has three consecutive 1-minute rows $(t-1, t, t+1)$ with $|(T_t - T_{t-1}) - 60| \le 1\text{ s}$ and $|(T_{t+1} - T_t) - 60| \le 1\text{ s}$.
   - Post-tagging buffer and caller coverage: $T_t \ge \max(T^{\text{first}}_B, T^{\text{first}}_A) + 1800\text{ s}$ and $T_t + 60 \le T^{\text{last}}_A$, where $T^{\text{first}}_A, T^{\text{last}}_A$ are the earliest and latest `RC`/`BUZZ` timestamps of caller $A$.
   - No sonar: `sonar == 'no'` on all three rows $(t-1, t, t+1)$ of $B$.
   - Valid sensors and pitch guard: finite `heading_deg`, `pitch_deg`, `least_depth_m` on required rows, and `|pitch_deg| <= 60.0` on both $t$ and $t+1$ (per `T-3847` gimbal-error warning at steep pitch).
   - **Blinded eligible counts (verified before reading any paired heading):**
     - Primary Panel: **5,071** pair-minutes (**1,050** `A_buzz` minutes; `sw19_241b → 241a` has 739 eligible minutes and 204 `A_buzz` minutes).
     - Distant Negative Control Panel: **2,117** pair-minutes (**634** `A_buzz` minutes).

## Forecast definition, metric, and decision rule

- **Prediction time:** $T_t + 60\text{ s}$ (end of minute $t$).
- **Outcome (strictly future):** $Y_{t+1} = |\text{wrap}_{[-180,180]}(\text{heading}_B(t+1) - \text{heading}_B(t))| \in [0^\circ, 180^\circ]$, where $\text{wrap}_{[-180,180]}(x) = ((x + 180) \bmod 360) - 180$.
- **Own-behavior baseline $M_0$ (OLS with intercept, fit on training days only):**
  1. `prev_turn_B` $= |\text{wrap}_{[-180,180]}(\text{heading}_B(t) - \text{heading}_B(t-1))|$
  2. `own_buzz_B` $= \mathbb{I}(B \text{ has a BUZZ onset in } [T_t, T_t + 60))$
  3. `own_rc_B` $= \mathbb{I}(B \text{ has an RC interval overlapping } [T_t, T_t + 60))$
  4. `depth_B_t` $= \text{least\_depth\_m}_B(t)$
  5. `d_depth_B_t` $= \text{least\_depth\_m}_B(t) - \text{least\_depth\_m}_B(t-1)$
  6. `abs_pitch_B_t` $= |\text{pitch\_deg}_B(t)|$
- **Caller-cue model $M_1 = M_0 + X^{\text{cue}}_t$:**
  - **Primary Arm (`A_buzz`):** $X^{\text{buzz}}_t = \mathbb{I}(A \text{ has a BUZZ onset in } [T_t, T_t + 60))$.
  - **Secondary Arm (`A_rc_active`):** $X^{\text{rc}}_t = \mathbb{I}(A \text{ has an RC interval overlapping } [T_t, T_t + 60))$.
- **Primary score:** Leave-One-Day-Out (LODO) across the 5 primary deployment days:
  $$\Delta\text{MSE}_d = \text{MSE}_d(M_0) - \text{MSE}_d(M_1), \qquad \overline{\Delta\text{MSE}} = \frac{1}{5}\sum_{d=1}^{5} \Delta\text{MSE}_d$$
  (positive $\overline{\Delta\text{MSE}}$ means caller $A$'s cue improves out-of-day prediction of $B$'s next heading turn). We also report the equal-day mean within-day OLS slope $\hat{\beta}_{\text{cue}}$ (degrees) and its per-day breakdown.
- **Pre-registered pass criteria (all four required for `CANDIDATE_SIGNAL`; otherwise `FAILED` / `NOT_SUPPORTED`):**
  1. Equal-day LODO $\overline{\Delta\text{MSE}} > 0$ AND $\Delta\text{MSE}_d > 0$ on at least **4 of 5** days.
  2. One-sided within-day circular-shift permutation $p < 0.05$ (`500` draws, seed `20261229`, rolling each pair's cue vector by a random integer offset in $[15, N-15]$ minutes).
  3. Strictly beats the **future-cue placebo** ($X^{\text{cue}}_{t+2}$, shifted +2 minutes into the future so $B$ could not have heard it by $T_t+60$): $\overline{\Delta\text{MSE}}_{\text{past}} > \overline{\Delta\text{MSE}}_{\text{future}}$.
  4. Positive $\overline{\Delta\text{MSE}} > 0$ survives **both** the `usable == 'yes'` strict 3-day subset (`2019-08-29`, `2019-09-12`, `2019-09-16`, per `T-3847` requirement) and **dropping the dominant day** (`2005-07-18`, 2,570/5,071 minutes), AND exceeds the Distant Negative Control panel's $\overline{\Delta\text{MSE}}$.

## What could this study detect?

Before scoring any paired-tag heading, we calibrated the realistic minute-scale turn distribution exclusively on the **9,158 eligible minutes of unpaired `usable == 'yes'` Norwegian tags** in `headings.csv.gz` (`|Δheading|` mean `23.93°`, median `13.40°`, SD `29.45°`, lag-1 autocorrelation `0.406`, residual SD `26.91°`). Using the exact real caller `A_buzz` schedules across all 13 primary pairs and synthetic AR(1) recipient turn series (`seed = 20261229`, 200 trials per effect size, full LODO + `>= 4/5` days + circular-shift gate, 0 errors/unsupported draws):

| Planted turn shift on `A_buzz` | Pass rate (all 200 draws) | `mean_dMSE > 0` |
| --- | ---: | ---: |
| `+0.0°` (null) | `8 / 200` (**4.0%**) | `57 / 200` |
| `+3.0°` | `95 / 200` (**47.5%**) | `157 / 200` |
| `+5.0°` | `168 / 200` (**84.0%**) | `194 / 200` |
| `+8.0°` | `197 / 200` (**98.5%**) | `200 / 200` |
| `+12.0°` | `200 / 200` (**100.0%**) | `200 / 200` |

**Pre-scoring decision:** The design is well-calibrated (4.0% false alarms) and has **84% power to detect a uniform `+5.0°` minute-scale turn shift** (~0.19 residual SD) across the 5 primary days, and **98.5% power at `+8.0°`**. A null result therefore rules out a uniform `>= 5°` minute-scale turn response to companion buzzes across these deployments, while leaving smaller (`<= 3°`), sub-minute, signed-bearing, or strictly proximate-only (`sw19_241b → 241a` alone) responses open.

## Planned verification

1. `experiments/norway-buzz-heading-turn/score.py` (Python 3 stdlib + NumPy) verifies both input SHA-256 hashes, runs the full primary, secondary, `usable=='yes'`, drop-dominant-day, proximate-pair (`241b→241a`), future-cue placebo, circular-shift null, and distant negative control analyses, and writes `results.json` and `output.txt`.
2. `experiments/norway-buzz-heading-turn/check.py` (pure Python 3 standard library, zero NumPy, zero shared code) independently parses both `.csv.gz` files, solves the OLS normal equations via Gaussian elimination, recomputes all primary/control counts and LODO MSEs, and verifies numerical agreement within `1e-9`.
