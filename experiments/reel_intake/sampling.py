"""Compare ways of choosing frames, using PR 20's own media.py for decoding limits and OCR.

    python -I sampling.py MEDIA_PY CLIPDIR OUTDIR

MEDIA_PY is tools/discovery/media.py of the PR 20 head. CLIPDIR holds video files; with a truth.json
({file: [lines]}) the lines found are counted, without one only frames, distinct lines and time are reported.
The console shows numbers only. The text read is written to OUTDIR/<variant>/<n>.txt for comparing by eye:
it is private when the clips are, so delete OUTDIR afterwards.
"""
import importlib.util, io, json, math, pathlib, shutil, sys, time


def load(path):
    spec = importlib.util.spec_from_file_location("media", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def dense(media, data, demuxer, outdir, duration, every=0.5, cap=120, tile=16, share=0.06):
    """Look every `every` seconds; keep a frame unless no tile of it differs from the last kept one.
    A changed caption fills a tile even when it is far below 1% of the picture. Over `cap`, thin evenly."""
    from PIL import ImageChops
    kept, last, due = [], None, 0.0
    data.seek(0)
    with media.open_av(data, demuxer) as c:
        stream = c.streams.video[0]
        start = float(stream.start_time * stream.time_base) if stream.start_time is not None else 0.0
        for n, frame in enumerate(c.decode(stream)):
            t = max(0.0, frame.time - start) if frame.time is not None else n / float(stream.average_rate or 30)
            if t > media.MAX_SECONDS or n > media.MAX_SECONDS * 120:
                break
            if t + 1e-6 < due:
                continue
            due = (math.floor(t / every + 1e-6) + 1) * every
            small = frame.reformat(width=256, height=256, format="gray").to_image().convert("L")
            if last is not None:
                moved = ImageChops.difference(small, last).point(lambda p: 255 if p > 40 else 0)
                # reduce() averages each tile, so a value over share*255 means that share of the tile changed.
                if moved.reduce(tile).getextrema()[1] <= share * 255:
                    continue
            last = small
            image = frame.to_image()
            if frame.rotation:
                image = image.rotate(frame.rotation, expand=True)
            image.thumbnail((1600, 1600))
            jpeg = io.BytesIO()
            image.save(jpeg, "JPEG", quality=90)
            kept.append((t, jpeg.getvalue()))
    if len(kept) > cap:
        kept = [kept[round(i * (len(kept) - 1) / (cap - 1))] for i in range(cap)]
    return media.write_frames(outdir, kept)


def capped(media, data, demuxer, outdir, duration, cap):
    old, media.MAX_FRAMES = media.MAX_FRAMES, cap
    try:
        return media.video_frames(data, demuxer, outdir, duration, {})
    finally:
        media.MAX_FRAMES = old


VARIANTS = {
    "pr20": lambda m, *a: capped(m, *a, 40),
    "cap80": lambda m, *a: capped(m, *a, 80),
    "scaled": lambda m, data, demuxer, outdir, duration: capped(m, data, demuxer, outdir, duration,
                                                               max(40, min(160, 2 * math.ceil((duration or 0) / 1.5)))),
    "dense": dense,
}


def main(media_py, clipdir, outdir):
    media, clips, out = load(media_py), pathlib.Path(clipdir), pathlib.Path(outdir)
    truth_file = clips / "truth.json"
    truth = json.loads(truth_file.read_text(encoding="utf-8")) if truth_file.is_file() else {}
    squash = lambda s: "".join(s.split()).casefold()
    total = {}
    for number, clip in enumerate(sorted(p for p in clips.iterdir() if p.suffix.lower() in (".mp4", ".mov", ".webm"))):
        name = clip.name if truth else f"clip{number + 1}"      # a private file's name is not printed
        data = io.BytesIO(clip.read_bytes())
        demuxer = media.sniff(data.getvalue()[:16])[1]
        duration = media.metadata(data, demuxer)["duration"]
        for variant, choose in VARIANTS.items():
            folder = out / variant / str(number)
            shutil.rmtree(folder, ignore_errors=True)
            folder.mkdir(parents=True)
            began = time.monotonic()
            frames = choose(media, data, demuxer, folder, duration)
            picked = time.monotonic() - began
            began = time.monotonic()
            read = [r["text"] for r in media.screen_text(folder, frames)]
            ocr = time.monotonic() - began
            (out / variant / f"{number}.txt").write_text("\n".join(read), encoding="utf-8")
            lines = [squash(x) for x in read]
            wanted = [squash(x) for x in truth.get(clip.name, [])]
            hit = sum(any(w in line for line in lines) for w in wanted)
            row = total.setdefault(variant, [0, 0, 0, 0.0, 0.0])
            for i, v in enumerate((hit, len(wanted), len(frames), picked, ocr)):
                row[i] += v
            print(f"{name:26} {variant:12} lines {hit}/{len(wanted)} read {len(lines)} frames {len(frames)} "
                  f"pick {picked:.1f}s ocr {ocr:.1f}s", flush=True)
            shutil.rmtree(folder, ignore_errors=True)
    for variant, (hit, want, frames, picked, ocr) in total.items():
        print(f"TOTAL {variant:12} lines {hit}/{want} frames {frames} pick {picked:.1f}s ocr {ocr:.1f}s")


if __name__ == "__main__":
    main(*sys.argv[1:])
