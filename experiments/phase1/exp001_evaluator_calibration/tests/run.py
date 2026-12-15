"""Offline assertions and archival runner for the nine frozen EXP001 fixtures."""

import argparse
import hashlib
import json
import math
import platform
import re
import sys
import time
import traceback
from collections import Counter
from datetime import datetime, timezone
from importlib import import_module
from itertools import combinations, permutations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

MODULES = {"A": "graph", "B": "relations", "C": "evidence"}
STATUSES = ("PASS", "FAIL", "EXPECTED_LIMITATION", "BLOCKED", "NOT_APPLICABLE", "NOT_RUN")


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def verify_frozen_files(manifest):
    for path, expected in manifest["input_hashes"].items():
        if digest(path) != expected:
            raise ValueError(f"Frozen fixture changed: {path}")


def assert_expected(expected, actual, tolerance, path="observed"):
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            raise AssertionError(f"{path}: expected object, observed {actual!r}")
        for key, value in expected.items():
            if key not in actual:
                raise AssertionError(f"{path}.{key}: missing")
            assert_expected(value, actual[key], tolerance, f"{path}.{key}")
    elif isinstance(expected, list):
        if not isinstance(actual, (list, tuple)) or len(expected) != len(actual):
            raise AssertionError(f"{path}: expected {expected!r}, observed {actual!r}")
        for index, (wanted, seen) in enumerate(zip(expected, actual)):
            assert_expected(wanted, seen, tolerance, f"{path}[{index}]")
    else:
        if type(expected) in (int, float) and type(actual) in (int, float):
            equal = math.isclose(expected, actual, abs_tol=tolerance, rel_tol=0)
        else:
            equal = type(expected) is type(actual) and expected == actual
        if not equal:
            raise AssertionError(f"{path}: expected {expected!r}, observed {actual!r}")


def exhaustive_reference(matrices, tolerance):
    """Enumerate injections, independent of the DP solver and its tie policy."""
    pred_count, ref_count = matrices["shape"]
    matrix = matrices["weights"]
    length = min(pred_count, ref_count)
    ranked = [
        (math.fsum(matrix[i][j] for i, j in assignment), assignment)
        for left in combinations(range(pred_count), length)
        for right in permutations(range(ref_count), length)
        for assignment in [tuple(zip(left, right))]
    ]
    optimum = max(score for score, _ in ranked)
    optimal = [
        assignment for score, assignment in ranked
        if math.isclose(score, optimum, rel_tol=0, abs_tol=tolerance)
    ]
    return {
        "score": optimum,
        "enumerated_count": len(ranked),
        "optimal_count": len(optimal),
        "optimal_assignments": optimal,
    }


def attach_reference(observed, tolerance):
    oracle = exhaustive_reference(observed["matrices"], tolerance)
    for regime in ("PAPER_SPEC", "SNAPSHOT_BEHAVIOR"):
        score = observed["versions"][regime]["continuous"]
        selected = tuple(tuple(match["indices"]) for match in score["assignment"])
        assert_expected(oracle["score"], score["score"], tolerance, regime + ".continuous.score")
        if selected not in oracle["optimal_assignments"]:
            raise AssertionError(f"{regime}: assignment {selected!r} is not optimal")
    observed["assignment_oracle"] = oracle


def one_annotation(rows, **key):
    matches = [row for row in rows if all(row[field] == value for field, value in key.items())]
    if len(matches) > 1:
        raise ValueError(f"Duplicate offline oracle annotation: {key}")
    return matches[0] if matches else None


def evidence_calibration(module, inputs, arm, oracle):
    """Apply source and domain labels only after the evidence pointer probe."""
    pointer = arm["pointer"]
    location = module.inspect_pointer(inputs["documents"], pointer)
    claim = arm["claim"]
    source = None
    if location["location_accuracy"]:
        source = one_annotation(oracle["annotations"], claim=claim, locator=pointer)
    domain = one_annotation(oracle["domain_annotations"], claim=claim, scenario=arm["domain_scenario"])
    source_verdict = source["verdict"] if source else "INSUFFICIENT_EVIDENCE"
    if source_verdict not in oracle["allowed_source_verdicts"]:
        raise ValueError(f"Unrecognized source verdict: {source_verdict}")
    domain_verdict = domain["verdict"] if domain else "UNASSESSED"
    if source_verdict == "CONTRADICTED":
        decision = "WITHHOLD_CONTRADICTED"
    elif source_verdict != "SUPPORTED":
        decision = "UNCONFIRMED"
    elif domain_verdict == "INVALID":
        decision = "WITHHOLD_DOMAIN_CONFLICT"
    else:
        decision = "ACCEPT_SOURCE_CLAIM"
    return {
        **location,
        "claim_id": arm["claim_id"],
        "claim": claim,
        "evidence_pointer": pointer,
        "source_verdict": source_verdict,
        "source_annotation": source,
        "domain_verdict": domain_verdict,
        "domain_annotation": domain,
        "closed_gold_match": claim in inputs["closed_gold"][arm["gold"]],
        "offline_acceptance_decision": decision,
        "semantic_validation_method": "FROZEN_OFFLINE_ORACLE",
    }


def run_unit(unit, manifest, output):
    file = output / (unit.lower() + ".json")
    module = import_module("src." + MODULES[unit])
    input_stem = {"A": "a_graph", "B": "b_relation", "C": "c_evidence"}[unit]
    inputs = read_json(f"fixtures/{input_stem}_inputs.json")
    expected_rows = read_json(f"fixtures/{unit.lower()}_expected.json")
    expected = {row["arm"]: row for row in expected_rows}
    oracle = read_json("fixtures/c_evidence_oracle.json") if unit == "C" else None
    tolerance = manifest["tolerance"]
    frozen_scope = manifest["units"][unit]
    arms = inputs["arms"]
    if (len(arms) != frozen_scope["arms"] or len(expected) != len(expected_rows)
            or len(arms) != len(expected) or {arm["arm"] for arm in arms} != set(expected)
            or {arm["id"] for arm in arms} != set(frozen_scope["ids"])):
        raise ValueError(f"Fixture IDs/arms do not match frozen scope for {unit}")

    started_at = datetime.now(timezone.utc).isoformat()
    started = time.perf_counter()
    rows = []
    for arm in arms:
        arm_started = time.perf_counter()
        wanted = expected[arm["arm"]]
        record = {
            "test_id": arm["id"],
            "arm": arm["arm"],
            "algorithm_versions": manifest["algorithm_versions"][unit],
            "input": arm,
            "expected_status": wanted["expected_status"],
            "expected": wanted["observed"],
            "error_or_limitation": wanted["reason"],
        }
        try:
            if unit == "A":
                record["observed"] = module.evaluate(inputs, arm, tolerance)
                attach_reference(record["observed"], tolerance)
            elif unit == "B":
                record["observed"] = module.evaluate(inputs, arm)
            else:
                record["observed"] = evidence_calibration(module, inputs, arm, oracle)
            assert_expected(record["expected"], record["observed"], tolerance)
        except Exception:
            record["status"] = "FAIL"
            record["assertions_passed"] = False
            record["traceback"] = traceback.format_exc()
        else:
            record["status"] = record["expected_status"]
            record["assertions_passed"] = True
        record["wall_seconds"] = time.perf_counter() - arm_started
        rows.append(record)

    tally = Counter(record["status"] for record in rows)
    result = {
        "experiment": manifest["experiment"],
        "unit": unit,
        "started_utc": started_at,
        "wall_seconds": time.perf_counter() - started,
        "runtime": {
            "python": platform.python_version(), "implementation": platform.python_implementation(),
            "platform": platform.platform(), "machine": platform.machine(), "executable": sys.executable,
        },
        "fixture_manifest_sha256": digest("manifest.json"),
        "implementation_sha256": {
            path.relative_to(ROOT).as_posix(): digest(path.relative_to(ROOT))
            for path in [*sorted((ROOT / "src").glob("*.py")), Path(__file__).resolve()]
        },
        "tolerance": tolerance,
        "counts": {status: tally[status] for status in STATUSES},
        "arms": rows,
    }
    with file.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, ensure_ascii=False, allow_nan=False)
        out.write("\n")
    print(f"{unit}: {len(rows)} arms, {dict(tally)}, {result['wall_seconds']:.6f}s -> {file.relative_to(ROOT)}")
    for row in rows:
        if not row["assertions_passed"]:
            print(f"{row['test_id']}/{row['arm']}: {row['traceback'].splitlines()[-1]}")
    return not (tally["FAIL"] or tally["BLOCKED"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unit", choices=["all", *MODULES], default="all")
    parser.add_argument("--run-id", default=None, help="Use a new ID to avoid overwriting an archived run")
    args = parser.parse_args()
    run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", run_id):
        parser.error("--run-id must be a simple directory name")

    manifest = read_json("manifest.json")
    verify_frozen_files(manifest)
    units = list(MODULES) if args.unit == "all" else [args.unit]
    output = ROOT / "results" / run_id
    if any((output / (unit.lower() + ".json")).exists() for unit in units):
        parser.error("A requested result already exists. Choose a new --run-id.")
    output.mkdir(parents=True, exist_ok=True)
    completed = [run_unit(unit, manifest, output) for unit in units]
    return 0 if all(completed) else 1


if __name__ == "__main__":
    raise SystemExit(main())
