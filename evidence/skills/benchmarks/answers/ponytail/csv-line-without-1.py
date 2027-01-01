import csv


def split_line(line):
    """Split a CSV record into fields, raising ValueError for malformed quotes."""
    try:
        return next(csv.reader([line], strict=True))
    except csv.Error as exc:
        raise ValueError(str(exc)) from exc
