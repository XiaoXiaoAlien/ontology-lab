from argparse import ArgumentParser
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time
import traceback


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import aggregation
import export
import lifecycle
import representation


VERSION = "1.0.0"
STATUSES = ("PASS", "EXPECTED_LIMITATION", "FAIL", "BLOCKED")
UNITS = "ABCD"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def write_json(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run_unit(unit, expected, destination, manifest, manifest_sha, impl_hashes):
    oracle = read_json("fixtures/oracle.json")
    if unit == "A":
        a_inputs = read_json("fixtures/a_inputs.json")
    elif unit == "B":
        b_inputs = read_json("fixtures/b_inputs.json")
    elif unit == "C":
        as_rows = [json.loads(line) for line in (ROOT / "fixtures/as01.jsonl").read_text(encoding="utf-8").splitlines()]
        concepts = (ROOT / "fixtures/as01_concepts.csv").read_text(encoding="utf-8")
        variants = read_json("fixtures/c_variants.json")
    elif unit == "D":
        d_inputs = read_json("fixtures/d_inputs.json")
    rows = []
    started = datetime.now(timezone.utc).isoformat()
    total_start = time.perf_counter()
    for arm in expected:
        timer = time.perf_counter()
        details, lost, files = {}, {}, {}
        error = None
        try:
            if unit == "A":
                observed, details, lost = aggregation.evaluate(arm, a_inputs)
            elif unit == "B":
                observed, details, lost = lifecycle.evaluate(arm, b_inputs, oracle)
            elif unit == "C":
                observed, details, lost, files = export.evaluate(arm, as_rows, concepts, oracle["AS01"], variants)
            else:
                observed, details, lost = representation.evaluate(arm, d_inputs, oracle)
        except Exception:
            error = traceback.format_exc()
            observed = {}
        elapsed = time.perf_counter() - timer
        mismatch = {key: {"expected": arm["expect"].get(key), "observed": observed.get(key)}
                    for key in sorted(set(arm["expect"]) | set(observed))
                    if key not in arm["expect"] or key not in observed or arm["expect"][key] != observed[key]}
        verdict = "FAIL" if mismatch or error else arm["status"]
        payload = {"test_id": arm["id"], "arm": arm["arm"], "method": arm["method"],
                   "algorithm_version": VERSION, "expected": arm["expect"], "observed": observed,
                   "expected_status": arm["status"], "status": verdict, "assertion_differences": mismatch,
                   "lost_information": lost, "recoverable_information": details, "wall_seconds": elapsed,
                   "error": error}
        if files:
            folder = destination / "c" / arm["arm"]
            folder.mkdir(parents=True, exist_ok=False)
            for filename, content in files.items():
                with (folder / filename).open("w", encoding="utf-8", newline="") as output:
                    output.write(content)
            payload["stage_files"] = {f"c/{arm['arm']}/{name}": sha256(folder / name) for name in files}
        rows.append(payload)
    counts = Counter(row["status"] for row in rows)
    result = {"experiment": manifest["experiment"], "unit": unit, "started_utc": started,
              "wall_seconds": time.perf_counter() - total_start, "runtime": {
                  "python": platform.python_version(), "platform": platform.platform(), "machine": platform.machine()},
              "manifest_sha256": manifest_sha, "implementation_sha256": impl_hashes,
              "fixture_sha256": manifest["hashes"], "counts": {name: counts[name] for name in STATUSES},
              "arms": rows}
    write_json(destination / (unit.lower() + ".json"), result)
    print(unit, result["counts"])
    for row in rows:
        if row["status"] == "FAIL":
            print(row["test_id"], row["arm"], row["assertion_differences"], row["error"] or "")
    return counts["FAIL"] + counts["BLOCKED"]


def main():
    parser = ArgumentParser(description="Run the frozen EXP002 fixture arms.")
    parser.add_argument("--unit", choices=["all", *UNITS], default="all")
    parser.add_argument("--run-id", default=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    opts = parser.parse_args()
    if not opts.run_id or any(not (char.isascii() and (char.isalnum() or char in "-_")) for char in opts.run_id):
        parser.error("run ID must contain only ASCII letters, digits, hyphens and underscores")
    manifest = read_json("manifest.json")
    if any(sha256(ROOT / name) != checksum for name, checksum in manifest["hashes"].items()):
        parser.error("fixture hashes differ from the frozen manifest")
    if platform.python_version() != manifest["environment"]["python"]:
        print("Reproduction Python version differs from the recorded original environment.", file=sys.stderr)
    expected = read_json("fixtures/expected.json")
    destination = ROOT / "results" / opts.run_id
    planned = UNITS if opts.unit == "all" else opts.unit
    for unit in planned:
        if (destination / (unit.lower() + ".json")).exists():
            parser.error(f"refusing to overwrite {unit} from run {opts.run_id}")
    destination.mkdir(parents=True, exist_ok=True)
    declared_ids = {item["id"] for arms in expected.values() for item in arms}
    if declared_ids != set(manifest["fixture_ids"]) or len(declared_ids) != 9:
        parser.error("scope differs from the nine frozen fixture IDs")
    manifest_sha = sha256(ROOT / "manifest.json")
    impl_paths = sorted((ROOT / "src").glob("*.py")) + [Path(__file__).resolve()]
    impl_hashes = {path.relative_to(ROOT).as_posix(): sha256(path) for path in impl_paths}
    return min(sum(run_unit(unit, expected[unit], destination, manifest, manifest_sha, impl_hashes)
                   for unit in planned), 1)


if __name__ == "__main__":
    sys.exit(main())
