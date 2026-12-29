# Cross-Whale Inter-Coda Cadence Entrainment (`S19A`)

- **Report:** [theories/failed/s19a-cross-whale-cadence.md](../../theories/failed/s19a-cross-whale-cadence.md)
- **Frozen plan:** [plan.md](plan.md) (pushed in Commit 1 at `d9620a1c24102be1720c8fd24d7c26a7dabe3e76` before scoring)
- **Verdict:** `NOT_SUPPORTED` (naive LODO gain `+5.456%` on `13/14` dates is defeated by both within-bout permutation `p = 0.01299` and the anti-causal future-cue placebo `+7.030%` vs. causal `+3.432%`)
- **Independent verification:** `CHECK PASS (0 mismatches)` via standalone stdlib-only `check.py`

## Inputs

Download the two pinned public CSVs into a local directory outside the repository (e.g. `DATA_DIR=./data`):

1. `S19A` (`dswp-2014-2016-retagged-maor-2025.csv`, SHA-256 `17b37605e56a21fb96bff301a2d43c4139693f7def23d4e3801d046026069856`):
   `https://raw.githubusercontent.com/MaorAssayag/coda-sequences-relations-and-prediction/aab40e2bac7bf2dae2c3b9b2b752ba262b66fc93/dataset/dswp-2014-2016-retagged-maor-2025.csv`
2. `S01` (`DominicaCodas.csv`, SHA-256 `53dd44fbfb0040da93656aa44883954f3abe18dd6539e90c625af86a96db6b45`, used for calendar date lookup only):
   `https://raw.githubusercontent.com/Project-CETI/sw-combinatoriality/7228c8eed2cc27ddd23b74c51aeccec9d762389e/data/DominicaCodas.csv`

## Reproduce (Python 3 standard library only)

```sh
python3 -I experiments/s19a-cross-whale-cadence/score.py --data-dir "$DATA_DIR"
python3 -I experiments/s19a-cross-whale-cadence/check.py --data-dir "$DATA_DIR"
```

## Expected Output

- `score.py` writes `results.json` and `output.txt`:
  - `VERDICT: NOT_SUPPORTED`
  - `Qualifying dates: 14 | Total transitions: 1355`
  - `Equal-date LODO MSE0: 0.128910 -> MSE1: 0.121876` (`Delta_MSE: +0.007034`, `+5.456%`, `13/14` dates positive, `G4 sign-flip p: 0.000488`)
  - `C1 within-bout perm (N=2000): p_delta=0.012994` (`null_mean=+0.003198`, `null_p95=+0.005794`) — fails Gate 2 (`p < 0.01`)
  - `C2 future placebo (dates=14, n=1214): causal_delta=+0.003733 (+3.432%) vs future_delta=+0.007647 (+7.030%)` — fails Gate 3 (`causal > future`)
- `check.py` independently re-parses both CSVs, solves OLS via 3×3 Gaussian elimination, verifies SHA-256 hashes, writes `recount.txt`, and prints `CHECK PASS (0 mismatches)`.
