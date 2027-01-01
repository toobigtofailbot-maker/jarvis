"""Temporary: speech and vision measurements that need model downloads. Runs in CI, removed before merge.

    python bench_ci.py speech|vision WORKDIR
"""
import json, os, pathlib, re, subprocess, sys, tarfile, time, unicodedata, wave, zipfile, platform

import numpy as np
from huggingface_hub import hf_hub_download, list_repo_files, snapshot_download

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_clips, media

WORK = pathlib.Path(sys.argv[2]).resolve()
LANGS = ("en_us", "es_419", "de_de", "ja_jp")
FLEURS_CLIPS = 20


def note(title, value):
    text = json.dumps(value, ensure_ascii=False)
    print(title, text, flush=True)
    print(f"::notice title={platform.system()} {title}::{text}", flush=True)


def fleurs(lang, count):
    """Real speakers reading known sentences (google/fleurs, CC BY 4.0). Returns (audio, reference)."""
    get = lambda name: hf_hub_download("google/fleurs", f"data/{lang}/{name}", repo_type="dataset")
    rows = {r[1]: r[2] for r in (line.split("\t") for line in open(get("dev.tsv"), encoding="utf-8"))}
    parts, words = [], []
    with tarfile.open(get("audio/dev.tar.gz")) as tar:
        for member in sorted(tar.getmembers(), key=lambda m: m.name):
            name = pathlib.PurePosixPath(member.name).name
            if not member.isfile() or name not in rows:
                continue
            parts += [media.decode_speech(__import__("io").BytesIO(tar.extractfile(member).read()), "wav"),
                      np.zeros(16000, dtype="float32")]
            words.append(rows[name])
            if len(words) == count:
                break
    return np.concatenate(parts), " ".join(words)


def units(text, lang):
    text = "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum() or c.isspace())
    return list("".join(text.split())) if lang == "ja_jp" else text.split()


def error_rate(reference, hypothesis):
    row = list(range(len(hypothesis) + 1))
    for i, r in enumerate(reference, 1):
        previous, row[0] = row[0], i
        for j, h in enumerate(hypothesis, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (r != h))
    return round(row[-1] / len(reference), 3)


def speech():
    from faster_whisper import WhisperModel
    data = {lang: fleurs(lang, FLEURS_CLIPS) for lang in LANGS}
    seconds = {k: round(len(v[0]) / 16000) for k, v in data.items()}
    note("speech data", {"clips_per_language": FLEURS_CLIPS, "audio_seconds": seconds, "cpus": os.cpu_count()})
    for repo in ("Systran/faster-whisper-tiny", "Systran/faster-whisper-base", "Systran/faster-whisper-small",
                 "mobiuslabsgmbh/faster-whisper-large-v3-turbo"):
        folder = pathlib.Path(snapshot_download(repo))
        model = WhisperModel(str(folder), device="cpu", compute_type="int8", cpu_threads=os.cpu_count())
        result = {"disk_mb": round(sum(f.stat().st_size for f in folder.iterdir()) / 1e6)}
        for lang, (audio, reference) in data.items():
            began = time.monotonic()
            segments, info = model.transcribe(audio, vad_filter=True, condition_on_previous_text=False)
            text = " ".join(s.text for s in segments)
            result[lang] = {"error": error_rate(units(reference, lang), units(text, lang)),
                            "x_realtime": round(seconds[lang] / (time.monotonic() - began), 2),
                            "detected": info.language}
        note(repo.split("/")[1], result)
    from pywhispercpp.model import Model
    for name in ("base", "small", "small-q8_0"):
        path = hf_hub_download("ggerganov/whisper.cpp", f"ggml-{name}.bin")
        model = Model(path, n_threads=os.cpu_count(), print_progress=False, print_realtime=False)
        result = {"disk_mb": round(os.path.getsize(path) / 1e6)}
        for lang, (audio, reference) in data.items():
            began = time.monotonic()
            text = " ".join(s.text for s in model.transcribe(audio, language=lang[:2]))
            result[lang] = {"error": error_rate(units(reference, lang), units(text, lang)),
                            "x_realtime": round(seconds[lang] / (time.monotonic() - began), 2),
                            "detected": "told"}
        note(f"whisper.cpp-{name}", result)


def spoken_wav():
    audio, reference = fleurs("en_us", 2)
    path = WORK / "spoken.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("int16").tobytes())
    return path, reference


def vision():
    small = pathlib.Path(snapshot_download("Systran/faster-whisper-small",
                                           revision="536b0662742c02347bc0e980a01041f333bce120"))
    wav, reference = spoken_wav()
    clips = WORK / "clips"
    make_clips.main(clips, wav)
    llama = next(WORK.glob("llama-dist/**/llama-mtmd-cli*")).parent
    for size, revision in (("4B", "1cd86afb9a95c410a6038ab3b40d8b578c892266"),):
        repo = f"Qwen/Qwen3-VL-{size}-Instruct-GGUF"
        files = list_repo_files(repo, revision=revision)
        pick = lambda pattern: hf_hub_download(repo, next(f for f in files if re.search(pattern, f)), revision=revision)
        models = WORK / f"models-{size}"
        (models / "vlm").mkdir(parents=True)
        os.link(os.path.realpath(pick(r"^(?!mmproj).*Q4_K_M\.gguf$")), models / "vlm/model.gguf")
        os.link(os.path.realpath(pick(r"^mmproj.*Q8_0\.gguf$")), models / "vlm/mmproj.gguf")
        import shutil
        shutil.copytree(small, models / "whisper")
        shutil.copytree(llama, models / "llama")
        for clip in ("spoken_spoken.mp4", "names_links.mp4"):
            out = WORK / f"out-{size}-{clip}"
            began = time.monotonic()
            subprocess.run([sys.executable, "-I", str(HERE / "media.py"), str(clips / clip), str(out), str(models)],
                           check=True)
            e = json.loads((out / "evidence.json").read_text(encoding="utf-8"))
            note(f"end to end {size} {clip}", {
                "wall_seconds": round(time.monotonic() - began), "step_seconds": e["seconds"], "failures": e["failures"],
                "frames": len(e["frames"]), "text": [r["text"] for r in e["screen_text"] or []],
                "speech": e["speech"] and " ".join(s["text"] for s in e["speech"]["segments"]),
                "visual": e["visual"] and e["visual"]["description"][:2500]})
    (WORK / "models").mkdir()
    (WORK / "models-4B/whisper").rename(WORK / "models/whisper")


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    {"speech": speech, "vision": vision}[sys.argv[1]]()
