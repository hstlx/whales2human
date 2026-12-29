# Another whale's foraging buzz or click train off Norway does not predict a recipient whale's next-minute heading turn

Branch: `research/norway-buzz-heading-turn` · Frozen plan commit (before scoring): `c654b114c5e87e61a04cf92f72f713bce5273cb7` ([Plan](../../experiments/norway-buzz-heading-turn/plan.md)) · [Experiment README](../../experiments/norway-buzz-heading-turn/README.md) · [Replay script](../../experiments/norway-buzz-heading-turn/score.py) · [Independent check](../../experiments/norway-buzz-heading-turn/check.py)

**Plain-language summary:** Off northern Norway, tagged male sperm whales often forage in the same area and produce two main hunting sounds: steady **regular clicks** (used to scan for prey) and rapid **foraging buzzes** (produced right before a whale lunges at prey). When a whale itself buzzes, its own compass heading turns sharply in the next minute (`+14.34°` on average, improving out-of-sample prediction by `+18.02 deg²` on 4 of 5 days). By contrast, when *another* tagged whale buzzes (`A_buzz`) or clicks regularly (`A_rc_active`), adding that partner's sound **worsens** out-of-sample predictions of the recipient whale's next-minute turn (`-0.294 deg²` for buzzes, `1/5` days improved, circular-shift one-sided `p = 0.409`; `-0.475 deg²` for regular clicks, `2/5` days improved, `p = 0.802`). Both pre-registered arms failed their decision gates and are recorded as **failed / null**.

## What we tested and why

Earlier work in this repository ([T-3847](../current/norway-heading.md)) extracted minute-by-minute compass headings for simultaneously tagged sperm whales off Norway (`S2648R`), and [T-4258](turn-to-hunter.md) tested whether neighbours turn toward a fast-moving hunter. Here we asked a direct acoustic-to-movement question on the same Norwegian archive: **does another tagged whale's foraging buzz (primary arm) or active regular-click train (secondary arm) predict a larger compass heading turn `|Δheading|` in a recipient whale during the next minute, beyond what the recipient's own recent behaviour already predicts?**

The baseline model already knows the recipient whale's own previous turn, its own buzz and regular-click activity, its depth, its depth change, and its body pitch (`|pitch|`). We froze the entire plan, panel definitions, controls, and four pass/fail gates in commit `c654b114c5e87e61a04cf92f72f713bce5273cb7` **before** touching paired headings.

## What this study could detect (blinded power check)

Before unblinding the paired data, we calibrated a realistic turn simulator on `9,158` minutes from *unpaired* usable Norwegian tags (`|Δheading|` mean `23.93°`, median `13.40°`, SD `29.45°`, lag-1 autocorrelation `0.406`, residual SD `26.91°`) and ran `200` simulated studies (`seed = 20261229`):

| True added turn from partner's buzz | Simulated studies passing gate (`p < 0.05` & gain > 0) | Simulated studies with `mean_dMSE > 0` |
| --- | ---: | ---: |
| `+0.0°` (null) | `4.0%` (`8/200`) | `28.5%` (`57/200`) |
| `+3.0°` | `47.5%` (`95/200`) | `78.5%` (`157/200`) |
| `+5.0°` | `84.0%` (`168/200`) | `97.0%` (`194/200`) |
| `+8.0°` | `98.5%` (`197/200`) | `100.0%` (`200/200`) |
| `+12.0°` | `100.0%` (`200/200`) | `100.0%` (`200/200`) |

In short, this dataset had strong power (`84%` at `+5°`, `98.5%` at `+8°`) to detect a moderate minute-scale turn response, while effects smaller than `~3°` remain underpowered.

## Empirical results

The primary panel contains **`5,071` pair-minutes** across **`5` days / `13` directed pairs** (`1,050` minutes with partner buzz `A_buzz`, `3,064` minutes with partner regular clicks `A_rc_active`). The distant control panel (`23–59 km` apart per [T-401](norway-pair-separation.md)) contains **`2,117` pair-minutes** across **`3` groups / `8` directed pairs** (`634` `A_buzz`, `1,396` `A_rc_active`).

| Arm / Control | LODO `mean_dMSE` (`deg²`) | Positive days | Mean within-day slope (`deg`) | Circular-shift 1-sided `p` | Verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| **Own-buzz positive control** (recipient's own buzz) | `+18.0154` | `4/5` | `+14.34` | — | Strong positive sanity check |
| **Primary arm: Partner buzz (`A_buzz`)** | **`-0.2942`** | `1/5` | `+0.627` | `0.4092` (null mean `-0.4820`, `p95 = +0.7158`) | **FAILED_OR_NULL** (`G1=F, G2=F, G3=T, G4=F`) |
| **Secondary arm: Partner regular clicks (`A_rc_active`)** | **`-0.4748`** | `2/5` | `-4.101` | `0.8024` (null mean `+0.0095`, `p95 = +1.3825`) | **FAILED_OR_NULL** (`G1=F, G2=F, G3=F, G4=F`) |
| Future-cue placebo (`+2 min`, `A_buzz`) | `-0.3622` | `0/5` | `+0.628` | — | Null |
| Future-cue placebo (`+2 min`, `A_rc_active`) | `-0.2773` | `1/5` | `-1.928` | — | Null |
| `usable == 'yes'` 3-day subset (`A_buzz`) | `-0.4577` | `1/3` | — | — | Null |
| `usable == 'yes'` 3-day subset (`A_rc_active`) | `-0.2942` | `2/3` | — | — | Null |
| Drop dominant `2005-07-18` (`A_buzz`) | `+0.9574` | `4/4` | — | — | Driven by `< 1 SE` slopes on 2017/2019 |
| Drop dominant `2005-07-18` (`A_rc_active`) | `-2.1132` | `1/4` | — | — | Null |
| Distant control (`23–59 km`, `A_buzz`) | `-2.6582` | `1/3` | `-1.880` | — | Null |
| Distant control (`23–59 km`, `A_rc_active`) | `-0.0592` | `2/3` | `-0.087` | — | Null |
| Proximate `sw19_241b -> sw19_241a` (`A_buzz`, `n=739`, `cue=204`) | — | — | `+1.206 ± 2.211` | `0.2794` | Null |
| Proximate `sw19_241b -> sw19_241a` (`A_rc_active`, `n=739`) | — | — | `+0.288 ± 2.160` | `0.4291` | Null |

### Day-by-day breakdown (`A_buzz`, primary arm)

| Day | Pair-minutes (`n`) | `A_buzz` minutes | Baseline `MSE0` (`deg²`) | Model `MSE1` (`deg²`) | `dMSE` (`MSE0 - MSE1`) | Within-day slope (`deg`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `2005-07-18` | `2,570` | `462` | `479.114` | `480.073` | `-0.9595` | `-0.013 ± 1.106` |
| `2017-07-01` | `1,068` | `107` | `536.525` | `536.574` | `-0.0493` | `+1.994 ± 2.317` |
| `2019-08-29` | `739` | `204` | `662.768` | `662.884` | `-0.1165` | `+1.206 ± 2.211` |
| `2019-09-12` | `442` | `158` | `809.208` | `809.202` | `+0.0058` | `-1.867 ± 2.921` |
| `2019-09-16` | `252` | `119` | `1126.288` | `1126.640` | `-0.3516` | `+1.816 ± 5.107` |

## Independent verification & offline replay

Both scripts run completely offline from verified CC BY 4.0 repository files (`experiments/tagged-course/norway/headings.csv.gz`, SHA-256 `40861bc52ad8806c68e23821bbb3bee837b227b464123b85f6d0d28b3433759b`, and `experiments/dc-blackfish-audit/extract/s2648r_audit_rc_buzz.csv.gz`, SHA-256 `68d88fb970c1ad06bb1cf91c164db3cca8798b9c39ae91916c93977f2cc6a52d`; derived from `S2648R`, Alec Burslem, Patrick Miller & Saana Isojunno, OSF `https://doi.org/10.17605/osf.io/g698z`, crediting the Andenes 2005 and 3S teams) in `< 15 s`:

```bash
python3 experiments/norway-buzz-heading-turn/score.py
python3 experiments/norway-buzz-heading-turn/check.py
```

`check.py` uses pure Python 3 stdlib (zero NumPy, zero shared code with `score.py`) and passed all `50` scalar checks with `max_abs_diff = 1.205e-11`.

## Strongest limitations and what to preserve

1. **Sparse verified proximity:** Only `5` paired days (`13` directed pairs) are available in `S2648R`, and per [T-401](norway-pair-separation.md) only a single pair (`sw19_241a/b`, `n = 739` minutes) has positive field/track evidence of sustained proximity (`< 2 km`). Even in that proximate pair, the within-day buzz slope is small and indistinguishable from noise (`+1.206 ± 2.211°`, shift `p = 0.2794`).
2. **Minute-scale averaging:** `1 min` bins capture sustained course changes (and clearly detect a whale's own buzz-linked turn at `+14.34°`), but they average over fast `1–15 s` head turns or brief acoustic inspections.
3. **Next decisive test:** High-rate (`<= 5 s`) heading-turn tracking on newly tagged foraging pairs with continuous acoustic localization (`< 500 m` inter-whale range) and verified prey-capture buzzes.

## Ready-to-append ledger rows (for maintainer merge)

*(Omitted from direct commit because `LOG.md`, `DISCOVERY_REVIEWS.md`, and `SOURCES.md` each exceed the 1.5 MB proxy commit payload limit.)*

- **`LOG.md` row:**
  `| Norway buzz/RC -> next-minute heading turn | Failed/null | S2648R 5 days / 13 directed pairs (5,071 min): own-buzz sanity +18.02 deg^2 (+14.34 deg, 4/5 d), but partner A_buzz LODO dMSE = -0.2942 deg^2 (1/5 d, shift p = 0.4092, +0.627 deg) and A_rc_active dMSE = -0.4748 deg^2 (2/5 d, shift p = 0.8024, -4.101 deg); proximate 241b->241a null (+1.206 +/- 2.211 deg, p = 0.2794). | experiments/norway-buzz-heading-turn/ |`
- **`theories/failed/README.md` row:**
  `| [Norway buzz/RC -> next-minute heading turn](norway-buzz-heading-turn.md) | Own-buzz positive control +18.02 deg^2 (+14.34 deg, 4/5 d), but partner A_buzz LODO dMSE = -0.2942 deg^2 (1/5 d, shift p = 0.4092) and A_rc_active = -0.4748 deg^2 (2/5 d, p = 0.8024); proximate 241b->241a null (+1.206 +/- 2.211 deg, p = 0.2794). | Only 5 paired days (1 verified proximate pair) at 1-min bins; next test needs <=5 s heading turns with continuous <500 m localization. |`
