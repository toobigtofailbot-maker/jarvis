"""Command line for HomeBank (.xhb), a personal-finance desktop app with no API, MCP server or command line of its own.

Built by following CLI-Anything's HARNESS.md by hand. HomeBank has no headless mode, so this edits its file directly and
the real application is the check (see README.md). Close HomeBank before `add`: it would overwrite the file on save.

python homebank_cli.py new FILE --account Bank --initial 100
python homebank_cli.py add FILE --account Bank --amount=-12.50 --memo Lunch --date 2027-01-01
python homebank_cli.py balance FILE
"""
import argparse, datetime, decimal, json, os, pathlib, sys, tempfile
import xml.etree.ElementTree as ET

MAX_BYTES = 50_000_000
NOT_MONEY = ("3", "4")      # status "remind" and "void": not part of a balance


def amount(text):
    try:
        v = decimal.Decimal(text)
    except decimal.InvalidOperation:
        raise ValueError(f"not an amount: {text!r}") from None
    if not v.is_finite() or v.as_tuple().exponent < -2 or abs(v) > 10**12:
        raise ValueError(f"not an amount with at most two decimals: {text!r}")
    return v


def label(text):
    if not text.isprintable() or len(text) > 200:
        raise ValueError("names and memos are one printable line of at most 200 characters")
    return text


def load(path):
    p = pathlib.Path(path)
    if p.stat().st_size > MAX_BYTES:
        raise ValueError("file too large")
    data = p.read_bytes()
    # HomeBank writes UTF-8 without a DTD; refusing one shuts out entity-expansion files.
    if b"\0" in data or b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise ValueError("not a plain HomeBank file")
    root = ET.fromstring(data)
    if root.tag != "homebank":
        raise ValueError("not a HomeBank file")
    return root


def save(root, path):
    ET.indent(root)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)), suffix=".tmp")
    try:
        if os.path.exists(path):        # a new file stays private; a rewrite must not change who can read it
            os.chmod(tmp, os.stat(path).st_mode & 0o777)
        with os.fdopen(fd, "wb") as f:
            # The application rejects ElementTree's own single-quoted XML declaration as "not a valid HomeBank file".
            f.write(b'<?xml version="1.0"?>\n' + ET.tostring(root, encoding="utf-8") + b"\n")
        os.replace(tmp, path)
    finally:
        pathlib.Path(tmp).unlink(missing_ok=True)


def account(root, name):
    found = [a for a in root.iter("account") if a.get("name") == name]
    if len(found) != 1:
        raise ValueError(f"no single account named {name!r}")
    return found[0]


def new(path, name, initial):
    if os.path.exists(path):
        raise ValueError("file exists")
    root = ET.Element("homebank", v="1.4", d="050704")
    ET.SubElement(root, "properties", title=label(name), curr="1")
    ET.SubElement(root, "cur", key="1", iso="USD", name="US Dollar", symb="$", syprf="1", dchar=".", gchar=",", frac="2", rate="0", mdate="0")
    ET.SubElement(root, "account", key="1", pos="1", type="1", curr="1", name=label(name), initial=str(amount(initial)))
    save(root, path)


def add(path, name, value, memo, date):
    root = load(path)
    # HomeBank counts days from 0001-01-01 as day 1, which is Python's ordinal.
    ET.SubElement(root, "ope", date=str(datetime.date.fromisoformat(date).toordinal()), amount=str(amount(value)),
                  account=account(root, name).get("key"), wording=label(memo))
    save(root, path)


def balances(path):
    root = load(path)
    out = {}
    for a in root.iter("account"):
        values = [o.get("amount") for o in root.iter("ope") if o.get("account") == a.get("key") and o.get("st") not in NOT_MONEY]
        # The app stores binary floating point, so round each figure back to cents.
        out[a.get("name")] = str(sum((decimal.Decimal(v or "0").quantize(decimal.Decimal("0.01")) for v in (a.get("initial"), *values)), decimal.Decimal()))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    n, t, b = sub.add_parser("new"), sub.add_parser("add"), sub.add_parser("balance")
    for s in (n, t, b):
        s.add_argument("file")
    n.add_argument("--account", required=True)
    n.add_argument("--initial", default="0")
    t.add_argument("--account", required=True)
    t.add_argument("--amount", required=True)
    t.add_argument("--memo", default="")
    t.add_argument("--date", default=datetime.date.today().isoformat())
    a = p.parse_args(argv)
    try:
        if a.cmd == "new":
            new(a.file, a.account, a.initial)
        elif a.cmd == "add":
            add(a.file, a.account, a.amount, a.memo, a.date)
        print(json.dumps(balances(a.file)))
    except (OSError, ValueError, ET.ParseError, decimal.DecimalException) as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)


if __name__ == "__main__":
    main()
