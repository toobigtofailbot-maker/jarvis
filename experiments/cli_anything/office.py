"""Three costs and their SUM in a spreadsheet, exported to CSV: the CLI-Anything harness against openpyxl plus soffice.

python office.py HARNESS_BIN   (cli-anything-libreoffice from HKUDS/CLI-Anything at the revision in README.md)
Characters a model would read and write, as chars/4. The total is read back from the CSV, never from the tool's own report.
"""
import json, pathlib, subprocess, sys, tempfile, time

import openpyxl

ROWS = [("item", "cost"), ("a", 12.5), ("b", 7.25), ("c", 30.0), ("total", "=SUM(B2:B4)")]
WANT = "total,49.75"


def harness(exe, d):
    io = calls = 0

    def run(*args):
        nonlocal io, calls
        r = subprocess.run([exe, "--json", *args], cwd=d, capture_output=True, text=True, timeout=120, check=True)
        io, calls = io + len(" ".join(args)) + len(r.stdout), calls + 1

    run("document", "new", "--type", "calc", "-o", "p.json")
    for row, (name, value) in enumerate(ROWS, 1):
        run("--project", "p.json", "calc", "set-cell", f"A{row}", name, "--type", "string")
        if str(value).startswith("="):
            run("--project", "p.json", "calc", "set-cell", f"B{row}", "0", "--formula", value)
        else:
            run("--project", "p.json", "calc", "set-cell", f"B{row}", str(value), "--type", "float" if row > 1 else "string")
    run("--project", "p.json", "export", "render", "out.csv", "-p", "csv")
    skill = next(pathlib.Path(exe).resolve().parent.parent.rglob("cli_anything/libreoffice/skills/SKILL.md"))
    return {"fixed": len(skill.read_text()), "io": io, "calls": calls}


def library(d):
    source = f"import openpyxl\nb=openpyxl.Workbook()\nfor r in {ROWS!r}: b.active.append(r)\nb.save('out.xlsx')"
    command = ["soffice", "--headless", "--convert-to", "csv", "out.xlsx"]
    subprocess.run([sys.executable, "-c", source], cwd=d, check=True, timeout=60)
    r = subprocess.run(command, cwd=d, capture_output=True, text=True, timeout=120, check=True)
    return {"fixed": 0, "io": len(source) + len(" ".join(command)) + len(r.stdout), "calls": 2}


def main():
    exe = str(pathlib.Path(sys.argv[1]).absolute())
    for name, route in (("cli-anything", lambda d: harness(exe, d)), ("openpyxl+soffice", library)):
        seconds, correct = [], 0
        for _ in range(3):
            with tempfile.TemporaryDirectory() as d:
                t = time.monotonic()
                r = route(d)
                seconds.append(time.monotonic() - t)
                got = pathlib.Path(d, "out.csv").read_text().split()
                correct += WANT in got
        print(json.dumps({"route": name, "correct": f"{correct}/3", "total_row": got[-1], "calls": r["calls"],
                          "fixed_tokens_est": r["fixed"] // 4, "task_tokens_est": r["io"] // 4,
                          "median_seconds": round(sorted(seconds)[1], 2)}))


if __name__ == "__main__":
    main()
