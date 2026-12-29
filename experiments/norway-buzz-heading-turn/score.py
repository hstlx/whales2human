#!/usr/bin/env python3
"""Score companion foraging buzzes and regular clicks against minute-scale heading turns off Norway.

Implements the frozen pre-scoring plan in experiments/norway-buzz-heading-turn/plan.md
(commit c654b114c5e87e61a04cf92f72f713bce5273cb7).
"""
import csv
import gzip
import hashlib
import json
import math
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone

import numpy as np

H_PATH = "experiments/tagged-course/norway/headings.csv.gz"
B_PATH = "experiments/dc-blackfish-audit/extract/s2648r_audit_rc_buzz.csv.gz"
H_SHA256 = "40861bc52ad8806c68e23821bbb3bee837b227b464123b85f6d0d28b3433759b"
B_SHA256 = "68d88fb970c1ad06bb1cf91c164db3cca8798b9c39ae91916c93977f2cc6a52d"

PRIMARY_PAIRS = [
    ("2019-08-29", "sw19_241b", "sw19_241a"),
    ("2019-09-16", "sw19_259a", "sw19_259b"),
    ("2019-09-16", "sw19_259b", "sw19_259a"),
    ("2019-09-12", "sw19_255b", "sw19_255c"),
    ("2019-09-12", "sw19_255c", "sw19_255b"),
    ("2017-07-01", "sw17_182a", "sw17_182b"),
    ("2017-07-01", "sw17_182b", "sw17_182a"),
    ("2005-07-18", "sw05_199a", "sw05_199b"),
    ("2005-07-18", "sw05_199b", "sw05_199a"),
    ("2005-07-18", "sw05_199a", "sw05_199c"),
    ("2005-07-18", "sw05_199c", "sw05_199a"),
    ("2005-07-18", "sw05_199b", "sw05_199c"),
    ("2005-07-18", "sw05_199c", "sw05_199b"),
]

CONTROL_PAIRS = [
    ("2017-07-05", "sw17_186a", "sw17_186b"),
    ("2017-07-05", "sw17_186b", "sw17_186a"),
    ("2019-09-02", "sw19_244a", "sw19_245a"),
    ("2019-09-02", "sw19_245a", "sw19_244a"),
    ("2019-09-12-X", "sw19_254a", "sw19_255b"),
    ("2019-09-12-X", "sw19_255b", "sw19_254a"),
    ("2019-09-12-X", "sw19_254a", "sw19_255c"),
    ("2019-09-12-X", "sw19_255c", "sw19_254a"),
]

USABLE_YES_DAYS = {"2019-08-29", "2019-09-12", "2019-09-16"}
DOMINANT_DAY = "2005-07-18"
N_SHIFTS = 500
SEED = 20261229


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def wrap_deg(diff):
    return ((diff + 180.0) % 360.0) - 180.0


def load_data():
    h_sha = sha256_file(H_PATH)
    b_sha = sha256_file(B_PATH)
    if h_sha != H_SHA256:
        raise RuntimeError(f"headings.csv.gz SHA-256 mismatch: {h_sha}")
    if b_sha != B_SHA256:
        raise RuntimeError(f"s2648r_audit_rc_buzz.csv.gz SHA-256 mismatch: {b_sha}")

    h_by_tag = defaultdict(list)
    with gzip.open(H_PATH, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ts = datetime.fromisoformat(r["start_utc"]).replace(tzinfo=timezone.utc).timestamp()
            hdg = float(r["heading_deg"]) if r["heading_deg"] != "" else math.nan
            pitch = float(r["pitch_deg"]) if r["pitch_deg"] != "" else math.nan
            depth = float(r["least_depth_m"]) if r["least_depth_m"] != "" else math.nan
            h_by_tag[r["tag"]].append((ts, r["sonar"] == "no", r["usable"], hdg, pitch, depth))
    for t in h_by_tag:
        h_by_tag[t].sort(key=lambda x: x[0])

    events = defaultdict(lambda: {"BUZZ": [], "RC": []})
    with gzip.open(B_PATH, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            lbl = r["label"]
            if lbl in ("BUZZ", "RC"):
                events[r["ind"]][lbl].append((float(r["GMTtime"]), float(r["duration"])))
    for t in events:
        for lbl in ("BUZZ", "RC"):
            events[t][lbl].sort()
    return h_by_tag, events


def has_buzz_onset(buzz_starts, t0, t1):
    # buzz_starts is sorted 1D numpy array
    idx = np.searchsorted(buzz_starts, t0, side="left")
    return 1.0 if (idx < len(buzz_starts) and buzz_starts[idx] < t1) else 0.0


def has_rc_overlap(rc_starts, rc_ends, t0, t1):
    # Interval [s, e) overlaps [t0, t1) iff s < t1 and e > t0
    # Use binary search on rc_starts < t1
    hi = np.searchsorted(rc_starts, t1, side="left")
    if hi == 0:
        return 0.0
    # Check intervals before hi
    return 1.0 if np.any(rc_ends[:hi] > t0) else 0.0


def build_pair_records(pairs, h_by_tag, events):
    buzz_arr = {t: np.array([s for s, _ in ev["BUZZ"]], dtype=float) for t, ev in events.items()}
    rc_s_arr = {t: np.array([s for s, _ in ev["RC"]], dtype=float) for t, ev in events.items()}
    rc_e_arr = {t: np.array([s + d for s, d in ev["RC"]], dtype=float) for t, ev in events.items()}

    records = []
    for day, caller, listener in pairs:
        rows = h_by_tag[listener]
        c_all = [s for s, _ in events[caller]["RC"]] + [s for s, _ in events[caller]["BUZZ"]]
        c_min, c_max = min(c_all), max(c_all)
        start_cut = max(rows[0][0], c_min) + 1800.0

        cb = buzz_arr[caller]
        crs, cre = rc_s_arr[caller], rc_e_arr[caller]
        lb = buzz_arr[listener]
        lrs, lre = rc_s_arr[listener], rc_e_arr[listener]

        X0_list, Y_list = [], []
        ab_list, ar_list, ab_fut_list, ar_fut_list = [], [], [], []

        for i in range(1, len(rows) - 1):
            r0, r1, r2 = rows[i - 1], rows[i], rows[i + 1]
            if r1[0] < start_cut or r1[0] + 60.0 > c_max:
                continue
            if abs((r1[0] - r0[0]) - 60.0) > 1.0 or abs((r2[0] - r1[0]) - 60.0) > 1.0:
                continue
            if not (r0[1] and r1[1] and r2[1]):
                continue
            if any(math.isnan(x) for x in (r0[3], r1[3], r2[3], r1[4], r2[4], r0[5], r1[5])):
                continue
            if abs(r1[4]) > 60.0 or abs(r2[4]) > 60.0:
                continue

            t0, t1 = r1[0], r1[0] + 60.0
            prev_turn = abs(wrap_deg(r1[3] - r0[3]))
            next_turn = abs(wrap_deg(r2[3] - r1[3]))
            own_buzz = has_buzz_onset(lb, t0, t1)
            own_rc = has_rc_overlap(lrs, lre, t0, t1)
            depth_t = r1[5]
            d_depth = r1[5] - r0[5]
            abs_pitch = abs(r1[4])

            X0_list.append([1.0, prev_turn, own_buzz, own_rc, depth_t, d_depth, abs_pitch])
            Y_list.append(next_turn)
            ab_list.append(has_buzz_onset(cb, t0, t1))
            ar_list.append(has_rc_overlap(crs, cre, t0, t1))
            # Future-cue placebo: +2 minutes into future [t0+120, t0+180)
            ab_fut_list.append(has_buzz_onset(cb, t0 + 120.0, t1 + 120.0))
            ar_fut_list.append(has_rc_overlap(crs, cre, t0 + 120.0, t1 + 120.0))

        records.append({
            "day": day,
            "caller": caller,
            "listener": listener,
            "n": len(Y_list),
            "X0": np.array(X0_list, dtype=float),
            "Y": np.array(Y_list, dtype=float),
            "A_buzz": np.array(ab_list, dtype=float),
            "A_rc": np.array(ar_list, dtype=float),
            "A_buzz_fut": np.array(ab_fut_list, dtype=float),
            "A_rc_fut": np.array(ar_fut_list, dtype=float),
        })
    return records


def fit_ols(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def within_ols_slope(X0, cue, y):
    X1 = np.column_stack([X0, cue])
    b = fit_ols(X1, y)
    resid = y - X1 @ b
    n, p = X1.shape
    s2 = float(np.sum(resid ** 2)) / max(1, n - p)
    cov = s2 * np.linalg.pinv(X1.T @ X1)
    se = math.sqrt(max(0.0, float(cov[-1, -1])))
    return float(b[-1]), se


def eval_lodo(records, cue_key, cue_override=None):
    days = sorted(set(r["day"] for r in records))
    per_day = {}
    for hold in days:
        tr_X0, tr_c, tr_y = [], [], []
        te_X0, te_c, te_y = [], [], []
        for idx, r in enumerate(records):
            c = cue_override[idx] if cue_override is not None else r[cue_key]
            if r["day"] == hold:
                te_X0.append(r["X0"]); te_c.append(c); te_y.append(r["Y"])
            else:
                tr_X0.append(r["X0"]); tr_c.append(c); tr_y.append(r["Y"])
        X0_tr = np.vstack(tr_X0); c_tr = np.concatenate(tr_c); y_tr = np.concatenate(tr_y)
        X0_te = np.vstack(te_X0); c_te = np.concatenate(te_c); y_te = np.concatenate(te_y)

        b0 = fit_ols(X0_tr, y_tr)
        b1 = fit_ols(np.column_stack([X0_tr, c_tr]), y_tr)
        mse0 = float(np.mean((y_te - X0_te @ b0) ** 2))
        mse1 = float(np.mean((y_te - np.column_stack([X0_te, c_te]) @ b1) ** 2))
        slope_d, se_d = within_ols_slope(X0_te, c_te, y_te)
        per_day[hold] = {
            "n": int(len(y_te)),
            "n_cue": int(np.sum(c_te)),
            "mse0": mse0,
            "mse1": mse1,
            "dmse": mse0 - mse1,
            "train_beta": float(b1[-1]),
            "within_beta": slope_d,
            "within_se": se_d,
        }
    dmses = [per_day[d]["dmse"] for d in days]
    betas = [per_day[d]["within_beta"] for d in days]
    return {
        "days": days,
        "per_day": per_day,
        "mean_dmse": float(np.mean(dmses)),
        "n_pos_days": int(sum(v > 0 for v in dmses)),
        "n_days": len(days),
        "mean_within_beta": float(np.mean(betas)),
    }


def circular_shift_test(records, cue_key, obs_dmse, n_shifts=N_SHIFTS, seed=SEED):
    rng = np.random.default_rng(seed)
    null_dmses = []
    for _ in range(n_shifts):
        shifted = []
        for r in records:
            c = r[cue_key]
            n = len(c)
            off = int(rng.integers(15, max(16, n - 15)))
            shifted.append(np.roll(c, off))
        res = eval_lodo(records, cue_key, cue_override=shifted)
        null_dmses.append(res["mean_dmse"])
    arr = np.array(null_dmses)
    p_one = float((np.sum(arr >= obs_dmse) + 1) / (n_shifts + 1))
    return {
        "n_shifts": n_shifts,
        "seed": seed,
        "p_one_sided": p_one,
        "null_mean": float(np.mean(arr)),
        "null_median": float(np.median(arr)),
        "null_p95": float(np.percentile(arr, 95)),
    }


def eval_own_buzz_positive_control(records):
    """Sanity check: does listener B's OWN buzz in minute t predict its OWN next-minute heading turn?"""
    days = sorted(set(r["day"] for r in records))
    # Remove own_buzz (col 2) from X0 and test it as the cue
    dmses, betas = [], []
    for hold in days:
        tr_X0, tr_c, tr_y = [], [], []
        te_X0, te_c, te_y = [], [], []
        for r in records:
            X_nobuzz = np.delete(r["X0"], 2, axis=1)
            c = r["X0"][:, 2]
            if r["day"] == hold:
                te_X0.append(X_nobuzz); te_c.append(c); te_y.append(r["Y"])
            else:
                tr_X0.append(X_nobuzz); tr_c.append(c); tr_y.append(r["Y"])
        X0_tr = np.vstack(tr_X0); c_tr = np.concatenate(tr_c); y_tr = np.concatenate(tr_y)
        X0_te = np.vstack(te_X0); c_te = np.concatenate(te_c); y_te = np.concatenate(te_y)
        b0 = fit_ols(X0_tr, y_tr)
        b1 = fit_ols(np.column_stack([X0_tr, c_tr]), y_tr)
        mse0 = float(np.mean((y_te - X0_te @ b0) ** 2))
        mse1 = float(np.mean((y_te - np.column_stack([X0_te, c_te]) @ b1) ** 2))
        dmses.append(mse0 - mse1)
        slope_d, _ = within_ols_slope(X0_te, c_te, y_te)
        betas.append(slope_d)
    return {
        "mean_dmse": float(np.mean(dmses)),
        "n_pos_days": int(sum(v > 0 for v in dmses)),
        "n_days": len(days),
        "mean_within_beta": float(np.mean(betas)),
    }


def eval_proximate_single(records, cue_key):
    r = [x for x in records if x["caller"] == "sw19_241b" and x["listener"] == "sw19_241a"][0]
    beta, se = within_ols_slope(r["X0"], r[cue_key], r["Y"])
    rng = np.random.default_rng(SEED)
    c = r[cue_key]
    n = len(c)
    ge = 0
    for _ in range(N_SHIFTS):
        off = int(rng.integers(15, max(16, n - 15)))
        sb, _ = within_ols_slope(r["X0"], np.roll(c, off), r["Y"])
        if sb >= beta:
            ge += 1
    return {
        "pair": "sw19_241b -> sw19_241a",
        "n": r["n"],
        "n_cue": int(np.sum(c)),
        "within_beta_deg": beta,
        "within_se_deg": se,
        "shift_p_one_sided": float((ge + 1) / (N_SHIFTS + 1)),
    }


def run_arm(name, cue_key, fut_key, prim_recs, ctrl_recs):
    prim = eval_lodo(prim_recs, cue_key)
    shift = circular_shift_test(prim_recs, cue_key, prim["mean_dmse"])
    fut = eval_lodo(prim_recs, fut_key)
    usable_recs = [r for r in prim_recs if r["day"] in USABLE_YES_DAYS]
    usable = eval_lodo(usable_recs, cue_key)
    nodom_recs = [r for r in prim_recs if r["day"] != DOMINANT_DAY]
    nodom = eval_lodo(nodom_recs, cue_key)
    ctrl = eval_lodo(ctrl_recs, cue_key)
    prox = eval_proximate_single(prim_recs, cue_key)

    g1 = (prim["mean_dmse"] > 0.0) and (prim["n_pos_days"] >= 4)
    g2 = shift["p_one_sided"] < 0.05
    g3 = prim["mean_dmse"] > fut["mean_dmse"]
    g4 = (usable["mean_dmse"] > 0.0) and (nodom["mean_dmse"] > 0.0) and (prim["mean_dmse"] > ctrl["mean_dmse"])
    verdict = "CANDIDATE_SIGNAL" if (g1 and g2 and g3 and g4) else "FAILED_OR_NULL"

    return {
        "arm": name,
        "primary": prim,
        "circular_shift": shift,
        "future_placebo": fut,
        "usable_yes_3days": usable,
        "drop_dominant_2005": nodom,
        "distant_control": ctrl,
        "proximate_241": prox,
        "gates": {"G1_lodo_and_4of5": g1, "G2_shift_p05": g2, "G3_beats_future": g3, "G4_subsets_and_ctrl": g4},
        "verdict": verdict,
    }


def main():
    h_by_tag, events = load_data()
    prim_recs = build_pair_records(PRIMARY_PAIRS, h_by_tag, events)
    ctrl_recs = build_pair_records(CONTROL_PAIRS, h_by_tag, events)

    own_ctrl = eval_own_buzz_positive_control(prim_recs)
    arm_buzz = run_arm("A_buzz", "A_buzz", "A_buzz_fut", prim_recs, ctrl_recs)
    arm_rc = run_arm("A_rc_active", "A_rc", "A_rc_fut", prim_recs, ctrl_recs)

    pair_summary = [
        {"panel": "primary", "day": r["day"], "caller": r["caller"], "listener": r["listener"],
         "n": r["n"], "n_buzz": int(np.sum(r["A_buzz"])), "n_rc": int(np.sum(r["A_rc"])),
         "mean_turn_deg": float(np.mean(r["Y"]))}
        for r in prim_recs
    ] + [
        {"panel": "distant_control", "day": r["day"], "caller": r["caller"], "listener": r["listener"],
         "n": r["n"], "n_buzz": int(np.sum(r["A_buzz"])), "n_rc": int(np.sum(r["A_rc"])),
         "mean_turn_deg": float(np.mean(r["Y"]))}
        for r in ctrl_recs
    ]

    out = {
        "inputs": {
            "headings_csv_gz_sha256": H_SHA256,
            "rc_buzz_csv_gz_sha256": B_SHA256,
        },
        "totals": {
            "primary_pair_minutes": int(sum(r["n"] for r in prim_recs)),
            "primary_buzz_minutes": int(sum(int(np.sum(r["A_buzz"])) for r in prim_recs)),
            "primary_rc_minutes": int(sum(int(np.sum(r["A_rc"])) for r in prim_recs)),
            "control_pair_minutes": int(sum(r["n"] for r in ctrl_recs)),
            "control_buzz_minutes": int(sum(int(np.sum(r["A_buzz"])) for r in ctrl_recs)),
            "control_rc_minutes": int(sum(int(np.sum(r["A_rc"])) for r in ctrl_recs)),
        },
        "own_buzz_positive_control": own_ctrl,
        "arm_primary_A_buzz": arm_buzz,
        "arm_secondary_A_rc_active": arm_rc,
        "pair_summary": pair_summary,
    }

    out_dir = "experiments/norway-buzz-heading-turn"
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    lines = []
    lines.append("=== NORWAY COMPANION BUZZ/CLICK -> HEADING TURN (T-3847 FOLLOW-UP) ===")
    lines.append(f"Primary panel: {out['totals']['primary_pair_minutes']} pair-minutes across 5 days / 13 directed pairs "
                 f"(A_buzz={out['totals']['primary_buzz_minutes']}, A_rc={out['totals']['primary_rc_minutes']})")
    lines.append(f"Distant control: {out['totals']['control_pair_minutes']} pair-minutes across 3 groups / 8 directed pairs "
                 f"(A_buzz={out['totals']['control_buzz_minutes']}, A_rc={out['totals']['control_rc_minutes']})")
    lines.append(f"Own-buzz positive control (sanity check): LODO mean_dMSE={own_ctrl['mean_dmse']:+.4f} "
                 f"({own_ctrl['n_pos_days']}/{own_ctrl['n_days']} days pos), mean within_beta={own_ctrl['mean_within_beta']:+.2f} deg")
    lines.append("")

    for arm in (arm_buzz, arm_rc):
        p = arm["primary"]
        s = arm["circular_shift"]
        lines.append(f"--- ARM: {arm['arm']} | VERDICT: {arm['verdict']} ---")
        lines.append(f"  Primary LODO mean_dMSE: {p['mean_dmse']:+.4f} ({p['n_pos_days']}/{p['n_days']} days pos), "
                     f"mean within_beta: {p['mean_within_beta']:+.3f} deg")
        for d in p["days"]:
            pd = p["per_day"][d]
            lines.append(f"    {d}: n={pd['n']:4d}, cue={pd['n_cue']:3d}, MSE0={pd['mse0']:.3f}, MSE1={pd['mse1']:.3f}, "
                         f"dMSE={pd['dmse']:+.4f}, within_beta={pd['within_beta']:+.3f} +/- {pd['within_se']:.3f} deg")
        lines.append(f"  Circular shift (500 draws, seed {SEED}): p_one_sided={s['p_one_sided']:.4f} "
                     f"(null mean={s['null_mean']:+.4f}, p95={s['null_p95']:+.4f})")
        lines.append(f"  Future-cue placebo (+2 min): mean_dMSE={arm['future_placebo']['mean_dmse']:+.4f} "
                     f"({arm['future_placebo']['n_pos_days']}/{arm['future_placebo']['n_days']} days pos), "
                     f"mean within_beta={arm['future_placebo']['mean_within_beta']:+.3f} deg")
        lines.append(f"  usable=='yes' 3-day subset:  mean_dMSE={arm['usable_yes_3days']['mean_dmse']:+.4f} "
                     f"({arm['usable_yes_3days']['n_pos_days']}/{arm['usable_yes_3days']['n_days']} days pos)")
        lines.append(f"  Drop dominant 2005-07-18:    mean_dMSE={arm['drop_dominant_2005']['mean_dmse']:+.4f} "
                     f"({arm['drop_dominant_2005']['n_pos_days']}/{arm['drop_dominant_2005']['n_days']} days pos)")
        lines.append(f"  Distant control (23-59 km):  mean_dMSE={arm['distant_control']['mean_dmse']:+.4f} "
                     f"({arm['distant_control']['n_pos_days']}/{arm['distant_control']['n_days']} groups pos), "
                     f"mean within_beta={arm['distant_control']['mean_within_beta']:+.3f} deg")
        pr = arm["proximate_241"]
        lines.append(f"  Proximate sw19_241b->241a:   n={pr['n']}, cue={pr['n_cue']}, "
                     f"within_beta={pr['within_beta_deg']:+.3f} +/- {pr['within_se_deg']:.3f} deg, "
                     f"shift p={pr['shift_p_one_sided']:.4f}")
        lines.append(f"  Gates: {arm['gates']}")
        lines.append("")

    text = "\n".join(lines)
    with open(os.path.join(out_dir, "output.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
