# Norway companion buzz/click heading-turn test (`T-3847` follow-up)

- **Frozen plan:** [plan.md](plan.md) (commit `c654b114c5e87e61a04cf92f72f713bce5273cb7`, committed before inspecting paired-tag headings)
- **Main script:** [score.py](score.py) (Python 3 stdlib + NumPy)
- **Independent verifier:** [check.py](check.py) (pure Python 3 stdlib, zero NumPy, zero shared code)
- **Outputs:** [results.json](results.json) · [output.txt](output.txt) · [recount.txt](recount.txt)

## Inputs (offline, already in repository)

Both files are derived from [S2648R](../../SOURCES.md#s2648r-norwegian-sound-intervals) (Burslem, Miller & Isojunno, OSF `g698z`, CC BY 4.0) and verified by SHA-256 at runtime:

- `experiments/tagged-course/norway/headings.csv.gz` (`40861bc52ad8806c68e23821bbb3bee837b227b464123b85f6d0d28b3433759b`, [T-3847](../../theories/current/norway-heading.md))
- `experiments/dc-blackfish-audit/extract/s2648r_audit_rc_buzz.csv.gz` (`68d88fb970c1ad06bb1cf91c164db3cca8798b9c39ae91916c93977f2cc6a52d`, [double-clicks-as-blackfish](../../discoveries/double-clicks-as-blackfish.md))

## Exact replay commands

Run from the repository root (offline, `< 15 s`, zero downloads):

```sh
python3 -I experiments/norway-buzz-heading-turn/score.py
python3 -I experiments/norway-buzz-heading-turn/check.py
```

## Expected output

- **Primary panel:** `5,071` pair-minutes across `5` deployment days (`13` directed pairs; `1,050` `A_buzz`, `3,064` `A_rc_active`).
- **Distant negative control (23–59 km):** `2,117` pair-minutes across `3` groups (`8` directed pairs; `634` `A_buzz`, `1,396` `A_rc_active`).
- **Own-buzz positive control (sanity check):** LODO `mean_dMSE = +18.0154` (`4/5` days positive), mean within-day slope `+14.34 deg`.
- **Primary arm (`A_buzz`):** `VERDICT: FAILED_OR_NULL` — LODO `mean_dMSE = -0.2942` (`1/5` days positive), mean within-day slope `+0.627 deg`, circular-shift `p = 0.4092`, future-cue placebo `-0.3622` (`+0.628 deg`), `usable == 'yes'` 3-day subset `-0.4577` (`1/3`), proximate `sw19_241b -> sw19_241a` `+1.206 +/- 2.211 deg` (`p = 0.2794`).
- **Secondary arm (`A_rc_active`):** `VERDICT: FAILED_OR_NULL` — LODO `mean_dMSE = -0.4748` (`2/5` days positive), mean within-day slope `-4.101 deg`, circular-shift `p = 0.8024`, future-cue placebo `-0.2773`.
- **Independent verifier:** `INDEPENDENT CHECK PASS: 50 scalar comparisons verified, max_abs_diff = 1.205e-11`.
