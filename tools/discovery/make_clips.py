"""Generate the test clips and their ground truth. Everything here is made by this script.

    python make_clips.py OUTDIR [SPEECH.wav ...]

Each SPEECH.wav becomes the sound of one extra clip. Needs the media.py environment and a TrueType font.
"""
import json, pathlib, random, sys

import av, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 720, 1280, 10
LATIN = ("DejaVuSans.ttf", "arial.ttf")
CJK = ("wqy-zenhei.ttc", "NotoSansCJK-Regular.ttc", "msyh.ttc", "msgothic.ttc")

# name: [(seconds, background, foreground, [(text, size, y, font choices)])]
SCENES = {
    "names_links": [
        (2, (15, 15, 20), (255, 255, 255), [("Try this free tool", 52, 300, LATIN), ("Whisper Desktop", 64, 420, LATIN)]),
        (2, (245, 245, 240), (20, 20, 20), [("github.com/ggml-org/whisper.cpp", 34, 600, LATIN),
                                            ("@ggerganov", 40, 700, LATIN)]),
        (1.5, (30, 60, 120), (255, 230, 0), [("https://example.org/docs?id=42", 30, 1100, LATIN),
                                             ("v1.8.2 - MIT license", 26, 1160, LATIN)]),
    ],
    "languages": [
        (2, (250, 250, 250), (0, 0, 0), [("Instalación rápida en español", 40, 300, LATIN),
                                         ("¿Cómo funciona? Año nuevo", 40, 380, LATIN)]),
        (2, (20, 20, 20), (240, 240, 240), [("Größere Modelle für Übersetzungen", 36, 500, LATIN),
                                            ("Déjà vu: ça marche très bien", 36, 580, LATIN)]),
        (2, (255, 255, 255), (10, 10, 10), [("开源语音识别工具", 56, 500, CJK), ("無料で使えます", 56, 620, CJK)]),
    ],
    "demo": [
        (2, (12, 12, 12), (0, 230, 0), [("$ pip install faster-whisper", 32, 200, LATIN)]),
        (2, (12, 12, 12), (0, 230, 0), [("$ pip install faster-whisper", 32, 200, LATIN),
                                        ("Successfully installed faster-whisper-1.2.1", 24, 260, LATIN),
                                        ("$ python transcribe.py talk.mp4", 32, 340, LATIN)]),
        (2, (235, 238, 245), (20, 20, 20), [("Transcript ready", 48, 300, LATIN), ("Export as SRT", 40, 900, LATIN)]),
    ],
    # Meant to be difficult: tiny print, faint grey, and a second line that appears on a picture that does not move.
    "hard": [
        (2, (200, 200, 200), (150, 150, 150), [("faint grey note: huggingface.co/Qwen", 30, 300, LATIN)]),
        (2, (10, 10, 10), (235, 235, 235), [("small print rsync -avz ./src user@host:/opt", 18, 800, LATIN)]),
        (1, (10, 10, 10), (235, 235, 235), [("same picture, new caption", 30, 400, LATIN)]),
        (1, (10, 10, 10), (235, 235, 235), [("same picture, new caption", 30, 400, LATIN),
                                            ("npmjs.com/package/left-pad", 30, 480, LATIN)]),
    ],
}


def font(size, choices):
    for name in choices:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    raise SystemExit(f"no font of {choices} is installed")


def draw(background, foreground, lines, noise):
    base = np.full((H, W, 3), background, dtype=np.int16)
    if noise:                                    # a textured backdrop, as behind most captions
        base += np.random.default_rng(1).integers(-noise, noise, (H // 8, W // 8, 1)).repeat(8, 0).repeat(8, 1)
    image = Image.fromarray(base.clip(0, 255).astype("uint8"))
    d = ImageDraw.Draw(image)
    for text, size, y, choices in lines:
        f = font(size, choices)
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=foreground)
    return image


def write_clip(path, scenes, wav=None, noise=0):
    seconds, truth, t = sum(s[0] for s in scenes), [], 0.0
    sound = None
    if wav:
        with av.open(str(wav)) as c:
            r = av.AudioResampler(format="flt", layout="mono", rate=16000)
            sound = np.concatenate([o.to_ndarray()[0] for f in c.decode(audio=0) for o in r.resample(f)]
                                   + [o.to_ndarray()[0] for o in r.resample(None)])
        seconds = max(seconds, len(sound) / 16000)
    with av.open(str(path), "w") as out:
        video = out.add_stream("libx264", rate=FPS)
        video.codec_context.width, video.codec_context.height, video.codec_context.pix_fmt = W, H, "yuv420p"
        audio = out.add_stream("aac", rate=16000, layout="mono") if wav else None
        for i, (length, background, foreground, lines) in enumerate(scenes):
            if i == len(scenes) - 1:             # the last scene holds until the speech ends
                length = max(length, seconds - t)
            truth += [{"text": line[0], "start": round(t, 2), "end": round(t + length, 2)} for line in lines]
            picture = av.VideoFrame.from_image(draw(background, foreground, lines, noise))
            for _ in range(int(round(length * FPS))):
                picture.pts = None
                out.mux(video.encode(picture))
            t += length
        out.mux(video.encode(None))
        if audio:
            pcm = (np.clip(sound, -1, 1) * 32767).astype("int16")
            for start in range(0, len(pcm), 1024):
                frame = av.AudioFrame.from_ndarray(pcm[start:start + 1024][None, :], format="s16", layout="mono")
                frame.sample_rate, frame.pts = 16000, start
                out.mux(audio.encode(frame))
            out.mux(audio.encode(None))
    return truth


def main(outdir, *speech):
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    random.seed(1)
    truth = {}
    for name, scenes in SCENES.items():
        truth[f"{name}.mp4"] = write_clip(outdir / f"{name}.mp4", scenes)
    truth["names_links_noisy.mp4"] = write_clip(outdir / "names_links_noisy.mp4", SCENES["names_links"], noise=45)
    for wav in map(pathlib.Path, speech):
        truth[f"spoken_{wav.stem}.mp4"] = write_clip(outdir / f"spoken_{wav.stem}.mp4", SCENES["demo"], wav=wav)
    (outdir / "truth.json").write_text(json.dumps(truth, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
