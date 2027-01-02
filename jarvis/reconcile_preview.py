"""Preview reconciliation using only the supplied exports."""

import argparse
import json
import sys
from pathlib import Path

from jarvis.clean import clean
from jarvis.reconcile import reconcile


def reject_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def read_export(path):
    rows = json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)
    if not isinstance(rows, list):
        raise ValueError("expected a list")
    return rows


def print_preview(result):
    if result["active"]:
        print("Will be true")
        for entry in result["active"]:
            print(f'{clean(entry["id"])}: {clean(entry["lesson"])}')
    if result["removed"]:
        print("Will be removed")
        for entry in result["removed"]:
            print(f'{clean(entry["id"])}: {entry["why"]} by {clean(entry["by"])}')
    if result["rejected"]:
        print("Rejected corrections")
        for entry in result["rejected"]:
            print(f'{clean(entry["id"] or "null")}: {entry["reason"]}')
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
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")
        print_preview(result)
    return int(bool(result["rejected"]))


if __name__ == "__main__":
    sys.exit(main())
