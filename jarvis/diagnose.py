"""Diagnose objectives from a local JSON snapshot."""
import argparse
import json
from pathlib import Path
import sys

from .diagnostics import diagnose


def render(objectives, unreadable):
    lines = []
    for objective in objectives:
        steps = objective["steps"]
        lines.append(
            f'{objective["cause"]}: {objective["title"]} '
            f'({steps["done"]}/{steps["total"]} steps, {objective["attempts"]} attempts)'
        )
        if objective["detail"]:
            lines.append(f'  {objective["detail"]}')
    if unreadable:
        lines.append(f"{unreadable} unreadable tasks were skipped")
    return "\n".join(lines) or "Nothing is stuck."


def _reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, metavar="FILE")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        snapshot = json.loads(args.file.read_text(encoding="utf-8"), parse_constant=_reject_constant)
        result = diagnose(snapshot)
    except (OSError, ValueError, RecursionError, AttributeError, TypeError, KeyError):
        print("Could not read a valid JSON snapshot.", file=sys.stderr)
        return 2

    stuck = [obj for obj in result["objectives"] if obj["cause"] != "accepted"]
    if args.json:
        print(json.dumps(result))
    else:
        output = render(stuck, result["unreadable"])
        try:
            print(output)
        except UnicodeEncodeError:
            encoding = sys.stdout.encoding
            print(output.encode(encoding, errors="backslashreplace").decode(encoding))
    return int(bool(stuck))


if __name__ == "__main__":
    sys.exit(main())
