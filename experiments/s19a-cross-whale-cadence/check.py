#!/usr/bin/env python3
"""Independent stdlib-only verification script for s19a-cross-whale-cadence.

Re-parses raw S19A and S01 DominicaCodas CSVs from scratch, solves OLS via
3x3 Gaussian elimination (independent of score.py's closed-form formulas),
recomputes primary, control, and guard metrics, and checks exact parity
against results.json.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

EXPECTED_SHA_S19A = "17b37605e56a21fb96bff301a2d43c4139693f7def23d4e3801d046026069856"
EXPECTED_SHA_DC = "53dd44fbfb0040da93656aa44883954f3abe18dd6539e90c625af86a96db6b45"
TOL = 1e-9


def sha256_hex(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_date(raw: str) -> str | None:
    s = (raw or "").strip().replace("/", "-")
    bits = s.split("-")
    if len(bits) != 3:
        return None
    try:
        x, y, z = int(bits[0]), int(bits[1]), int(bits[2])
    except ValueError:
        return None
    return f"{x:04d}-{y:02d}-{z:02d}" if len(bits[0]) == 4 else f"{z:04d}-{y:02d}-{x:02d}"


def solve_linear(a: list[list[float]], b: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting for small linear systems."""
    n = len(b)
    m = [row[:] + [rhs] for row, rhs in zip(a, b)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) <= 1e-15:
            raise ValueError("Singular normal matrix")
        m[col], m[piv] = m[piv], m[col]
        div = m[col][col]
        for j in range(col, n + 1):
            m[col][j] /= div
        for r in range(n):
            if r != col:
                fac = m[r][col]
                for j in range(col, n + 1):
                    m[r][j] -= fac * m[col][j]
    return [m[i][n] for i in range(n)]


def ols_matrix(design: list[list[float]], y: list[float]) -> list[float]:
    p = len(design[0])
    xtx = [[0.0] * p for _ in range(p)]
    xty = [0.0] * p
    for row, yi in zip(design, y):
        for i in range(p):
            xty[i] += row[i] * yi
            for j in range(p):
                xtx[i][j] += row[i] * row[j]
    return solve_linear(xtx, xty)


def lodo_recount(records: list[tuple], cue_idx: int, min_per_date: int = 5):
    grouped: dict[str, list[tuple]] = defaultdict(list)
    for rec in records:
        grouped[rec[0]].append(rec)
    dates = sorted(d for d, lst in grouped.items() if len(lst) >= min_per_date)
    if len(dates) < 2:
        return None
    m0s, m1s, deltas = [], [], []
    per_date = {}
    for dt in dates:
        te = grouped[dt]
        tr = [r for d2 in dates if d2 != dt for r in grouped[d2]]
        coef0 = ols_matrix([[1.0, r[4]] for r in tr], [r[6] for r in tr])
        coef1 = ols_matrix([[1.0, r[4], r[cue_idx]] for r in tr], [r[6] for r in tr])
        e0 = sum((r[6] - (coef0[0] + coef0[1] * r[4])) ** 2 for r in te) / len(te)
        e1 = sum((r[6] - (coef1[0] + coef1[1] * r[4] + coef1[2] * r[cue_idx])) ** 2 for r in te) / len(te)
        per_date[dt] = (len(te), e0, e1, e0 - e1)
        m0s.append(e0)
        m1s.append(e1)
        deltas.append(e0 - e1)
    mean0 = sum(m0s) / len(dates)
    mean1 = sum(m1s) / len(dates)
    mdelta = sum(deltas) / len(dates)
    return {
        "n_dates": len(dates),
        "n_transitions": sum(len(grouped[d]) for d in dates),
        "dates": dates,
        "mean_mse0": mean0,
        "mean_mse1": mean1,
        "delta_mse": mdelta,
        "rel_mse": mdelta / mean0,
        "pos_dates": sum(1 for d in deltas if d > 0.0),
        "per_date": per_date,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.environ.get("W2H_DATA_DIR", "data"))
    ap.add_argument("--results", default=str(Path(__file__).resolve().parent / "results.json"))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "recount.txt"))
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    s19a_path = data_dir / "dswp-2014-2016-retagged-maor-2025.csv"
    dc_path = data_dir / "DominicaCodas.csv"

    assert sha256_hex(s19a_path) == EXPECTED_SHA_S19A, "S19A SHA-256 mismatch"
    assert sha256_hex(dc_path) == EXPECTED_SHA_DC, "DominicaCodas SHA-256 mismatch"

    coda_date = {}
    with dc_path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            cn = (row.get("codaNUM2018") or "").strip()
            dt = normalize_date(row.get("Date", ""))
            if cn and dt:
                coda_date[cn] = dt

    by_tag = defaultdict(list)
    tag_date_votes = defaultdict(Counter)
    tag_focal = Counter()
    with s19a_path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        for row_num, row in enumerate(csv.DictReader(f), 1):
            tg = (row.get("Tag") or "").strip()
            bt = (row.get("Bout") or "").strip()
            wh = (row.get("Whale") or "").strip()
            if not tg or tg.endswith("133b") or not bt or not wh:
                continue
            try:
                t = float((row.get("TsTo") or "").strip())
                nc = int(float((row.get("nClicks") or "").strip()))
            except ValueError:
                continue
            if not math.isfinite(t) or t < 0.0 or nc < 2:
                continue
            if tg.endswith("106a") and t > 30625.0:
                continue
            dur = 0.0
            valid = True
            for k in range(1, nc):
                try:
                    v = float((row.get(f"ICI{k}") or "").strip())
                except ValueError:
                    valid = False
                    break
                if not math.isfinite(v) or v <= 0.0:
                    valid = False
                    break
                dur += v
            if not valid:
                continue
            fraw = (row.get("Focal") or "").strip()
            foc = 1 if fraw in ("1", "1.0") else (0 if fraw in ("0", "0.0") else -1)
            if foc == 1:
                tag_focal[tg] += 1
            cn = (row.get("codaNUM2018") or "").strip()
            if cn in coda_date:
                tag_date_votes[tg][coda_date[cn]] += 1
            by_tag[tg].append((t, row_num, bt, wh, foc, t + dur))

    date_candidates = defaultdict(list)
    for tg in sorted(by_tag):
        if tag_date_votes[tg]:
            dt = tag_date_votes[tg].most_common(1)[0][0]
            date_candidates[dt].append(tg)

    canonical = {
        dt: sorted(tgs, key=lambda g: (-tag_focal[g], -len(by_tag[g]), g))[0]
        for dt, tgs in sorted(date_candidates.items())
    }

    # Tuple format: (date, focal_b, focal_a, non_overlap, x_own, x_other, y, x_future)
    recs = []
    for dt, tg in sorted(canonical.items()):
        bouts = defaultdict(list)
        for item in by_tag[tg]:
            bouts[item[2]].append(item)
        for bt, items in sorted(bouts.items()):
            items.sort(key=lambda z: (z[0], z[1]))
            hist = defaultdict(list)
            for idx, item in enumerate(items):
                hist[item[3]].append(idx)
            for idx, (t_bn, _, _, wb, foc_b, _) in enumerate(items):
                wlist = hist[wb]
                k_b = wlist.index(idx)
                if k_b < 2:
                    continue
                idx_bc = wlist[k_b - 1]
                idx_bp = wlist[k_b - 2]
                t_bc = items[idx_bc][0]
                t_bp = items[idx_bp][0]
                gb_prev = t_bc - t_bp
                gb_next = t_bn - t_bc
                if not (0.5 <= gb_prev <= 30.0 and 0.5 <= gb_next <= 30.0):
                    continue
                a_idx = None
                for j in range(idx - 1, idx_bc, -1):
                    if items[j][3] != wb and t_bc < items[j][0] < t_bn:
                        a_idx = j
                        break
                if a_idx is None:
                    continue
                t_ac, _, _, wa, foc_a, end_ac = items[a_idx]
                alist = hist[wa]
                k_a = alist.index(a_idx)
                if k_a < 1:
                    continue
                t_ap = items[alist[k_a - 1]][0]
                ga_curr = t_ac - t_ap
                if not (0.5 <= ga_curr <= 30.0):
                    continue
                xfut = None
                for fk in range(k_a + 1, len(alist)):
                    fidx = alist[fk]
                    if items[fidx][0] > t_bn:
                        gf = items[fidx][0] - items[alist[fk - 1]][0]
                        if 0.5 <= gf <= 30.0:
                            xfut = math.log(gf)
                        break
                recs.append(
                    (
                        dt,
                        foc_b,
                        foc_a,
                        end_ac < t_bn,
                        math.log(gb_prev),
                        math.log(ga_curr),
                        math.log(gb_next),
                        xfut,
                    )
                )

    res = json.loads(Path(args.results).read_text())
    mismatches = []

    def check_val(label: str, got, exp):
        if isinstance(exp, float):
            if abs(got - exp) > TOL:
                mismatches.append(f"{label}: got={got:.12f} exp={exp:.12f}")
        else:
            if got != exp:
                mismatches.append(f"{label}: got={got!r} exp={exp!r}")

    p_rec = lodo_recount(recs, cue_idx=5)
    for k in ("n_dates", "n_transitions", "mean_mse0", "mean_mse1", "delta_mse", "rel_mse", "pos_dates"):
        check_val(f"primary.{k}", p_rec[k], res["primary"][k])

    kept_dates = set(p_rec["dates"])
    c2_recs = [r for r in recs if r[0] in kept_dates and r[7] is not None]
    c2_c = lodo_recount(c2_recs, cue_idx=5)
    c2_f = lodo_recount(c2_recs, cue_idx=7)
    if res["c2_future_placebo"]["causal"] is not None:
        for k in ("n_dates", "n_transitions", "delta_mse", "rel_mse"):
            check_val(f"c2_causal.{k}", c2_c[k], res["c2_future_placebo"]["causal"][k])
            check_val(f"c2_future.{k}", c2_f[k], res["c2_future_placebo"]["future"][k])

    g1_rec = lodo_recount([r for r in recs if r[1] == 1 and r[2] == 0], cue_idx=5)
    if res["g1_focal_listener"] is not None:
        for k in ("n_dates", "n_transitions", "delta_mse", "rel_mse"):
            check_val(f"g1.{k}", g1_rec[k], res["g1_focal_listener"][k])

    g2_rec = lodo_recount([r for r in recs if r[3]], cue_idx=5)
    if res["g2_non_overlapping"] is not None:
        for k in ("n_dates", "n_transitions", "delta_mse", "rel_mse"):
            check_val(f"g2.{k}", g2_rec[k], res["g2_non_overlapping"][k])

    status = "CHECK PASS (0 mismatches)" if not mismatches else f"CHECK FAIL ({len(mismatches)} mismatches)"
    out_lines = [
        status,
        f"SHA-256 S19A verified: {EXPECTED_SHA_S19A}",
        f"SHA-256 DominicaCodas verified: {EXPECTED_SHA_DC}",
        f"Canonical dates: {len(canonical)} | Qualifying dates: {p_rec['n_dates']} | Transitions: {p_rec['n_transitions']}",
        f"Primary LODO MSE0={p_rec['mean_mse0']:.6f}, MSE1={p_rec['mean_mse1']:.6f}, Delta={p_rec['delta_mse']:+.6f} ({p_rec['rel_mse']*100:+.3f}%)",
    ]
    if mismatches:
        out_lines.extend(mismatches)

    out_text = "\n".join(out_lines) + "\n"
    Path(args.out).write_text(out_text)
    print(out_text, end="")
    if mismatches:
        sys.exit(1)


if __name__ == "__main__":
    main()
