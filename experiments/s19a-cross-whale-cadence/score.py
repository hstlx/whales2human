#!/usr/bin/env python3
"""Score cross-whale inter-coda cadence entrainment on S19A (stdlib only)."""

from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import os
import random
from collections import Counter, defaultdict
from pathlib import Path

SHA_S19A = "17b37605e56a21fb96bff301a2d43c4139693f7def23d4e3801d046026069856"
SHA_DC = "53dd44fbfb0040da93656aa44883954f3abe18dd6539e90c625af86a96db6b45"

MIN_GAP = 0.5
MAX_GAP = 30.0
MIN_DATES = 8
MIN_PER_DATE = 5
MIN_TOTAL = 100
N_PERM = 2000
SEED_PERM = 20261229
N_POWER = 200
SEED_POWER = 20261230
POWER_BETAS = [0.05, 0.10, 0.15, 0.20, 0.30]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def parse_dmy(s: str) -> str | None:
    s = (s or "").strip().replace("/", "-")
    parts = s.split("-")
    if len(parts) != 3:
        return None
    try:
        a, b, c = int(parts[0]), int(parts[1]), int(parts[2])
    except ValueError:
        return None
    if len(parts[0]) == 4:
        return f"{a:04d}-{b:02d}-{c:02d}"
    return f"{c:04d}-{b:02d}-{a:02d}"


def load_dates(dc_path: Path) -> dict[str, str]:
    if sha256_file(dc_path) != SHA_DC:
        raise ValueError("DominicaCodas.csv SHA-256 mismatch")
    lookup: dict[str, str] = {}
    with dc_path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            cn = (row.get("codaNUM2018") or "").strip()
            dt = parse_dmy(row.get("Date", ""))
            if cn and dt:
                lookup[cn] = dt
    return lookup


def load_s19a(s19a_path: Path, date_map: dict[str, str]):
    if sha256_file(s19a_path) != SHA_S19A:
        raise ValueError("S19A CSV SHA-256 mismatch")

    tag_rows: dict[str, list[dict]] = defaultdict(list)
    tag_dates: dict[str, Counter] = defaultdict(Counter)
    tag_focal_counts: Counter = Counter()
    stats = Counter()

    with s19a_path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        for idx, row in enumerate(csv.DictReader(f), start=1):
            stats["raw_rows"] += 1
            tag = (row.get("Tag") or "").strip()
            if not tag or tag.endswith("133b"):
                stats["excluded_tag"] += 1
                continue
            bout = (row.get("Bout") or "").strip()
            whale = (row.get("Whale") or "").strip()
            if not bout or not whale:
                stats["excluded_missing_key"] += 1
                continue
            try:
                tsto = float((row.get("TsTo") or "").strip())
                nclicks = int(float((row.get("nClicks") or "").strip()))
            except ValueError:
                stats["excluded_bad_numeric"] += 1
                continue
            if not math.isfinite(tsto) or tsto < 0.0 or nclicks < 2:
                stats["excluded_bad_numeric"] += 1
                continue
            if tag.endswith("106a") and tsto > 30625.0:
                stats["excluded_106a_tagoff"] += 1
                continue

            m = nclicks - 1
            dur = 0.0
            ok = True
            for k in range(1, m + 1):
                raw_ici = (row.get(f"ICI{k}") or "").strip()
                try:
                    val = float(raw_ici)
                except ValueError:
                    ok = False
                    break
                if not math.isfinite(val) or val <= 0.0:
                    ok = False
                    break
                dur += val
            if not ok:
                stats["excluded_bad_ici"] += 1
                continue

            focal_raw = (row.get("Focal") or "").strip()
            focal = 1 if focal_raw in ("1", "1.0") else (0 if focal_raw in ("0", "0.0") else -1)
            cn = (row.get("codaNUM2018") or "").strip()
            dt = date_map.get(cn)
            if dt:
                tag_dates[tag][dt] += 1
            if focal == 1:
                tag_focal_counts[tag] += 1

            tag_rows[tag].append(
                {
                    "row_id": idx,
                    "tag": tag,
                    "bout": bout,
                    "whale": whale,
                    "focal": focal,
                    "t": tsto,
                    "end": tsto + dur,
                }
            )

    by_date_tags: dict[str, list[str]] = defaultdict(list)
    tag_modal_date: dict[str, str] = {}
    for tag in sorted(tag_rows):
        if not tag_dates[tag]:
            stats["excluded_no_date_tag"] += 1
            continue
        modal_dt = tag_dates[tag].most_common(1)[0][0]
        tag_modal_date[tag] = modal_dt
        by_date_tags[modal_dt].append(tag)

    canonical_tags: dict[str, str] = {}
    for dt, tags in sorted(by_date_tags.items()):
        tags_sorted = sorted(
            tags,
            key=lambda tg: (-tag_focal_counts[tg], -len(tag_rows[tg]), tg),
        )
        canonical_tags[dt] = tags_sorted[0]

    return tag_rows, canonical_tags, stats


def build_transitions(tag_rows: dict[str, list[dict]], canonical_tags: dict[str, str]):
    transitions = []
    counts = Counter()

    for dt, tag in sorted(canonical_tags.items()):
        by_bout: dict[str, list[dict]] = defaultdict(list)
        for r in tag_rows[tag]:
            by_bout[r["bout"]].append(r)

        for bout, rows in sorted(by_bout.items()):
            rows.sort(key=lambda r: (r["t"], r["row_id"]))
            # Precompute per-whale lists for fast future lookup
            by_whale: dict[str, list[int]] = defaultdict(list)
            for pos, r in enumerate(rows):
                by_whale[r["whale"]].append(pos)

            # Map each position to its index inside its whale's list
            pos_to_widx: dict[int, int] = {}
            for w, plist in by_whale.items():
                for widx, pos in enumerate(plist):
                    pos_to_widx[pos] = widx

            for pos, b_next in enumerate(rows):
                wb = b_next["whale"]
                widx_b = pos_to_widx[pos]
                if widx_b < 2:
                    continue
                pos_b_curr = by_whale[wb][widx_b - 1]
                pos_b_prev = by_whale[wb][widx_b - 2]
                b_curr = rows[pos_b_curr]
                b_prev = rows[pos_b_prev]

                g_b_prev = b_curr["t"] - b_prev["t"]
                g_b_next = b_next["t"] - b_curr["t"]
                if not (MIN_GAP <= g_b_prev <= MAX_GAP and MIN_GAP <= g_b_next <= MAX_GAP):
                    counts["b_gap_out_of_range"] += 1
                    continue

                # Find most recent intervening coda from a different whale with t_B_curr < t_A < t_B_next
                a_pos = None
                for cand in range(pos - 1, pos_b_curr, -1):
                    r_cand = rows[cand]
                    if r_cand["whale"] != wb and b_curr["t"] < r_cand["t"] < b_next["t"]:
                        a_pos = cand
                        break
                if a_pos is None:
                    counts["no_intervening_other"] += 1
                    continue

                a_curr = rows[a_pos]
                wa = a_curr["whale"]
                widx_a = pos_to_widx[a_pos]
                if widx_a < 1:
                    counts["no_prior_a"] += 1
                    continue
                a_prev = rows[by_whale[wa][widx_a - 1]]
                g_a_curr = a_curr["t"] - a_prev["t"]
                if not (MIN_GAP <= g_a_curr <= MAX_GAP):
                    counts["a_gap_out_of_range"] += 1
                    continue

                # Anti-causal future cue: next coda of whale A strictly after t_B_next
                x_future = None
                if widx_a + 1 < len(by_whale[wa]):
                    for fut_widx in range(widx_a + 1, len(by_whale[wa])):
                        a_fut = rows[by_whale[wa][fut_widx]]
                        if a_fut["t"] > b_next["t"]:
                            prev_of_fut = rows[by_whale[wa][fut_widx - 1]]
                            g_a_fut = a_fut["t"] - prev_of_fut["t"]
                            if MIN_GAP <= g_a_fut <= MAX_GAP:
                                x_future = math.log(g_a_fut)
                            break

                transitions.append(
                    {
                        "date": dt,
                        "tag": tag,
                        "bout": f"{tag}::{bout}",
                        "focal_b": b_next["focal"],
                        "focal_a": a_curr["focal"],
                        "non_overlap": a_curr["end"] < b_next["t"],
                        "x_own": math.log(g_b_prev),
                        "x_other": math.log(g_a_curr),
                        "y": math.log(g_b_next),
                        "x_future": x_future,
                    }
                )
    return transitions, counts


def fit_ols_1d(xs: list[float], ys: list[float]) -> tuple[float, float]:
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 1e-15:
        return my, 0.0
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b1 = sxy / sxx
    b0 = my - b1 * mx
    return b0, b1


def fit_ols_2d(x1s: list[float], x2s: list[float], ys: list[float]) -> tuple[float, float, float]:
    n = len(ys)
    m1 = sum(x1s) / n
    m2 = sum(x2s) / n
    my = sum(ys) / n
    s11 = sum((a - m1) ** 2 for a in x1s)
    s22 = sum((b - m2) ** 2 for b in x2s)
    s12 = sum((a - m1) * (b - m2) for a, b in zip(x1s, x2s))
    s1y = sum((a - m1) * (y - my) for a, y in zip(x1s, ys))
    s2y = sum((b - m2) * (y - my) for b, y in zip(x2s, ys))
    det = s11 * s22 - s12 * s12
    if abs(det) <= 1e-15:
        b0, b1 = fit_ols_1d(x1s, ys)
        return b0, b1, 0.0
    b1 = (s22 * s1y - s12 * s2y) / det
    b2 = (s11 * s2y - s12 * s1y) / det
    b0 = my - b1 * m1 - b2 * m2
    return b0, b1, b2


def partial_corr(x1s: list[float], x2s: list[float], ys: list[float]) -> float:
    a0, a1 = fit_ols_1d(x1s, ys)
    c0, c1 = fit_ols_1d(x1s, x2s)
    ry = [y - (a0 + a1 * x1) for x1, y in zip(x1s, ys)]
    rx = [x2 - (c0 + c1 * x1) for x1, x2 in zip(x1s, x2s)]
    syy = sum(v * v for v in ry)
    sxx = sum(v * v for v in rx)
    if syy <= 1e-15 or sxx <= 1e-15:
        return 0.0
    return sum(a * b for a, b in zip(rx, ry)) / math.sqrt(sxx * syy)


def filter_qualifying(rows: list[dict], min_per_date: int = MIN_PER_DATE):
    by_date: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_date[r["date"]].append(r)
    kept_dates = sorted(dt for dt, lst in by_date.items() if len(lst) >= min_per_date)
    kept = [r for dt in kept_dates for r in by_date[dt]]
    return kept, kept_dates


def eval_lodo(rows: list[dict], cue_key: str = "x_other", min_per_date: int = MIN_PER_DATE):
    kept, dates = filter_qualifying(rows, min_per_date=min_per_date)
    if len(dates) < 2:
        return None
    by_date: dict[str, list[dict]] = defaultdict(list)
    for r in kept:
        by_date[r["date"]].append(r)

    per_date = {}
    mse0_list = []
    mse1_list = []
    delta_list = []
    rpart_list = []
    beta_list = []

    for dt in dates:
        test = by_date[dt]
        train = [r for d2 in dates if d2 != dt for r in by_date[d2]]
        tr_x1 = [r["x_own"] for r in train]
        tr_x2 = [r[cue_key] for r in train]
        tr_y = [r["y"] for r in train]

        b0_0, b1_0 = fit_ols_1d(tr_x1, tr_y)
        b0_1, b1_1, b2_1 = fit_ols_2d(tr_x1, tr_x2, tr_y)

        te_mse0 = sum((r["y"] - (b0_0 + b1_0 * r["x_own"])) ** 2 for r in test) / len(test)
        te_mse1 = sum(
            (r["y"] - (b0_1 + b1_1 * r["x_own"] + b2_1 * r[cue_key])) ** 2 for r in test
        ) / len(test)
        delta = te_mse0 - te_mse1
        rp = partial_corr(
            [r["x_own"] for r in test],
            [r[cue_key] for r in test],
            [r["y"] for r in test],
        )

        per_date[dt] = {
            "n": len(test),
            "mse0": te_mse0,
            "mse1": te_mse1,
            "delta_mse": delta,
            "r_partial": rp,
            "train_beta_other": b2_1,
        }
        mse0_list.append(te_mse0)
        mse1_list.append(te_mse1)
        delta_list.append(delta)
        rpart_list.append(rp)
        beta_list.append(b2_1)

    mean_mse0 = sum(mse0_list) / len(dates)
    mean_mse1 = sum(mse1_list) / len(dates)
    mean_delta = sum(delta_list) / len(dates)
    rel_mse = mean_delta / mean_mse0 if mean_mse0 > 0 else 0.0
    pos_dates = sum(1 for d in delta_list if d > 0)

    # Pooled OLS fit across all qualifying rows for descriptive slope
    all_b0, all_b1, all_b2 = fit_ols_2d(
        [r["x_own"] for r in kept],
        [r[cue_key] for r in kept],
        [r["y"] for r in kept],
    )

    return {
        "n_dates": len(dates),
        "n_transitions": len(kept),
        "dates": dates,
        "mean_mse0": mean_mse0,
        "mean_mse1": mean_mse1,
        "delta_mse": mean_delta,
        "rel_mse": rel_mse,
        "pos_dates": pos_dates,
        "pos_date_frac": pos_dates / len(dates),
        "mean_r_partial": sum(rpart_list) / len(dates),
        "mean_train_beta_other": sum(beta_list) / len(dates),
        "pooled_beta_own": all_b1,
        "pooled_beta_other": all_b2,
        "per_date": per_date,
    }


def sign_flip_pvalue(deltas: list[float], seed: int = 20261229) -> float:
    d = len(deltas)
    obs = sum(deltas)
    if d <= 16:
        ge = 0
        total = 1 << d
        for signs in itertools.product((-1, 1), repeat=d):
            if sum(x * s for x, s in zip(deltas, signs)) >= obs - 1e-15:
                ge += 1
        return ge / total
    rng = random.Random(seed)
    draws = 10000
    ge = 0
    for _ in range(draws):
        val = sum(x if rng.random() < 0.5 else -x for x in deltas)
        if val >= obs - 1e-15:
            ge += 1
    return (1 + ge) / (draws + 1)


def within_bout_permutation(kept: list[dict], obs_delta: float, obs_r: float):
    rng = random.Random(SEED_PERM)
    bout_indices: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(kept):
        bout_indices[r["bout"]].append(i)

    ge_delta = 0
    ge_r = 0
    null_deltas = []
    base = [dict(r) for r in kept]

    for _ in range(N_PERM):
        for idxs in bout_indices.values():
            if len(idxs) > 1:
                vals = [kept[i]["x_other"] for i in idxs]
                rng.shuffle(vals)
                for i, v in zip(idxs, vals):
                    base[i]["x_other"] = v
        res = eval_lodo(base, cue_key="x_other", min_per_date=MIN_PER_DATE)
        nd = res["delta_mse"]
        nr = res["mean_r_partial"]
        null_deltas.append(nd)
        if nd >= obs_delta - 1e-15:
            ge_delta += 1
        if nr >= obs_r - 1e-15:
            ge_r += 1

    null_deltas.sort()
    return {
        "n_perm": N_PERM,
        "p_perm_delta_mse": (1 + ge_delta) / (N_PERM + 1),
        "p_perm_r_partial": (1 + ge_r) / (N_PERM + 1),
        "null_delta_mean": sum(null_deltas) / len(null_deltas),
        "null_delta_p95": null_deltas[int(0.95 * len(null_deltas))],
    }


def planted_power_calibration(kept: list[dict]):
    rng = random.Random(SEED_POWER)
    bout_indices: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(kept):
        bout_indices[r["bout"]].append(i)

    bout_means = {
        b: sum(kept[i]["x_other"] for i in idxs) / len(idxs)
        for b, idxs in bout_indices.items()
    }

    power_table = {}
    for beta in POWER_BETAS:
        detected = 0
        for rep in range(N_POWER):
            sim = [dict(r) for r in kept]
            for b, idxs in bout_indices.items():
                vals = [kept[i]["x_other"] for i in idxs]
                if len(idxs) > 1:
                    rng.shuffle(vals)
                bm = bout_means[b]
                for i, v in zip(idxs, vals):
                    sim[i]["x_other"] = v
                    sim[i]["y"] = kept[i]["y"] + beta * (v - bm)
            res = eval_lodo(sim, cue_key="x_other", min_per_date=MIN_PER_DATE)
            deltas = [res["per_date"][dt]["delta_mse"] for dt in res["dates"]]
            p_sf = sign_flip_pvalue(deltas, seed=SEED_POWER + rep)
            if res["rel_mse"] >= 0.01 and p_sf < 0.05:
                detected += 1
        power_table[f"{beta:.2f}"] = {
            "detected": detected,
            "trials": N_POWER,
            "power": detected / N_POWER,
        }
    return power_table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.environ.get("W2H_DATA_DIR", "data"))
    ap.add_argument("--out-dir", default=str(Path(__file__).resolve().parent))
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    out_dir = Path(args.out_dir)
    s19a_path = data_dir / "dswp-2014-2016-retagged-maor-2025.csv"
    dc_path = data_dir / "DominicaCodas.csv"

    date_map = load_dates(dc_path)
    tag_rows, canonical_tags, load_stats = load_s19a(s19a_path, date_map)
    transitions, build_stats = build_transitions(tag_rows, canonical_tags)

    kept, dates = filter_qualifying(transitions, min_per_date=MIN_PER_DATE)
    primary = eval_lodo(transitions, cue_key="x_other", min_per_date=MIN_PER_DATE)

    if primary is None or primary["n_dates"] < MIN_DATES or primary["n_transitions"] < MIN_TOTAL:
        verdict = "INCONCLUSIVE"
        results = {
            "verdict": verdict,
            "canonical_tags": canonical_tags,
            "load_stats": dict(load_stats),
            "build_stats": dict(build_stats),
            "primary": primary,
        }
    else:
        deltas = [primary["per_date"][dt]["delta_mse"] for dt in primary["dates"]]
        p_sign = sign_flip_pvalue(deltas)
        perm = within_bout_permutation(kept, primary["delta_mse"], primary["mean_r_partial"])

        # C2: Anti-causal future-cue placebo on matched subset
        c2_rows = [r for r in kept if r["x_future"] is not None]
        c2_causal = eval_lodo(c2_rows, cue_key="x_other", min_per_date=MIN_PER_DATE)
        c2_future = eval_lodo(c2_rows, cue_key="x_future", min_per_date=MIN_PER_DATE)

        # G1: Focal listener only (Focal_B == 1, Focal_A == 0)
        g1_rows = [r for r in transitions if r["focal_b"] == 1 and r["focal_a"] == 0]
        g1 = eval_lodo(g1_rows, cue_key="x_other", min_per_date=MIN_PER_DATE)

        # G2: Strictly non-overlapping completed cue (End_A < TsTo_B_next)
        g2_rows = [r for r in transitions if r["non_overlap"]]
        g2 = eval_lodo(g2_rows, cue_key="x_other", min_per_date=MIN_PER_DATE)

        # G3: Leave-largest-date-out (by n and by delta_mse)
        largest_n_dt = max(primary["dates"], key=lambda dt: (primary["per_date"][dt]["n"], dt))
        largest_gain_dt = max(
            primary["dates"], key=lambda dt: (primary["per_date"][dt]["delta_mse"], dt)
        )
        g3_no_largest_n = eval_lodo(
            [r for r in kept if r["date"] != largest_n_dt],
            cue_key="x_other",
            min_per_date=MIN_PER_DATE,
        )
        g3_no_largest_gain = eval_lodo(
            [r for r in kept if r["date"] != largest_gain_dt],
            cue_key="x_other",
            min_per_date=MIN_PER_DATE,
        )

        # Planted-signal power calibration
        power = planted_power_calibration(kept)

        gate1 = (
            primary["delta_mse"] > 0.0
            and primary["rel_mse"] >= 0.01
            and primary["pos_date_frac"] >= 0.70
        )
        gate2 = perm["p_perm_delta_mse"] < 0.01
        gate3 = (
            c2_causal is not None
            and c2_future is not None
            and c2_causal["delta_mse"] > c2_future["delta_mse"]
        )
        gate4 = (
            g1 is not None
            and g1["delta_mse"] > 0.0
            and g2 is not None
            and g2["delta_mse"] > 0.0
        )
        gate5 = (
            g3_no_largest_n is not None
            and g3_no_largest_n["delta_mse"] > 0.0
            and g3_no_largest_gain is not None
            and g3_no_largest_gain["delta_mse"] > 0.0
            and p_sign < 0.05
        )
        verdict = "SUPPORTED" if (gate1 and gate2 and gate3 and gate4 and gate5) else "NOT_SUPPORTED"

        results = {
            "verdict": verdict,
            "gates": {
                "gate1_effect_and_breadth": gate1,
                "gate2_within_bout_perm": gate2,
                "gate3_causal_beats_future": gate3,
                "gate4_focal_and_nonoverlap": gate4,
                "gate5_lodo_and_signflip": gate5,
            },
            "canonical_tags": canonical_tags,
            "load_stats": dict(load_stats),
            "build_stats": dict(build_stats),
            "primary": primary,
            "sign_flip_p": p_sign,
            "c1_within_bout_perm": perm,
            "c2_future_placebo": {
                "n_matched_raw": len(c2_rows),
                "causal": c2_causal,
                "future": c2_future,
            },
            "g1_focal_listener": g1,
            "g2_non_overlapping": g2,
            "g3_leave_one_out": {
                "largest_n_date": largest_n_dt,
                "without_largest_n": g3_no_largest_n,
                "largest_gain_date": largest_gain_dt,
                "without_largest_gain": g3_no_largest_gain,
            },
            "power_calibration": power,
        }

    (out_dir / "results.json").write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")

    lines = [
        f"VERDICT: {results['verdict']}",
        f"Qualifying dates: {primary['n_dates']} | Total transitions: {primary['n_transitions']}",
        f"Equal-date LODO MSE0: {primary['mean_mse0']:.6f} -> MSE1: {primary['mean_mse1']:.6f}",
        f"Delta_MSE: {primary['delta_mse']:+.6f} ({primary['rel_mse']*100:+.3f}%)",
        f"Positive dates: {primary['pos_dates']}/{primary['n_dates']} ({primary['pos_date_frac']*100:.1f}%)",
        f"Equal-date mean partial r(x_other, y | x_own): {primary['mean_r_partial']:+.6f}",
        f"Pooled OLS slopes: beta_own={primary['pooled_beta_own']:+.6f}, beta_other={primary['pooled_beta_other']:+.6f}",
    ]
    if "sign_flip_p" in results:
        lines.append(f"G4 sign-flip p: {results['sign_flip_p']:.6f}")
        p = results["c1_within_bout_perm"]
        lines.append(
            f"C1 within-bout perm (N={p['n_perm']}): p_delta={p['p_perm_delta_mse']:.6f}, "
            f"p_r={p['p_perm_r_partial']:.6f}, null_mean={p['null_delta_mean']:+.6f}, null_p95={p['null_delta_p95']:+.6f}"
        )
        c2c = results["c2_future_placebo"]["causal"]
        c2f = results["c2_future_placebo"]["future"]
        if c2c and c2f:
            lines.append(
                f"C2 future placebo (dates={c2c['n_dates']}, n={c2c['n_transitions']}): "
                f"causal_delta={c2c['delta_mse']:+.6f} ({c2c['rel_mse']*100:+.3f}%) vs "
                f"future_delta={c2f['delta_mse']:+.6f} ({c2f['rel_mse']*100:+.3f}%)"
            )
        g1 = results["g1_focal_listener"]
        g2 = results["g2_non_overlapping"]
        if g1:
            lines.append(
                f"G1 focal-listener (dates={g1['n_dates']}, n={g1['n_transitions']}): "
                f"delta={g1['delta_mse']:+.6f} ({g1['rel_mse']*100:+.3f}%), pos={g1['pos_dates']}/{g1['n_dates']}"
            )
        if g2:
            lines.append(
                f"G2 non-overlapping (dates={g2['n_dates']}, n={g2['n_transitions']}): "
                f"delta={g2['delta_mse']:+.6f} ({g2['rel_mse']*100:+.3f}%), pos={g2['pos_dates']}/{g2['n_dates']}"
            )
        g3 = results["g3_leave_one_out"]
        lines.append(
            f"G3 drop largest-n ({g3['largest_n_date']}): delta={g3['without_largest_n']['delta_mse']:+.6f} | "
            f"drop largest-gain ({g3['largest_gain_date']}): delta={g3['without_largest_gain']['delta_mse']:+.6f}"
        )
        lines.append("Gates: " + ", ".join(f"{k}={v}" for k, v in results["gates"].items()))
        lines.append(
            "Power calibration (rel_MSE>=1% & p_sign<0.05): "
            + ", ".join(
                f"beta={b}:{v['power']*100:.1f}%({v['detected']}/{v['trials']})"
                for b, v in results["power_calibration"].items()
            )
        )

    out_text = "\n".join(lines) + "\n"
    (out_dir / "output.txt").write_text(out_text)
    print(out_text, end="")


if __name__ == "__main__":
    main()
