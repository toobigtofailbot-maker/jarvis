"""Which note belongs to which Reel, which analysis mode it asks for, and how deep to look.

A test reference for the 10-Reel Messaging API trial. Standard library only; reads no network and no account.
Events: {"mid", "t" (seconds), "sender", "kind": "reel" | "text" | "unsent", and for a reel "video_id" and/or "url",
for a note "text" and optionally "reply_to" (a mid); for unsent "target" (a mid)}.
"""
import re

WINDOW = 120    # a note this long after a Reel still belongs to it
LEAD = 10       # a note this long before a Reel, with no Reel behind it, belongs to the next one
SAME_SHARE = 3  # a note and a Reel this close were sent by one action
SETTLE = 60     # nothing is processed until the conversation has been quiet this long

FULL = r"analy[sz]e (everything|all|it all)|full (analysis|audio ?visual)|complete analysis|watch (it|the whole)|\bvisuals?\b|on[- ]?screen|demonstrat|ignore the speech|an[aá]lisis completo"
TRANSCRIPT = r"transcript(ion)?[- ]?(only|first|is (enough|sufficient))|only (the )?(transcript|audio|speech)|just (the )?(transcript|audio)|solo (la )?transcripci[oó]n"
SEVERAL = r"^\W*(both|these two|all of these|all these)\b"
SCREEN_WORDS = r"\b(this|these|here|on (the )?screen|as you can see|link in|shown|look at)\b"


def mode(notes):
    text = " ".join(notes).lower()
    if re.search(TRANSCRIPT, text):      # first: "transcript first, visuals if needed" names the visuals too
        return "transcript"
    return "full" if re.search(FULL, text) else "auto"


def identity(reel):
    found = re.search(r"instagram\.com/(?:[\w.]+/)?(?:reels?|p|tv)/([\w-]+)", reel.get("url") or "")
    return str(reel.get("video_id") or (found and found[1]) or reel["mid"])


def jobs(events, me, now):
    """One job per distinct Reel, in order of first arrival, plus the notes nothing could be given to."""
    seen, mine, gone = set(), [], {e.get("target") for e in events if e["kind"] == "unsent" and e["sender"] == me}
    for e in sorted(events, key=lambda e: e["t"]):
        if e["sender"] == me and e["mid"] not in seen and e["mid"] not in gone and e["kind"] in ("reel", "text"):
            seen.add(e["mid"])                                  # redelivery of a message changes nothing
            mine.append(e)
    reels = [e for e in mine if e["kind"] == "reel"]
    notes, orphans, unclear = {r["mid"]: [] for r in reels}, [], {}
    for n in (e for e in mine if e["kind"] == "text"):
        before = [r for r in reels if r["t"] <= n["t"]]
        after = [r for r in reels if r["t"] > n["t"]]
        prev, nxt = before[-1] if before else None, after[0] if after else None
        replied = [r for r in reels if r["mid"] == n.get("reply_to")]
        close = [r for r in (prev, nxt) if r and abs(r["t"] - n["t"]) <= SAME_SHARE]
        if replied:
            chosen = replied
        elif re.search(SEVERAL, n["text"].lower()):
            chosen = [r for r in before if n["t"] - r["t"] <= WINDOW][-2:]
        elif len(close) == 2:
            for r in close:
                unclear[r["mid"]] = n["text"]
            continue
        elif close:
            chosen = close
        elif prev and n["t"] - prev["t"] <= WINDOW:
            chosen = [prev]
        elif nxt and nxt["t"] - n["t"] <= LEAD:
            chosen = [nxt]
        else:
            chosen = []
        for r in chosen:
            notes[r["mid"]].append((n["t"], n["text"]))
        if not chosen:
            orphans.append(n["text"])
    quiet = not mine or now - mine[-1]["t"] >= SETTLE
    out = {}
    for r in reels:
        key = identity(r)
        job = out.setdefault(key, {"reel": key, "mids": [], "notes": [], "ask": None, "status": "ready" if quiet else "waiting"})
        job["mids"].append(r["mid"])
        job["notes"] += [text for _, text in sorted(notes[r["mid"]])]
        if r["mid"] in unclear:
            job.update(status="ambiguous", ask=unclear[r["mid"]])
    for job in out.values():
        job["mode"] = mode(job["notes"])
    return list(out.values()), orphans


def words_per_minute(speech, duration):
    return len(" ".join(speech).split()) * 60 / duration if duration else 0


def need_screen(speech, duration):
    return words_per_minute(speech, duration) < 20 or bool(re.search(SCREEN_WORDS, " ".join(speech).lower()))


def need_picture(speech, lines, duration):
    return len(lines) < 3 and words_per_minute(speech, duration) < 60


def steps(asked, speech=None, lines=None, duration=0):
    """The steps to run. Call again as evidence arrives; `speech` and `lines` are None until their step has run."""
    if asked == "full":
        return ["speech", "screen", "picture"]
    run = ["speech"] if asked == "transcript" else ["speech", "screen"]
    if speech is not None:
        if "screen" not in run and need_screen(speech, duration):
            run.append("screen")
        if lines is not None and need_picture(speech, lines, duration):
            run.append("picture")
    return run
