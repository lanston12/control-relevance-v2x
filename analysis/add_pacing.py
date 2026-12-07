"""Report paired contrasts from archived run-level records. No simulator is invoked."""
import argparse
import csv
import hashlib
import json
import math
from itertools import product
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import t

ROOT = Path(__file__).resolve().parents[1]
SEEDS = tuple(range(12701, 12705))
GROUPS = ("credit1", "credit3")
METHODS = ("hot", "paced", "periodic", "sub", "subcold")
UNITS = {"actual_rescue": "ticks/run", "bytes": "IP B/s/link",
         "rb": "RB-symbols/s", "gap_rmse": "m", "backup_pct": "percentage points",
         "floor_min": "m"}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def checked_index(rows, key, expected):
    result = {}
    for row in rows:
        k = key(row)
        if k in result:
            raise ValueError(f"Duplicate key: {k}")
        result[k] = row
    if set(result) != set(expected):
        raise ValueError("Missing or unexpected pairing keys")
    return result


def interval(values):
    if not all(math.isfinite(x) for x in values):
        raise ValueError("Nonfinite paired value")
    center = mean(values)
    n = len(values)
    se = stdev(values) / math.sqrt(n)
    half = float(t.ppf(0.975, n - 1)) * se
    # An identically zero contrast has a point interval and no defined t statistic.
    p = float(2 * t.sf(abs(center) / se, n - 1)) if se else None
    return dict(n=n, mean=center, halfwidth=half, lower=center-half, upper=center+half,
                p_t_two_sided_unadjusted=p)


def load_native(path):
    rows = read_csv(path)
    index = checked_index(rows, lambda r: (r["group"], r["scene"], r["method"], int(r["seed"])),
                          product(GROUPS, ("missing", "ordinary"), METHODS, SEEDS))
    for row in rows:
        if (int(row["period"]), int(row["n"]), int(row["K"]), int(row["correction"])) != (15, 8, 750, 1):
            raise ValueError("Unexpected run design")
        attempted = 88 * int(row["state_sends"]) + 54 * int(row["advice"])
        if (int(row["ticks"]) != 5250 or attempted != int(row["actual_service_IP"]) or
            not math.isclose(attempted / (7 * 75), float(row["bytes"]), abs_tol=1e-10) or
            float(row["prefix_slack_bytes"]) < 0 or float(row["bytes"]) > 70):
            raise ValueError(f"Run accounting mismatch: {row['replayed']}")
    safety_fields = ("r_viol", "p_viol", "ordering", "stage_viol", "branch_viol")
    safety = dict(runs=len(rows), follower_ticks=sum(int(r["ticks"]) for r in rows),
                  approved_branches=sum(int(r["branches"]) for r in rows),
                  min_continuous_gap_m=min(float(r["floor_min"]) for r in rows),
                  min_emergency_branch_clearance_m=min(float(r["branch_min"]) for r in rows),
                  min_prefix_slack_bytes=min(float(r["prefix_slack_bytes"]) for r in rows),
                  ordinary_radar_strict=sum(int(r["actual_rescue"]) for r in rows if r["scene"]=="ordinary"),
                  violation_counts={k: sum(int(r[k]) for r in rows) for k in safety_fields})
    return index, safety


def summarize(index):
    estimates, pairs, loads = [], [], []
    for group in GROUPS:
        hot = [index[group, "missing", "hot", s] for s in SEEDS]
        paced = [index[group, "missing", "paced", s] for s in SEEDS]
        for metric, unit in UNITS.items():
            deltas = []
            for seed, a, b in zip(SEEDS, hot, paced):
                av, bv = float(a[metric]), float(b[metric])
                delta = av - bv
                deltas.append(delta)
                pairs.append(dict(group=group, scene="missing", seed=seed, metric=metric,
                                  unit=unit, hot=av, paced=bv, hot_minus_paced=delta))
            estimates.append(dict(group=group, scene="missing", arm="hot_ADD", comparator="paced",
                                  metric=metric, **interval(deltas),
                                  **{f"delta_seed_{s}": x for s,x in zip(SEEDS, deltas)}))
        ca, cb = [sum(int(r["actual_rescue"]) for r in arm) for arm in (hot, paced)]
        ba, bb = [mean(float(r["bytes"]) for r in arm) for arm in (hot, paced)]
        loads.append(dict(group=group, n_seed_pairs=len(SEEDS), hot_strict=ca, paced_strict=cb,
                          relative_strict_increase_pct=100*(ca-cb)/cb, hot_IP_B_s_link=ba,
                          paced_IP_B_s_link=bb, relative_traffic_reduction_pct=100*(bb-ba)/bb))
    return estimates, pairs, loads


def independent_check(estimates, reference):
    fields = ("n", "mean", "halfwidth", "lower", "upper", "p_t_two_sided_unadjusted",
              *(f"delta_seed_{s}" for s in SEEDS))
    def key(row):
        return tuple(row[k] for k in ("group", "scene", "arm", "comparator", "metric"))
    expected = checked_index(read_csv(reference), key, map(key, estimates))
    max_abs = {f: 0.0 for f in fields}
    for row in estimates:
        ref = expected[key(row)]
        for field in fields:
            x, y = float(row[field]), float(ref[field])
            if not math.isclose(x, y, abs_tol=2e-10, rel_tol=1e-9):
                raise ValueError(f"Independent mismatch: {key(row)}, {field}, {x}, {y}")
            max_abs[field] = max(max_abs[field], abs(x-y))
    return dict(rows=len(estimates), scalar_comparisons=len(estimates)*len(fields),
                max_absolute_discrepancy_by_field=max_abs)


def ordinary_check(path):
    rows = [r for r in read_csv(path) if (r["group"], r["scene"]) == ("test", "ordinary")
            and (r["method"], int(r["period"])) in (("hot",15), ("age",15), ("periodic",20))]
    seeds = tuple(range(12101,12109))
    arms = ("hot", "age", "periodic")
    by_seed = checked_index(rows, lambda r: (r["method"], int(r["seed"])), product(arms, seeds))
    ip = {arm: mean(float(by_seed[arm,s]["bytes"]) for s in seeds) for arm in arms}
    rb = {arm: mean(float(by_seed[arm,s]["rb"]) for s in seeds) for arm in arms}
    rescues = {arm: sum(int(by_seed[arm,s]["actual_rescue"]) for s in seeds) for arm in arms}
    deltas = [float(by_seed["hot",s]["bytes"])-float(by_seed["age",s]["bytes"]) for s in seeds]
    return dict(seeds=seeds, IP_B_s_link=ip, RB_symbols_s=rb, strict_totals=rescues,
                traffic_reduction_vs_age_pct=100*(ip["age"]-ip["hot"])/ip["age"],
                hot_minus_age_ip=interval(deltas))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native", type=Path, default=ROOT/"evidence/native80.csv")
    p.add_argument("--reference", type=Path, default=ROOT/"comparison/author_independent_contrasts.csv")
    p.add_argument("--ordinary", type=Path)
    p.add_argument("--out", type=Path, default=ROOT/"evidence")
    args = p.parse_args()
    ordinary = args.ordinary or ROOT/"comparison/native_ordinary_source.csv"
    if args.ordinary is None and not ordinary.exists():
        ordinary = ROOT.parent/"ArchivedCommunication/native_ordinary_source.csv"
    index, safety = load_native(args.native)
    estimates, pairs, loads = summarize(index)
    comparison = independent_check(estimates, args.reference)
    age = ordinary_check(ordinary)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out/"add_vs_pacing_contrasts.csv", estimates)
    write_csv(args.out/"add_vs_pacing_seed_pairs.csv", pairs)
    write_csv(args.out/"add_vs_pacing_loads.csv", loads)
    audit = dict(design="Exploratory paired run-seed contrasts, unadjusted two-sided 95% t intervals",
                 seeds=SEEDS, groups=GROUPS, scene="missing", common_cap_IP_B_s_link=70,
                 inputs_sha256={f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                                for f in (args.native, args.reference, ordinary)},
                 independent_check=comparison, native80_safety=safety, ordinary_radar_30s=age)
    (args.out/"add_pacing_audit.json").write_text(json.dumps(audit, indent=2)+"\n", encoding="utf-8")
    print(f"Checked {len(estimates)} contrasts ({comparison['scalar_comparisons']} values).")
    for row in loads:
        print(row)
    print("Separate 30-s age comparison, traffic reduction (%):",age["traffic_reduction_vs_age_pct"])
    print("80-run safety coverage:",safety)


if __name__ == "__main__":
    main()
