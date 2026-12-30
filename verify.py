#!/usr/bin/env python3
"""Audit saved JSON and report metrics. No policy or simulator imports."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parent
repo = root
evidence = root / "evidence"
saved = evidence / "holdout-fresh"
tasks = ("jepa_arrange", "jepa_perturb", "marker_insert", "airpods_insert", "rubiks_turn")


def check(test, what):
    if not test:
        raise SystemExit("Mismatch in " + what)


def read(path):
    return json.loads(path.read_text())


def audit(directory):
    plan = read(directory / "plan.json")
    summary = read(directory / "summary.json")
    check(plan == read(saved / "plan.json"), "saved seed plan")
    check(set(plan["seeds"]) == set(summary["tasks"]) == set(tasks), "task list")
    seeds = [i for group in plan["seeds"].values() for i in group]
    check(len(set(seeds)) == len(seeds) == 2500, "distinct seeds")
    check(all(2**32 <= i < 2**53 for i in seeds), "fresh seed range")
    check(plan["word"] == summary["word"] == "JEPA", "word")
    check(summary["timestep"] == 0.002 and summary["settle_seconds"] == 0.35, "timing")
    check((summary["mujoco"], summary["numpy"]) == ("4.2.0", "2.5.5"), "versions")
    files = {
        "sim/policy.py",
        "sim/env.py",
        "sim/eval.py",
        "sim/letters.py",
        "eval/holdout.py",
        "assets/agilex_piper/piper.xml",
    }
    check(set(plan["sha256"]) == files, "fingerprinted paths")
    for name, digest in plan["sha256"].items():
        check(hashlib.sha256((repo / name).read_bytes()).hexdigest() == digest, name)
    frozen = (evidence / "frozen.sha256").read_text().split()[0]
    check(plan["sha256"]["sim/policy.py"] == summary["policy_sha256"] == frozen, "freeze")
    check((repo / "sim/policy.py").stat().st_size == summary["policy_bytes"] <= 4096, "bytes")
    result = {}
    for task in tasks:
        runs = read(directory / (task + ".json"))
        check(
            [r["seed"] for r in runs] == plan["seeds"][task] and len(runs) == 500,
            task + " seed order",
        )
        passed = sum(r["passed"] for r in runs)
        failures = Counter(r["reason"] for r in runs if not r["passed"])
        counts = dict(
            passed=passed,
            trials=len(runs),
            rate=passed / len(runs),
            warnings=failures["solver warning"],
        )
        check(counts == summary["tasks"][task], task + " aggregate")
        info = result[task] = dict(counts, failures=dict(failures))
        scored = [r for r in runs if "max_error_mm" in r]
        info["trials_with_final_error"] = len(scored)
        if not scored:
            continue
        worst = max(scored, key=lambda r: r["max_error_mm"])
        info.update(worst_final_error_mm=worst["max_error_mm"], worst_seed=worst["seed"])
        for key in (
            "clearance_mm",
            "min_grip_steps",
            "min_lift_mm",
            "dual_steps",
            "push_mm",
            "drift_mm",
            "remaining_deg",
            "degrees",
            "tilt_deg",
            "yaw_error_deg",
            "seconds",
        ):
            vals = [r[key] for r in scored if key in r]
            if vals:
                info[key] = dict(min=min(vals), max=max(vals))
        if task == "jepa_perturb":
            info["push_targets"] = dict(Counter(r.get("push_target") for r in runs))
        if task == "marker_insert":
            info["ordered_insertions"] = sum(
                r["insertion_steps"][0] < r["insertion_steps"][1]
                for r in runs
                if "insertion_steps" in r
            )
    return result


if __name__ == "__main__":
    data = audit(Path(sys.argv[1]) if len(sys.argv) > 1 else saved)
    print("Verified 2,500 unique seeds, six file hashes and all task counts.")
    print(f"{'Task':<18} {'Passed':>9} {'Warnings':>9} {'Worst mm':>10}")
    for name, row in data.items():
        print(
            f"{name:<18} {row['passed']:5}/500 {row['warnings']:9} {row.get('worst_final_error_mm', float('nan')):10.3f}"
        )
