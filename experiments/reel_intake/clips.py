"""Generated clips with known on-screen lines, for comparing frame samplers.  python -I clips.py OUTDIR
Needs PyAV, NumPy, Pillow and DejaVu Sans (Arial on Windows)."""
import json, pathlib, sys

import av, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 720, 1280, 10


def font(size):
    for name in ("DejaVuSans.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    raise SystemExit("no DejaVu Sans or Arial")


def write(path, seconds, captions, moving=False):
    """captions: [(start, end, text, y)]. moving pans a textured backdrop, as a hand-held camera would."""
    rng = np.random.default_rng(1)
    backdrop = np.kron(rng.integers(30, 110, (H // 40, W // 10)), np.ones((40, 40))).astype("uint8")
    with av.open(str(path), "w") as out:
        stream = out.add_stream("libx264", rate=FPS)
        stream.codec_context.width, stream.codec_context.height, stream.codec_context.pix_fmt = W, H, "yuv420p"
        for n in range(int(seconds * FPS)):
            t = n / FPS
            base = backdrop[:, (n * 6) % (W * 3):][:, :W] if moving else np.full((H, W), 18, "uint8")
            image = Image.fromarray(base).convert("RGB")
            d = ImageDraw.Draw(image)
            for start, end, text, y in captions:
                if start <= t < end:
                    f = font(40)
                    x = (W - d.textlength(text, font=f)) / 2
                    d.rectangle((x - 10, y - 5, x + d.textlength(text, font=f) + 10, y + 50), fill=(0, 0, 0))
                    d.text((x, y), text, font=f, fill=(245, 245, 245))
            frame = av.VideoFrame.from_image(image)
            out.mux(stream.encode(frame))
        out.mux(stream.encode(None))
    return sorted({c[2] for c in captions})


def every(gap, count, prefix="item", y=600):
    return [(i * gap, (i + 1) * gap, f"{prefix} {i + 1} code {1000 + i * 37}", y) for i in range(count)]


def main(outdir):
    out = pathlib.Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    words = "install ripgrep then open fzf and pipe results into bat for preview with delta".split()
    typed = [(i * 2, 40, f"$ step {i + 1}: uv tool install pkg{i * 7}", 200 + i * 70) for i in range(12)]
    specs = {
        "slides_60s_2s": (60, every(2, 30), False),
        "slides_120s_2s": (120, every(2, 60), False),
        "slides_300s_5s": (300, every(5, 60), False),
        "moving_45s_1.5s": (45, every(1.5, 30), True),
        "moving_30s_3s": (30, every(3, 10), True),
        "wordbyword_30s": (len(words) * 0.5, [(i * 0.5, (i + 1) * 0.5, f"{w} {i}", 900) for i, w in enumerate(words)], False),
        "typing_terminal_40s": (40, typed, False),
        "static_120s": (120, [(0, 120, "one unchanging screen 4821", 600)], False),
        "flashes_20s": (20, [(0, 20, "steady title", 200), (4, 4.5, "TIGER 4821", 600), (9, 9.3, "PROMO 42", 600),
                             (15, 15.2, "ZEBRA 7395", 600)], False),
    }
    truth = {f"{name}.mp4": write(out / f"{name}.mp4", *spec) for name, spec in specs.items()}
    (out / "truth.json").write_text(json.dumps(truth), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
