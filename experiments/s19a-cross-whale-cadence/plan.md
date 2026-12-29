# Pre-registered Plan: Cross-Whale Inter-Coda Cadence Entrainment in Dominica Exchanges (`S19A`)

- **Slug:** `s19a-cross-whale-cadence`
- **Owner:** `@hstlx`
- **Status:** Frozen before scoring (Commit 1)

## 1. Question & Hypothesis

**Acoustic distinction:** Caller `A`'s latest between-coda interval (`gA_curr = TsTo(A_curr) - TsTo(A_prev)`, in seconds, log-transformed as `x_other = ln(gA_curr)`), measuring how rapidly or slowly caller `A` is currently pacing its successive codas within a bout.

**Prediction time:** `TsTo(A_curr)`, strictly before listener `B` initiates its next coda `B_next` at `TsTo(B_next)` (and in Guard `G2`, strictly after `A_curr` completes: `End(A_curr) < TsTo(B_next)`).

**Caller, recipient, behavior, horizon:**
- **Caller (`A`):** A distinct local role (`Whale_A != Whale_B`) within the same `(Tag, Bout)` that emits at least two codas prior to `B_next`, with `A_curr` starting strictly between `TsTo(B_curr)` and `TsTo(B_next)`.
- **Recipient / listener (`B`):** Another local role in the same `(Tag, Bout)` with at least two prior codas (`B_prev`, `B_curr`) and a subsequent coda `B_next`.
- **Behavior & horizon:** Listener `B`'s next inter-coda interval `gB_next = TsTo(B_next) - TsTo(B_curr)` (`y = ln(gB_next)`), constrained to conversational cadence windows `[0.5 s, 30.0 s]`.

**Expected direction:** Positive entrainment — when caller `A` is calling at a faster (shorter) or slower (longer) inter-coda cadence, listener `B`'s next inter-coda interval shifts in the same direction, improving Leave-One-Date-Out (LODO) MSE over an own-history AR(1) baseline (`M0: y ~ 1 + ln(gB_prev)`).

## 2. Strongest Competing Explanation

**Shared bout-level calling rate and slow temporal arousal drift:** Both whales in an active bout may call faster during high-arousal minutes and slower during winding-down minutes without listener `B` causally responding to caller `A`'s turn-specific cadence. We attack this rival with two dedicated controls:
1. **Within-bout permutation null (`C1`):** Shuffles `x_other` strictly within each `(Tag, Bout)`, preserving bout-level mean calling rate and `B`'s entire sequence.
2. **Anti-causal future-cue placebo (`C2`):** Replaces `A`'s preceding cadence `ln(gA_curr)` with `A`'s *future* cadence `ln(gA_future)` (measured *after* `B_next` begins). Symmetric shared arousal predicts `future >= causal`; causal listening requires `causal > future`.

## 3. Closest Prior Studies & Shared Encounters

This test reuses Dominica 2014–2016 DTAG deployments (`S19A`, Assayag et al. 2026, *Bioacoustics*) dated via `S01` (`DominicaCodas.csv`, Sharma et al. 2024, *Nat. Commun.*). It shares recordings with earlier Dominica coda studies (`T-177` within-coda duration rubato, `T-1402` 2 s pause, `T-1408` 1 s joining, `T-3783` opening shapes vs. next marked start, and prior cross-whale PRs `#950`, `#4949`, `#4979`, `#4982`), so any positive result on these reused dates would remain exploratory until replicated on independent synchronized deployments. Unlike those studies, which tested within-coda tempo/rubato, closing deceleration, dispersion, or fixed 1–2 s pause/join thresholds, this study specifically tests **cross-whale between-coda cadence entrainment** (`ln(gA_curr) -> ln(gB_next)`) controlling for `B`'s own prior cadence `ln(gB_prev)`.

## 4. Pinned Inputs & Data Hygiene

| Source | File | Pinned URL | SHA-256 |
| --- | --- | --- | --- |
| `S19A` | `dswp-2014-2016-retagged-maor-2025.csv` | `https://raw.githubusercontent.com/MaorAssayag/coda-sequences-relations-and-prediction/aab40e2bac7bf2dae2c3b9b2b752ba262b66fc93/dataset/dswp-2014-2016-retagged-maor-2025.csv` | `17b37605e56a21fb96bff301a2d43c4139693f7def23d4e3801d046026069856` |
| `S01` | `DominicaCodas.csv` (date lookup only) | `https://raw.githubusercontent.com/Project-CETI/sw-combinatoriality/7228c8eed2cc27ddd23b74c51aeccec9d762389e/data/DominicaCodas.csv` | `53dd44fbfb0040da93656aa44883954f3abe18dd6539e90c625af86a96db6b45` |

**Cleaning & eligibility rules (frozen):**
1. Exclude `Tag` ending in `133b` (`Focal` empty on all rows).
2. Exclude rows on `Tag` ending in `106a` with `TsTo > 30625.0` (post-tag-off).
3. Require finite `TsTo >= 0`, non-empty `Tag`, `Bout`, `Whale`, `nClicks >= 2`, and finite positive `ICI1..ICI_{nClicks-1}`. Compute `Duration = sum(ICI_1..ICI_{nClicks-1})` and `End = TsTo + Duration`.
4. Normalize `DominicaCodas.csv` `Date` by replacing `/` with `-` (`DD-MM-YYYY` -> `YYYY-MM-DD`), join on `codaNUM2018`, and assign each `Tag` its modal calendar `Date`. Drop tags with no date match.
5. **One canonical tag per date:** To eliminate cross-tag duplicate codas (documented in `tools/coda-pairs.csv`) and guarantee independent date clusters, retain per calendar `Date` the single tag with the most valid `Focal == 1` rows (tie-break: most valid rows, then lexicographically smallest `Tag`).
6. Follow `Whale` strictly within `(Tag, Bout)` (respecting `sw061b` per-bout non-focal resets).
7. For each coda `B_next` of `Whale_B`, require two prior codas `B_prev`, `B_curr` of `Whale_B` in the same `(Tag, Bout)`, at least one intervening coda of a different caller `Whale_A != Whale_B` with `TsTo(B_curr) < TsTo(A_curr) < TsTo(B_next)` (taking the latest such `A_curr`), and an earlier coda `A_prev` of `Whale_A` in the same `(Tag, Bout)`.
8. Require `gB_prev`, `gB_next`, and `gA_curr` all in `[0.5 s, 30.0 s]`.
9. Require `>= 8` qualifying dates with `>= 5` scored transitions per date, and `>= 100` total scored transitions; otherwise abstain as `INCONCLUSIVE`.

## 5. Models, Metrics, Controls & Decision Gates

- **Unit of comparison:** Calendar `Date` (equal weight per qualifying date).
- **Split:** Leave-One-Date-Out (LODO) OLS across qualifying dates.
  - `M0` (own-history baseline): `y ~ 1 + x_own`
  - `M1` (cross-whale cadence): `y ~ 1 + x_own + x_other`
- **Primary score:** Equal-date mean MSE reduction `Delta_MSE = mean_d(MSE0(d) - MSE1(d))`, relative MSE reduction `rel_MSE = Delta_MSE / mean_d(MSE0(d))`, and equal-date mean partial Pearson correlation `r_partial(x_other, y | x_own)`.
- **Controls & Guards:**
  - `C1`: Within-bout permutation of `x_other` (`N_PERM = 2000`, seed `20261229`); one-sided `p_perm = (1 + count(null_Delta_MSE >= obs_Delta_MSE)) / (N_PERM + 1)`.
  - `C2`: Anti-causal future-cue placebo (`gA_future = TsTo(A_next) - TsTo(A_curr)` in `[0.5, 30.0] s`, with `TsTo(A_next) > TsTo(B_next)`) evaluated in the same LODO OLS on the matched subset.
  - `G1`: Focal-listener-only (`Focal_B == 1` and `Focal_A == 0`).
  - `G2`: Strictly non-overlapping completed cue (`End(A_curr) < TsTo(B_next)`).
  - `G3`: Leave-largest-date-out (by transition count, and separately by largest positive `Delta_MSE(d)`).
  - `G4`: Exact `2^D` (or 10,000-draw if `D > 16`) two-sided/one-sided sign-flip test on `Delta_MSE(d)`.

**Pre-registered verdict criteria:**
- `INCONCLUSIVE` if `< 8` qualifying dates or `< 100` scored transitions.
- `SUPPORTED` only if ALL five hold:
  1. `Delta_MSE > 0`, `rel_MSE >= 0.01` (`>= 1.0%`), and `Delta_MSE(d) > 0` on `>= 70%` of qualifying dates.
  2. Within-bout permutation `p_perm < 0.01`.
  3. On the `C2` matched subset, causal `Delta_MSE > future Delta_MSE`.
  4. Both `G1` (focal listener) and `G2` (non-overlapping cue) retain `Delta_MSE > 0`.
  5. `G3` (both leave-one-date-out removals) retains `Delta_MSE > 0` and sign-flip `p_sign < 0.05`.
- Otherwise `NOT_SUPPORTED`.

## 6. What Could This Study Detect?

Before inspecting outcomes, we calibrate sensitivity by planting synthetic causal entrainment into the within-bout permuted null dataset (`200` Monte Carlo replicates, seed `20261230`):
`y_sim = y + beta * (x_other_perm - mean_bout(x_other))` for `beta in {0.05, 0.10, 0.15, 0.20, 0.30}` (where `beta = 0.20` means a 20% fractional shift in caller `A`'s inter-coda interval induces a 4% fractional shift in `B`'s next interval, or ~0.20 log-log elasticity). For each `beta`, `score.py` reports the empirical fraction of replicates passing the primary LODO + sign-flip detection threshold (`rel_MSE >= 1.0%` and `p_sign < 0.05`). A `NOT_SUPPORTED` result therefore only rules out effects at or above the `beta` level achieving `>= 80%` empirical power, leaving weaker, rarer, or context-specific cadence coupling open.
