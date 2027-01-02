"""The one place that makes untrusted text safe to show on one line, in a terminal, a report or a prompt.

One pass over the characters, so no input can make it slow. An unfinished terminal string hides the rest
of the text, as it would in a terminal.
"""
import unicodedata

ESC, CAN, SUB, BEL, CSI, ST = "\x1b", "\x18", "\x1a", "\x07", "\x9b", "\x9c"


def clean(text, limit=None):
    """Without escape sequences, control and invisible formatting characters (also those that reverse text); whitespace is collapsed."""
    out, state = [], ""     # "e" after ESC, "c" in a CSI sequence, "s" in a string, "o" in one that BEL ends too; upper case: ESC seen in it
    for ch in text:
        control = ch < " " or "\x7f" <= ch < "\xa0"
        if state and state in "soSO":
            if ch == ESC:
                state = state.upper()
            elif ch == ST or ch == BEL and state in "oO" or ch == "\\" and state in "SO":
                state = ""
            elif not control:
                state = state.lower()
            continue
        if ch == ESC:
            state = "e"
            continue
        if ch == CSI or ch == "\x9d" or ch in "\x90\x98\x9e\x9f":
            state = "c" if ch == CSI else "o" if ch == "\x9d" else "s"
            continue
        if state:
            if control:
                state = "" if ch in (CAN, SUB) else state
                continue
            if state == "c":
                if " " <= ch <= "?":
                    continue
                state = ""
                if "@" <= ch <= "~":
                    continue
            else:
                if " " <= ch <= "/":
                    continue
                state = {"[": "c", "]": "o", **dict.fromkeys("PX^_", "s")}.get(ch, "")
                if "0" <= ch <= "~":
                    continue
        if ch.isspace():
            out.append(" ")
        elif ch.isprintable() or unicodedata.category(ch) == "Co":
            out.append(ch)
        elif unicodedata.category(ch) == "Cs":
            out.append("?")
    return cut(" ".join("".join(out).split()), limit)


def cut(text, limit):
    return text[:limit - 1] + "…" if limit and len(text) > limit else text
