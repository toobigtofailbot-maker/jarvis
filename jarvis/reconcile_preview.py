"""Preview reconciliation using only the supplied exports."""

import argparse
import json
import re
import sys
from pathlib import Path

from jarvis.reconcile import reconcile


def reject_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def read_export(path):
    rows = json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)
    if not isinstance(rows, list):
        raise ValueError("expected a list")
    return rows


def display(value):
    # ESC and CSI allow embedded controls except CAN, SUB and ESC.
    controls = r"[\x00-\x17\x19\x1c-\x1f\x7f]*"
    escape = rf"\x1b{controls}"
    # Match terminal strings and CSI sequences before individual escape codes.
    text = re.sub(
        rf"(?:{escape}\]|\x9d)[^\x07\x1b\x9c]*(?:\x07|{escape}\\|\x9c|$)"
        rf"|(?:{escape}[PX^_]|\x90|\x98|\x9e|\x9f)[^\x1b\x9c]*(?:{escape}\\|\x9c|$)"
        rf"|(?:{escape}\[|\x9b)[\x00-\x17\x19\x1c-\x3f\x7f]*[@-~]"
        rf"|{escape}(?:[ -/]{controls})*[0-~]",
        "", value)
    return re.sub(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]+", " ", text)


def print_preview(result):
    if result["active"]:
        print("Will be true")
        for entry in result["active"]:
            print(f'{display(entry["id"])}: {display(entry["lesson"])}')
    if result["removed"]:
        print("Will be removed")
        for entry in result["removed"]:
            print(f'{display(entry["id"])}: {entry["why"]} by {display(entry["by"])}')
    if result["rejected"]:
        print("Rejected corrections")
        for entry in result["rejected"]:
            print(f'{display(entry["id"] or "null")}: {entry["reason"]}')
    print("Preview only. Nothing was changed.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True)
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--corrections", type=Path, required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        records = read_export(args.records)
        corrections = read_export(args.corrections)
        result = reconcile(args.project, records, corrections)
    except (OSError, ValueError, RecursionError):
        print("Could not read or reconcile the exports.", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result))
    else:
        sys.stdout.reconfigure(errors="replace")
        print_preview(result)
    return int(bool(result["rejected"]))


if __name__ == "__main__":
    sys.exit(main())
