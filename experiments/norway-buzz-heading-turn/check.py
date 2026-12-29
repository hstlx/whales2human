#!/usr/bin/env python3
"""Independent pure-stdlib verifier for experiments/norway-buzz-heading-turn.

Uses ZERO NumPy and ZERO shared code with score.py. Re-parses both gzipped CSVs,
solves OLS normal equations via Gaussian elimination with partial pivoting, and
verifies exact numerical parity (< 1e-9) against results.json.
"""
import bisect
import csv
import gzip
import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime, timezone

H_PATH = "experiments/tagged-course/norway/headings.csv.gz"
B_PATH = "experiments/dc-blackfish-audit/extract/s2648r_audit_rc_buzz.csv.gz"
RES_PATH = "experiments/norway-buzz-heading-turn/results.json"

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


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(65536)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def ang_abs(a, b):
    d = ((a - b + 180.0) % 360.0) - 180.0
    return abs(d)


def solve_ols(rows_x, ys):
    p = len(rows_x[0])
    a = [[0.0] * (p + 1) for _ in range(p)]
    for x, y in zip(rows_x, ys):
        for i in range(p):
            xi = x[i]
            a[i][p] += xi * y
            for j in range(i, p):
                a[i][j] += xi * x[j]
    for i in range(p):
        for j in range(i):
            a[i][j] = a[j][i]
    # Gaussian elimination with partial pivoting
    for col in range(p):
        piv = max(range(col, p), key=lambda r: abs(a[r][col]))
        a[col], a[piv] = a[piv], a[col]
        pv = a[col][col]
        for j in range(col, p + 1):
            a[col][j] /= pv
        for r in range(p):
            if r != col:
                f = a[r][col]
                for j in range(col, p + 1):
                    a[r][j] -= f * a[col][j]
    return [a[i][p] for i in range(p)]


def mse_pred(rows_x, ys, beta):
    tot = 0.0
    for x, y in zip(rows_x, ys):
        pred = sum(xi * bi for xi, bi in zip(x, beta))
        err = y - pred
        tot += err * err
    return tot / len(ys)


def main():
    with open(RES_PATH, "r", encoding="utf-8") as f:
        ref = json.load(f)

    assert sha256_file(H_PATH) == ref["inputs"]["headings_csv_gz_sha256"], "headings SHA mismatch"
    assert sha256_file(B_PATH) == ref["inputs"]["rc_buzz_csv_gz_sha256"], "rc_buzz SHA mismatch"

    hdg = defaultdict(list)
    with gzip.open(H_PATH, "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ts = datetime.fromisoformat(row["start_utc"]).replace(tzinfo=timezone.utc).timestamp()
            h = float(row["heading_deg"]) if row["heading_deg"] else None
            p = float(row["pitch_deg"]) if row["pitch_deg"] else None
            d = float(row["least_depth_m"]) if row["least_depth_m"] else None
            hdg[row["tag"]].append((ts, row["sonar"] == "no", h, p, d))
    for t in hdg:
        hdg[t].sort(key=lambda z: z[0])

    buzz = defaultdict(list)
    rc = defaultdict(list)
    with gzip.open(B_PATH, "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            st = float(row["GMTtime"])
            dur = float(row["duration"])
            if row["label"] == "BUZZ":
                buzz[row["ind"]].append(st)
            elif row["label"] == "RC":
                rc[row["ind"]].append((st, st + dur))
    for t in buzz:
        buzz[t].sort()
    for t in rc:
        rc[t].sort()

    def has_b(tag, t0, t1):
        arr = buzz[tag]
        i = bisect.bisect_left(arr, t0)
        return 1.0 if (i < len(arr) and arr[i] < t1) else 0.0

    def has_r(tag, t0, t1):
        arr = rc[tag]
        # Binary search for first start >= t1
        lo, hi = 0, len(arr)
        while lo < hi:
            mid = (lo + hi) // 2
            if arr[mid][0] < t1:
                lo = mid + 1
            else:
                hi = mid
        for k in range(lo - 1, -1, -1):
            if arr[k][1] > t0:
                return 1.0
            if t0 - arr[k][0] > 7200.0:
                break
        return 0.0

    def extract(pairs):
        by_day = defaultdict(lambda: ([], [], [], [], [], []))
        for day, c, l in pairs:
            rows = hdg[l]
            c_all = buzz[c] + [s for s, _ in rc[c]]
            c_min, c_max = min(c_all), max(c_all)
            cut = max(rows[0][0], c_min) + 1800.0
            X0s, Ys, ab, ar, abf, arf = by_day[day]
            for i in range(1, len(rows) - 1):
                r0, r1, r2 = rows[i - 1], rows[i], rows[i + 1]
                if r1[0] < cut or r1[0] + 60.0 > c_max:
                    continue
                if abs((r1[0] - r0[0]) - 60.0) > 1.0 or abs((r2[0] - r1[0]) - 60.0) > 1.0:
                    continue
                if not (r0[1] and r1[1] and r2[1]):
                    continue
                if None in (r0[2], r1[2], r2[2], r1[3], r2[3], r0[4], r1[4]):
                    continue
                if abs(r1[3]) > 60.0 or abs(r2[3]) > 60.0:
                    continue
                t0, t1 = r1[0], r1[0] + 60.0
                X0s.append([1.0, ang_abs(r1[2], r0[2]), has_b(l, t0, t1), has_r(l, t0, t1),
                            r1[4], r1[4] - r0[4], abs(r1[3])])
                Ys.append(ang_abs(r2[2], r1[2]))
                ab.append(has_b(c, t0, t1))
                ar.append(has_r(c, t0, t1))
                abf.append(has_b(c, t0 + 120.0, t1 + 120.0))
                arf.append(has_r(c, t0 + 120.0, t1 + 120.0))
        return by_day

    prim_d = extract(PRIMARY_PAIRS)
    ctrl_d = extract(CONTROL_PAIRS)

    def lodo_check(by_day, days, cue_idx):
        dmses = []
        per_day = {}
        for hold in days:
            tr_x0, tr_x1, tr_y = [], [], []
            te_x0, te_x1, te_y = [], [], []
            for d in days:
                X0s, Ys, ab, ar, abf, arf = by_day[d]
                cs = [ab, ar, abf, arf][cue_idx]
                for x, y, c in zip(X0s, Ys, cs):
                    if d == hold:
                        te_x0.append(x); te_x1.append(x + [c]); te_y.append(y)
                    else:
                        tr_x0.append(x); tr_x1.append(x + [c]); tr_y.append(y)
            b0 = solve_ols(tr_x0, tr_y)
            b1 = solve_ols(tr_x1, tr_y)
            m0 = mse_pred(te_x0, te_y, b0)
            m1 = mse_pred(te_x1, te_y, b1)
            bw = solve_ols(te_x1, te_y)[-1]
            dmses.append(m0 - m1)
            per_day[hold] = (len(te_y), int(sum(x[-1] for x in te_x1)), m0, m1, m0 - m1, bw)
        return sum(dmses) / len(dmses), per_day

    max_diff = 0.0
    checks = 0
    for arm_name, idx, fut_idx in [("arm_primary_A_buzz", 0, 2), ("arm_secondary_A_rc_active", 1, 3)]:
        ref_arm = ref[arm_name]
        # Primary 5 days
        md, pd = lodo_check(prim_d, sorted(prim_d.keys()), idx)
        max_diff = max(max_diff, abs(md - ref_arm["primary"]["mean_dmse"]))
        checks += 1
        for d, (n, nc, m0, m1, dm, bw) in pd.items():
            rp = ref_arm["primary"]["per_day"][d]
            assert n == rp["n"] and nc == rp["n_cue"], f"Count mismatch {arm_name} {d}"
            max_diff = max(max_diff, abs(m0 - rp["mse0"]), abs(m1 - rp["mse1"]),
                           abs(dm - rp["dmse"]), abs(bw - rp["within_beta"]))
            checks += 4
        # Future placebo
        mdf, _ = lodo_check(prim_d, sorted(prim_d.keys()), fut_idx)
        max_diff = max(max_diff, abs(mdf - ref_arm["future_placebo"]["mean_dmse"]))
        checks += 1
        # usable=='yes' 3 days
        mdu, _ = lodo_check(prim_d, ["2019-08-29", "2019-09-12", "2019-09-16"], idx)
        max_diff = max(max_diff, abs(mdu - ref_arm["usable_yes_3days"]["mean_dmse"]))
        checks += 1
        # drop dominant 2005-07-18
        mdd, _ = lodo_check(prim_d, ["2017-07-01", "2019-08-29", "2019-09-12", "2019-09-16"], idx)
        max_diff = max(max_diff, abs(mdd - ref_arm["drop_dominant_2005"]["mean_dmse"]))
        checks += 1
        # distant control
        mdc, _ = lodo_check(ctrl_d, sorted(ctrl_d.keys()), idx)
        max_diff = max(max_diff, abs(mdc - ref_arm["distant_control"]["mean_dmse"]))
        checks += 1

    print(f"INDEPENDENT CHECK PASS: {checks} scalar comparisons verified, max_abs_diff = {max_diff:.3e}")
    assert max_diff < 1e-9, f"Parity failed: {max_diff}"


if __name__ == "__main__":
    main()
