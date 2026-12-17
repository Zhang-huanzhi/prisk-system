"""Export short, display-only diffs from the existing rule benchmark fixtures."""
import argparse
import difflib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from prisk.domain.rules.catalog import RULE_ID_SET
from prisk.evaluation.golden_benchmark import build_golden_cases

OUTPUT = ROOT / "frontend/src/lib/rule-examples.json"


def excerpt(case):
    files = []
    for path in sorted(case.base_files.keys() | case.head_files.keys()):
        before = case.base_files.get(path, "").splitlines()
        after = case.head_files.get(path, "").splitlines()
        # Keep a little context where the method or decorator identifies the change.
        context = int(case.kind == "negative" and case.rule_id in {
            "api.drf_viewset_action_changed", "auth.drf_permission_decorator_removed",
        })
        diff = difflib.unified_diff(before, after, n=context, lineterm="")
        lines = [line for line in list(diff)[2:] if not line.startswith("@@") and line[1:].strip()]
        if not lines:
            continue
        indent = min(len(line[1:]) - len(line[1:].lstrip()) for line in lines)
        files.append({"path": path, "lines": [line[0] + line[indent + 1:] for line in lines]})
    if not files:
        raise ValueError(f"Empty example for {case.case_id}")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    examples = {}
    for case in build_golden_cases():
        if case.kind not in ("positive", "negative"):
            continue
        key = "hit" if case.kind == "positive" else "miss"
        pair = examples.setdefault(case.rule_id, {})
        if key in pair:
            continue
        if case.expected_state != ("Hit" if key == "hit" else "NotFound"):
            raise ValueError(f"Unexpected state for {case.case_id}")
        pair[key] = excerpt(case)
    if examples.keys() != RULE_ID_SET:
        raise ValueError(f"Rule coverage mismatch: {examples.keys() ^ RULE_ID_SET}")
    for rule_id, pair in examples.items():
        if pair.keys() != {"hit", "miss"}:
            raise ValueError(f"Incomplete examples for {rule_id}")
    data = json.dumps(examples, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != data:
            sys.exit("Examples changed. Run frontend/scripts/export_rule_examples.py")
    else:
        OUTPUT.write_text(data, encoding="utf-8", newline="\n")
    print(f"Rule example pairs: {len(examples)}")


if __name__ == "__main__":
    main()
