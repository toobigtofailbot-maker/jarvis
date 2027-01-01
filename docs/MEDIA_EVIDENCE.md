# Media evidence
`tools/discovery/media.py` turns one local file into timestamped evidence. It does no downloading and has no access to any account.

## Call
    python -I tools/discovery/media.py FILE OUTDIR MODELSDIR

Python 3.11, in its own environment: `pip install --require-hashes --only-binary :all: -r tools/discovery/requirements.lock`. Set a timeout in the caller too. Exit 0: evidence written, possibly partial. 2: the input was refused. 1: the input lies inside the output this run replaces, or an unexpected error. 3: the 30 minute limit ended it, and what was finished is on disk. 64: wrong arguments.

| MODELSDIR | Holds | Without it |
|---|---|---|
| `whisper/` | a faster-whisper (CTranslate2) model folder; measured with `Systran/faster-whisper-small` | no `speech` |
| `vlm/model.gguf`, `vlm/mmproj.gguf` | a vision model for llama.cpp | no `visual` |

`llama-mtmd-cli` is looked for in absolute PATH folders, then in the winget package, never in MODELSDIR. It runs from its own folder, because llama.cpp loads libraries from the current one. An output path with a comma gets no description.

The OCR models come inside the `rapidocr` package.

## OUTDIR/evidence.json
`media_sha256`, `untrusted_content` (always true), `duration`, `metadata`, `speech` {`language`, `language_probability`, `segments` [`start`, `end`, `text`, `avg_logprob`, `no_speech_prob`]}, `screen_text` [`t`, `last_t`, `text`, `score`], `visual` {`model`, `frame_times`, `description`}, `frames` [`t`, `file`], `truncated`, `failures` {step: reason}, `seconds` {step: n}.

`null` means unknown: the step did not run or failed, and `failures` says why. A step that stopped part way keeps what it read and also has an entry in `failures`. An empty list means it ran and found nothing.

## Handling hostile files
- The demuxer is chosen from the first bytes, and FFmpeg gets a buffer, never a name. Playlists, URLs, HEIC, AVIF and anything else are refused.
- Limits: 300 MB, 600 seconds (the rest is cut and `truncated` is set), 4096x2304 pixels, 40 frames.
- One external program, `llama-mtmd-cli`, is run with an argument list and this module's own frame names. No shell.
- Everything read from a file, including the vision model's description of it, is data. It may contain instructions; nothing here acts on them, and the caller must not either.
- Not done: decoders run with the caller's rights, not in a sandbox, and memory is not capped. A decoder flaw in FFmpeg, Pillow or OpenCV would reach the caller's files.

## Choices
| Part | Used | Also looked at |
|---|---|---|
| Screen text | RapidOCR 3.10.1, PP-OCRv6 small (Apache-2.0). These are PaddleOCR's models run by ONNX Runtime, so PaddleOCR itself was not run separately | Tesseract 5.3.4 |
| Speech | faster-whisper 1.2.1 (MIT), CPU int8 | whisper.cpp (MIT) through pywhispercpp |
| Frames and audio | PyAV 19.2.0, whose wheels carry FFmpeg: no separate install | FFmpeg command line |
| Frame choice | one per interval plus the largest changes, counted as changed pixels at 256x256 | mean difference, which can miss a new caption |

PyAV's bundled FFmpeg has its own licences (LGPL and GPL parts). The repository does not redistribute it.

## Measurements
Screen text, on clips rendered by `make_clips.py` (35 lines of names, links, commands, six languages, faint and small print). Rendered text is far easier than filmed text with animation or stylised fonts.

| Clips | RapidOCR exact lines | Tesseract 5 (eng+spa) |
|---|---|---|
| Plain names and links | 6/6 | 6/6 |
| The same on a noisy background | 6/6 | 2/6 |
| Spanish, German, French, Chinese, Japanese | 6/6 | 2/6, without German, Chinese or Japanese packs |
| Terminal demonstration | 6/6 | 6/6 |
| Faint and small print | 5/5 | 5/5 |
| Spoken clips (two) | 12/12 | not run |

OCR took 3 to 4 seconds for 6 to 8 frames on 4 cloud CPUs.

Speech: 20 clips per language of real speakers (FLEURS dev set, CC BY 4.0), joined with a second of silence into one recording of 3 to 5 minutes. Error is the share of wrong words (characters for Japanese). Speed is seconds of audio per second of work on a Windows Server 2025 runner with 4 virtual CPUs and no GPU. whisper.cpp was told the language; faster-whisper had to detect it, and did so correctly.

| Model (int8 unless noted) | Disk MB | English | Spanish | German | Japanese | Speed |
|---|---|---|---|---|---|---|
| faster-whisper tiny | 78 | 0.299 | 0.177 | 0.371 | 0.429 | 29-34x |
| faster-whisper base | 148 | 0.206 | 0.111 | 0.197 | 0.282 | 15-20x |
| faster-whisper small | 486 | 0.259 | 0.070 | 0.097 | 0.132 | 4.4-5.9x |
| faster-whisper large-v3-turbo | 1622 | 0.159 | 0.054 | 0.046 | 0.081 | 2.1-2.5x |
| whisper.cpp base (f16) | 148 | 0.180 | 0.123 | 0.366 | 0.256 | 10-12x |
| whisper.cpp small (f16) | 488 | 0.127 | 0.062 | 0.115 | 0.133 | 3.2-3.6x |
| whisper.cpp small q8_0 | 264 | 0.127 | 0.066 | 0.097 | 0.132 | 3.5-3.9x |

A Linux runner gave error rates within 0.04 of these and was faster (turbo about 5x).

**Recommendation: `large-v3-turbo` for `whisper/`.** It was the most accurate in three of four languages and needs about 40 seconds for a 90 second Reel on the runner. `small` is the lighter choice. faster-whisper stays: it installs from the lock file with no extra binary. Its English error with `small` (0.26 against whisper.cpp's 0.13) is not explained.

## End to end
On Windows Server 2025 and Ubuntu 24.04 runners, at commit `7163dd0` with a script since removed, `media.py` ran on a generated 20 second spoken clip and a silent one with faster-whisper `small` and Qwen3-VL-4B-Instruct Q4_K_M on llama.cpp b13849. No step failed. Speech took 4 to 12 seconds, screen text 3 to 14, and the description 6 to 8 minutes (345 to 499 seconds). Its account of both clips matched them, though it calls repeated frames separate. The description is by far the slowest step: leave `vlm/` out when it is not worth that.

The pull request workflow runs the tests without models, so speech and description are not exercised there.

## Not proven
- Nothing here was measured on a real Reel, on music under speech, on several speakers or on filmed screens.
- `large-v3-turbo` was measured with faster-whisper directly, not run through `media.py`.
- The 40 frame cap and rotated video have no test.
- The timings are from cloud machines, not from the person's Windows computer.
- The tools are pinned and hashed but not admitted through `jarvis.capability`, whose sandbox runs Linux containers. Models are fetched by hand and their hashes are not checked at run time.
