"""Compare two Unity duration captures. Python 3.8+ standard library."""

import argparse
import json
import math
from pathlib import Path
import statistics
import sys


ENV_FIELDS = ("platform", "device", "os", "gpu", "graphics_api", "unity", "build",
              "quality", "resolution", "vsync", "target_fps", "time_scale")
SETUP_FIELDS = ("scene", "scenario", "workload", "workload_config")


def unique_keys(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError("duplicate JSON key: " + key)
        data[key] = value
    return data


def read_capture(path):
    doc = json.loads(path.read_bytes().decode("utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(doc, dict) or type(doc.get("schema")) is not int or doc["schema"] != 1:
        raise ValueError("expected a Unity performance capture with schema 1")
    for field in ("run_id",) + SETUP_FIELDS:
        if not isinstance(doc.get(field), str) or not doc[field].strip():
            raise ValueError("missing or invalid " + field)
    env = doc.get("environment")
    if not isinstance(env, dict):
        raise ValueError("missing environment")
    for field in set(ENV_FIELDS).union(env):
        if not isinstance(env.get(field), str) or not env[field].strip():
            raise ValueError("missing or invalid environment." + field)
    for field, minimum in (("warmup", 1), ("sample_count", 20)):
        if type(doc.get(field)) is not int or not minimum <= doc[field] <= 100000:
            raise ValueError("{} must be an integer from {} to 100000".format(field, minimum))
    metrics = {}
    if not isinstance(doc.get("metrics"), list) or not doc["metrics"]:
        raise ValueError("metrics must be a non-empty array")
    for entry in doc["metrics"]:
        if not isinstance(entry, dict):
            raise ValueError("invalid metric record")
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip() or name in metrics:
            raise ValueError("invalid or duplicate metric name")
        if entry.get("unit") != "ms":
            raise ValueError(name + ": expected duration samples in ms")
        values = entry.get("samples")
        if not isinstance(values, list) or len(values) != doc["sample_count"]:
            raise ValueError(name + ": incomplete samples")
        if any(type(n) not in (float, int) or not math.isfinite(n) or n <= 0 for n in values):
            raise ValueError(name + ": samples must be positive finite numbers")
        metrics[name] = values
    return doc, metrics


def stats(values):
    ordered = sorted(values)
    return (statistics.median(ordered), ordered[math.ceil(.95 * len(ordered)) - 1],
            statistics.stdev(values) / statistics.mean(values) * 100)


def compare(baseline, candidate, regression, noise):
    before, old_metrics = read_capture(baseline)
    after, new_metrics = read_capture(candidate)
    if before["run_id"] == after["run_id"]:
        raise ValueError("same run_id: acquire two independent captures")
    for field in SETUP_FIELDS + ("warmup", "sample_count"):
        if before[field] != after[field]:
            raise ValueError("incomparable " + field)
    for field in sorted(set(before["environment"]) | set(after["environment"])):
        if before["environment"].get(field) != after["environment"].get(field):
            raise ValueError("incomparable environment." + field)
    if old_metrics.keys() != new_metrics.keys():
        raise ValueError("incomparable metric names")

    print("metric | baseline median/p95 ms | candidate median/p95 ms | "
          "delta median/p95 | RSD baseline/candidate | verdict")
    verdicts = set()
    for name in sorted(old_metrics):
        b_med, b_p95, b_rsd = stats(old_metrics[name])
        c_med, c_p95, c_rsd = stats(new_metrics[name])
        deltas = ((c_med - b_med) / b_med * 100, (c_p95 - b_p95) / b_p95 * 100)
        if not all(math.isfinite(x) for x in (b_med, b_p95, b_rsd, c_med, c_p95, c_rsd, *deltas)):
            raise ValueError(name + ": non-finite comparison")
        worst_delta = max(deltas)
        if max(b_rsd, c_rsd) >= noise:
            verdict = "NOISE"
        elif worst_delta > regression and not math.isclose(worst_delta, regression, rel_tol=1e-12, abs_tol=1e-12):
            verdict = "FAIL"
        else:
            verdict = "PASS"
        verdicts.add(verdict)
        print("{} | {:.4f}/{:.4f} | {:.4f}/{:.4f} | {:+.2f}%/{:+.2f}% | "
              "{:.2f}%/{:.2f}% | {}".format(name, b_med, b_p95, c_med, c_p95,
                                             *deltas, b_rsd, c_rsd, verdict))
    if "FAIL" in verdicts:
        return 1
    return 2 if "NOISE" in verdicts else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    command = commands.add_parser("compare", help="compare a baseline and an independent candidate")
    command.add_argument("--baseline", required=True, type=Path)
    command.add_argument("--candidate", required=True, type=Path)
    command.add_argument("--max-regression-pct", type=float, default=10.0)
    command.add_argument("--max-noise-pct", type=float, default=15.0)
    args = parser.parse_args()
    try:
        if not math.isfinite(args.max_regression_pct) or args.max_regression_pct < 0:
            raise ValueError("--max-regression-pct must be finite and >= 0")
        if not math.isfinite(args.max_noise_pct) or args.max_noise_pct <= 0:
            raise ValueError("--max-noise-pct must be finite and > 0")
        return compare(args.baseline, args.candidate, args.max_regression_pct, args.max_noise_pct)
    except (OSError, ValueError, OverflowError, RecursionError) as error:
        print("INVALID: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
