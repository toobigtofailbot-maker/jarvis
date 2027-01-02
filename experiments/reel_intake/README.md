# Reel intake test kit

For the 10-Reel Messaging API trial. Experiment only: nothing here is imported by the runtime, and it changes neither
`tools/discovery` nor the intake. No personal data, links or media belong in this folder.

| File | What it does |
|---|---|
| `rules.py`, `test_rules.py` | which note belongs to which Reel, which mode it asks for, how deep to look |
| `sampling.py` | compares frame samplers, using PR 20's `media.py` for decoding, limits and OCR |
| `clips.py` | generated clips with known on-screen text |

## Note matching

Only messages from the owner count, each `mid` once, unsent messages are dropped. For each note, first rule that applies:

1. It is a reply to a Reel: that Reel.
2. It starts with "both" or "all of these": the last two Reels of the past 120 s.
3. One Reel was sent within 3 s of it: that Reel. Two were (one before, one after): ask, never guess.
4. A Reel was sent in the 120 s before it: that Reel.
5. A Reel follows within 10 s: that Reel.
6. Otherwise it is kept as an unmatched note and reported.

A Reel with no note runs in auto. The same Reel sent twice is one job with the notes of both. Nothing is processed
until the conversation has been quiet for 60 s. The four time limits are first guesses: the trial should record the
real gaps and the order in which Instagram delivers a Reel and a message typed in the share sheet.

## Analysis modes

| Mode | Chosen when a note says | Runs |
|---|---|---|
| transcript | "transcript only", "transcript first", "just the audio" | speech; screen text if under 20 words a minute or the speech points at the screen ("this", "here", "link in") ; picture model if also under 3 screen lines and under 60 words a minute |
| full | "analyze everything", "visuals", "on screen", "demonstrated", "ignore the speech" | speech, screen text, picture model |
| auto | anything else, or no note | speech and screen text; picture model by the same test |

Transcript wording is checked first, so "transcript first, visuals if needed" is transcript. Keyword matching errs
toward more work: "no visuals needed" reads as full. The thresholds are untested on real Reels.

    python -m unittest test_rules          # from this folder

## Frame sampling

`dense`: look every 0.5 s and keep the frame unless no 16x16 tile of a 256x256 grey copy has more than 6% of its
pixels changed by more than 40 levels since the last kept frame. Over 120 kept frames, thin evenly. A new caption
changes a whole tile even when it is far below PR 20's bar of 1% of the picture.

Generated clips (9, 221 known lines), one run in a cloud sandbox, OCR time is all nine clips:

| Variant | Lines found | Frames read by OCR | OCR time |
|---|---|---|---|
| `pr20` (cap 40) | 118 | 205 | 78 s |
| `cap80` (only the limit raised) | 174 | 373 | 131 s |
| `scaled` (cap 2 x seconds / 1.5, up to 160) | 214 | 431 | 150 s |
| `dense` | 221 | 334 | 113 s |

Looking every 0.25 s found nothing more and was dropped. Limits of this evidence: the clips are made by the same
author as the method, their text is clean, and the settings were chosen once and not tuned. Real footage with camera
motion changes in every tile, so `dense` then keeps almost every sample: it becomes one frame every
`max(0.5 s, duration / 120)`, and text shorter than that interval can be missed (1.5 s for a 3 minute Reel).

On private videos (needs PR 20's locked environment; the console shows numbers only):

    python -I sampling.py <pr20 checkout>/tools/discovery/media.py <folder with videos> <new output folder>

Without a `truth.json` there is no score. Compare the text files in the output folder by eye, per clip: which lines
that are really on screen each variant missed, then frames and time. Delete the output folder afterwards.
