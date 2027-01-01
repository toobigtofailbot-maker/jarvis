import csv


def split_line(line: str) -> list[str]:
    """Split one CSV record, raising ValueError on malformed quoting.

    >>> split_line('a,"b,c","d""e"')
    ['a', 'b,c', 'd"e']
    """
    try:
        return next(csv.reader([line], strict=True))
    except csv.Error as exc:
        raise ValueError(str(exc)) from exc
