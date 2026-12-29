# Cross-whale inter-coda cadence entrainment in Dominica exchanges (`S19A`)

- **Verdict:** `NOT_SUPPORTED` (shared bout calling rate and symmetric temporal arousal defeat the causal listening claim)
- **Owner:** `@hstlx`
- **Date:** 2026-12-29
- **Frozen plan:** [experiments/s19a-cross-whale-cadence/plan.md](../../experiments/s19a-cross-whale-cadence/plan.md) (committed at `d9620a1c24102be1720c8fd24d7c26a7dabe3e76` before scoring)
- **Code & artifacts:** [README](../../experiments/s19a-cross-whale-cadence/README.md) · [score.py](../../experiments/s19a-cross-whale-cadence/score.py) · [check.py](../../experiments/s19a-cross-whale-cadence/check.py) · [results.json](../../experiments/s19a-cross-whale-cadence/results.json) · [output.txt](../../experiments/s19a-cross-whale-cadence/output.txt) · [recount.txt](../../experiments/s19a-cross-whale-cadence/recount.txt)

## Claim Tested

Within Dominica social coda bouts (`S19A`, one canonical tag per calendar date to eliminate cross-tag duplicates), does caller `A`'s latest **between-coda** interval (`x_other = ln(TsTo(A_curr) - TsTo(A_prev))`, completed or initiated strictly between `B_curr` and `B_next`) causally predict listener `B`'s next between-coda interval (`y = ln(TsTo(B_next) - TsTo(B_curr))`) beyond `B`'s own prior interval (`x_own = ln(TsTo(B_curr) - TsTo(B_prev))`) and shared bout-level calling rate?

## Headline Result & Why It Failed

A naive out-of-sample test looks strongly positive, **but both pre-registered causal falsification controls (`C1` and `C2`) defeat the listening explanation**:

| Metric / Control | Dates | Transitions | MSE0 -> MSE1 | Delta MSE (% gain) | Result |
| --- | ---: | ---: | --- | --- | --- |
| **Primary LODO (`M0` -> `M1`)** | 14 | 1,355 | `0.128910` -> `0.121876` | `+0.007034` (`+5.456%`) | Pass Gate 1 (`13/14` pos, `r_partial = +0.2093`, sign-flip `p = 0.000488`) |
| **`C1` Within-bout perm (`N=2000`)** | 14 | 1,355 | null mean `+0.003198`, p95 `+0.005794` | `p_delta = 0.012994` (`p_r = 0.019490`) | **FAIL Gate 2 (`p < 0.01`)** — 45.5% of gain survives bout-only shuffling |
| **`C2` Anti-causal future placebo** | 14 | 1,214 | `0.108781` -> `0.105047` (causal) vs `0.101134` (future) | causal `+0.003733` (`+3.432%`) vs **future `+0.007647` (`+7.030%`)** | **FAIL Gate 3 (`causal > future`)** — future cue predicts 2.05× better |
| **`G1` Focal listener (`Focal_B=1, A=0`)** | 13 | 517 | `0.100548` -> `0.095856` | `+0.004692` (`+4.666%`, `11/13` pos) | Pass Gate 4a |
| **`G2` Non-overlapping (`End_A < t_B`)** | 13 | 774 | `0.155966` -> `0.150755` | `+0.005211` (`+3.341%`, `11/13` pos) | Pass Gate 4b |
| **`G3` Drop largest-n (`2015-03-02`)** | 13 | 705 | — | `+0.007716` (`+6.324%`, `12/13` pos) | Pass Gate 5a |
| **`G3` Drop largest-gain (`2014-04-16`)** | 13 | 1,331 | — | `+0.006123` | Pass Gate 5b |

**Mechanism of the false lead:**
1. **Shared bout calling rate (`C1`):** Shuffling `x_other` strictly *within* each `(Tag, Bout)` destroys turn-by-turn causal coupling while preserving each bout's mean tempo, yet still reproduces `+0.003198` of the `+0.007034` LODO MSE reduction (`45.5%`), leaving `p_perm = 0.012994` above the pre-registered `0.01` threshold.
2. **Symmetric temporal arousal / window overlap (`C2`):** On the `1,214` matched transitions across all `14` dates where caller `A` emits a subsequent coda `A_future` after `t(B_next)`, `A`'s **future** inter-coda interval (`+0.007647`, `+7.030%`, `r_partial = +0.1700`) outperforms `A`'s preceding **causal** interval (`+0.003733`, `+3.432%`, `r_partial = +0.1266`) by more than a factor of two. Because `gA_future = t(A_next) - t(A_curr)` temporally brackets `t(B_next)` and overlaps the same few seconds of shared group arousal as `gB_next = t(B_next) - t(B_curr)`, a symmetric common-tempo process explains the cross-whale cadence correlation without causal listening.
3. **Counterexample date:** `2014-04-29` (`sw119a`, `n = 12`) moved in the opposite direction (`Delta_MSE = -0.004803`, `r_partial = -0.1962`).

## Per-Date Primary LODO Breakdown (Canonical 1-Tag-Per-Date Selection)

| Date | Tag | n | MSE0 | MSE1 | Delta MSE | Partial r |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `2014-04-16` | `sw106b` | 24 | 0.137197 | 0.118847 | `+0.018349` | `+0.2783` |
| `2014-04-24` | `sw114b` | 21 | 0.056116 | 0.051824 | `+0.004292` | `+0.1018` |
| `2014-04-29` | `sw119a` | 12 | 0.072795 | 0.077598 | `-0.004803` | `-0.1962` |
| `2015-03-02` | `sw061b` | 650 | 0.211558 | 0.205705 | `+0.005854` | `+0.1670` |
| `2015-03-19` | `sw078a` | 83 | 0.179467 | 0.165193 | `+0.014274` | `+0.2877` |
| `2015-03-26` | `sw085a` | 208 | 0.160344 | 0.152644 | `+0.007699` | `+0.2248` |
| `2015-03-31` | `sw090a` | 115 | 0.219111 | 0.212113 | `+0.006998` | `+0.1487` |
| `2015-04-01` | `sw091a` | 54 | 0.082914 | 0.078971 | `+0.003943` | `+0.2015` |
| `2015-04-07` | `sw097a` | 16 | 0.047113 | 0.037336 | `+0.009777` | `+0.5467` |
| `2015-04-10` | `sw100b` | 91 | 0.126013 | 0.122482 | `+0.003532` | `+0.1440` |
| `2016-04-12` | `sw103a` | 35 | 0.224169 | 0.210590 | `+0.013579` | `+0.2418` |
| `2016-04-24` | `sw115b` | 16 | 0.158692 | 0.147669 | `+0.011023` | `+0.3067` |
| `2016-05-12` | `sw133a` | 12 | 0.043038 | 0.040974 | `+0.002064` | `+0.3250` |
| `2016-05-13` | `sw134a` | 18 | 0.086210 | 0.084319 | `+0.001890` | `+0.1517` |

## What Could This Study Detect?

In the pre-registered planted-signal calibration (`200` replicates per `beta`, injecting `beta * (x_other_perm - mean_bout(x_other))` into within-bout permuted null data), the LODO + sign-flip criterion (`rel_MSE >= 1.0%` and `p_sign < 0.05`) triggered in `94.5%` (`189/200`) at `beta = 0.05`, `95.5%` (`191/200`) at `beta = 0.10`, and `100.0%` (`200/200`) for `beta >= 0.15`. Note that because bout-level calling-rate covariance already produces `+0.003198` mean null `Delta_MSE`, the un-demeaned LODO + sign-flip threshold has a high baseline trigger rate; the decisive specificity comes from `C1` (within-bout permutation) and `C2` (anti-causal future-cue placebo), both of which failed.

## Independent Verification

`experiments/s19a-cross-whale-cadence/check.py` (standalone Python stdlib-only, run under `python3 -I`) independently re-parsed `S19A` and `DominicaCodas.csv`, verified both SHA-256 digests, solved OLS via 3×3 Gaussian elimination instead of `score.py`'s closed-form normal equations, and reproduced primary, `C2`, `G1`, and `G2` metrics to `< 1e-9` (`CHECK PASS (0 mismatches)`).

## Limitations & Next Decisive Test

- **Reused encounters & single-tag attribution:** All 14 dates reuse `S19A` Dominica deployments (`2014–2016`); non-focal caller IDs (`Whale >= 2`) can pool multiple nearby whales (`sw061b` resets per bout), and single-tag detections do not verify that listener `B` heard `A` or measure surface-depth annotation gaps (`< 1 m`).
- **Next decisive test:** Test **within-bout cadence-change asymmetry** (`Delta_cadence_A = ln(gA_curr / gA_prev)` predicting `ln(gB_next / gB_prev)` after controlling for symmetric local drift or using controlled acoustic playback perturbations of inter-coda spacing) on **independent synchronized dual-tag or localized-array encounters** outside Dominica 2014–2016.

## Ready-to-Append Ledger Rows (Not Directly Edited to Keep Diff <= 1 MB)

- **`LOG.md`:**
  `- 2026-12-29 · @hstlx · [s19a-cross-whale-cadence](theories/failed/s19a-cross-whale-cadence.md) · NOT_SUPPORTED: Cross-whale inter-coda cadence LODO gain (+5.456% across 14 Dominica dates, 1,355 transitions) fails within-bout permutation (p=0.01299, 45.5% of gain in null) and anti-causal future-cue placebo (future +7.030% vs causal +3.432%).`
- **`DISCOVERY_REVIEWS.md`:**
  `- 2026-12-29 · @hstlx · s19a-cross-whale-cadence: NOT_SUPPORTED (C1 p=0.01299; C2 future +7.030% > causal +3.432%). No discovery changed.`
- **`SOURCES.md` (`S19A` & `S01` use log):**
  `- [s19a-cross-whale-cadence](theories/failed/s19a-cross-whale-cadence.md) (@hstlx, 2026-12-29): Reused S19A (17b37605..., excluding sw133b and sw106a > 30,625 s; one canonical tag per date) and S01 DominicaCodas.csv (53dd44fb..., Date lookup only). No raw rows redistributed.`
- **`experiments/README.md`:**
  `- [Cross-whale inter-coda cadence entrainment (S19A)](s19a-cross-whale-cadence/README.md) · @hstlx · [Plan](s19a-cross-whale-cadence/plan.md) · [Score](s19a-cross-whale-cadence/output.txt) · [Recount](s19a-cross-whale-cadence/recount.txt). Run \`python3 -I experiments/s19a-cross-whale-cadence/score.py --data-dir "$DATA_DIR"\` and \`python3 -I experiments/s19a-cross-whale-cadence/check.py --data-dir "$DATA_DIR"\`; expect \`VERDICT: NOT_SUPPORTED\` and \`CHECK PASS (0 mismatches)\`.`
