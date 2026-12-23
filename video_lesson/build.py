"""Build the lesson video.

usage:  python build.py preview   # one PNG per scene (layout check)
        python build.py           # full build -> ../PhotoRevive_Lesson_Urdu_Hindi.mp4 (+ .srt)
Needs: pillow, numpy, edge-tts, imageio-ffmpeg (internet for edge-tts).
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import wave

import numpy as np
import imageio_ffmpeg
import edge_tts

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from engine import render, W, H  # noqa: E402
import content  # noqa: E402

VOICE = os.environ.get("VOICE", "ur-PK-AsadNeural")
RATE = os.environ.get("RATE", "-4%")
BUILD = os.path.join(HERE, "build")
OUT = os.path.join(HERE, "..", "PhotoRevive_Lesson_Urdu_Hindi.mp4")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR = 24000
GAP_SENT, GAP_STEP, TITLE_SEC = 0.25, 0.6, 2.2

SCENES = content.S
for s in SCENES:
    s["en"] = re.sub(r"^\d+\.\s*", "", s["en"])


def tts_text(t):
    rep = {"μ": " mu ", "σ²": " sigma square ", "σ": " sigma ", "ẑ": "z hat", "ε": " epsilon ", "_": " ",
           "≈": " ", "->": " ", "Fréchet": "Frechet"}
    for a, b in rep.items():
        t = t.replace(a, b)
    return t


def split_sentences(t):
    parts = re.split(r"(?<=[۔؟!?])\s+", t.strip())
    return [p for p in parts if p.strip()]


# ------------------------------------------------------------------ TTS
async def synth(text, path, sem):
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return
    async with sem:
        for attempt in range(12):
            try:
                com = edge_tts.Communicate(tts_text(text), VOICE, rate=RATE)
                audio = bytearray()
                async for ch in com.stream():
                    if ch["type"] == "audio":
                        audio += ch["data"]
                if len(audio) < 1000:
                    raise RuntimeError("empty audio")
                with open(path + ".tmp", "wb") as f:
                    f.write(audio)
                os.replace(path + ".tmp", path)
                print("tts ok", os.path.basename(path), flush=True)
                return
            except Exception as e:  # network hiccups
                print("tts retry", os.path.basename(path), e, flush=True)
                await asyncio.sleep(min(60, 3 + 5 * attempt))
        raise RuntimeError("TTS failed for " + path)


def all_sentences():
    out = []
    for si, s in enumerate(SCENES):
        for ti, (narr, _els) in enumerate(s["steps"]):
            for ki, sent in enumerate(split_sentences(narr)):
                out.append((si, ti, ki, sent))
    return out


async def synth_all(items):
    sem = asyncio.Semaphore(4)
    await asyncio.gather(*[synth(t, os.path.join(BUILD, "tts", f"{si:02d}_{ti:02d}_{ki:02d}.mp3"), sem)
                           for si, ti, ki, t in items])


def decode(mp3):
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", mp3, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16)


# ------------------------------------------------------------------ build
def fmt_srt(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def build(preview=False):
    os.makedirs(os.path.join(BUILD, "tts"), exist_ok=True)
    os.makedirs(os.path.join(BUILD, "frames"), exist_ok=True)
    if preview:
        os.makedirs(os.path.join(BUILD, "preview"), exist_ok=True)
        for si, s in enumerate(SCENES):
            els = [e for _, es in s["steps"] for e in es]
            last = split_sentences(s["steps"][-1][0])[-1]
            render(s["en"], s["ur"], els, set(range(len(els) - len(s["steps"][-1][1]), len(els))), last,
                   (si + 1) / len(SCENES), si or None).save(os.path.join(BUILD, "preview", f"{si:02d}.png"))
        print("preview written")
        return

    items = all_sentences()
    asyncio.run(synth_all(items))

    audio, frames, srt = [], [], []
    t = 0.0
    silence = lambda sec: np.zeros(int(sec * SR), np.int16)  # noqa: E731
    fi = 0
    n_sc = len(SCENES)
    for si, s in enumerate(SCENES):
        # title card
        p = os.path.join(BUILD, "frames", f"{fi:04d}.png"); fi += 1
        render(s["en"], s["ur"], [title_card(s, si)], set(), s["ur"], si / n_sc, si or None).save(p)
        audio.append(silence(TITLE_SEC)); frames.append((p, TITLE_SEC)); t += TITLE_SEC
        els = []
        for ti, (narr, new) in enumerate(s["steps"]):
            start = len(els)
            els = els + list(new)
            new_ids = set(range(start, len(els)))
            sents = split_sentences(narr)
            for ki, sent in enumerate(sents):
                a = decode(os.path.join(BUILD, "tts", f"{si:02d}_{ti:02d}_{ki:02d}.mp3"))
                gap = GAP_STEP if ki == len(sents) - 1 else GAP_SENT
                dur = len(a) / SR + gap
                prog = (si + (ti + (ki + 1) / len(sents)) / len(s["steps"])) / n_sc
                p = os.path.join(BUILD, "frames", f"{fi:04d}.png"); fi += 1
                render(s["en"], s["ur"], els, new_ids, sent, prog, si or None).save(p)
                audio.append(a); audio.append(silence(gap))
                frames.append((p, dur))
                srt.append((t, t + len(a) / SR, sent))
                t += dur
        print(f"scene {si} rendered, t={t / 60:.1f} min", flush=True)

    wav = os.path.join(BUILD, "audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.concatenate(audio).tobytes())
    lst = os.path.join(BUILD, "frames.txt")
    with open(lst, "w") as f:
        for p, d in frames:
            f.write(f"file '{p}'\nduration {d:.3f}\n")
        f.write(f"file '{frames[-1][0]}'\n")
    with open(OUT.replace(".mp4", ".srt"), "w", encoding="utf-8") as f:
        for i, (a, b, txt) in enumerate(srt, 1):
            f.write(f"{i}\n{fmt_srt(a)} --> {fmt_srt(b)}\n{txt}\n\n")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
                    "-vf", "fps=25,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                    "-tune", "stillimage", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart",
                    OUT], check=True)
    print(f"DONE {OUT}  ({t / 60:.1f} min)")


def title_card(s, si):
    from engine import font, YELLOW, WHITE, GREY, CYAN

    def f(img, d, hl):
        d.text((W / 2, 230), f"Part {si}" if si else "Welcome", font=font(28, True), fill=CYAN, anchor="mm")
        d.text((W / 2, 300), s["en"], font=font(34, True), fill=WHITE, anchor="mm")
        from engine import draw_mixed, mixed_width
        draw_mixed(d, s["ur"], W / 2 + mixed_width(s["ur"], 40) / 2, 390, 40, YELLOW)
        d.text((W / 2, 470), "PhotoRevive · Old photo restoration with latent triplet domain translation", font=font(18),
               fill=GREY, anchor="mm")
    return f


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "tts":
        os.makedirs(os.path.join(BUILD, "tts"), exist_ok=True)
        asyncio.run(synth_all(all_sentences()))
        print("TTS DONE", len(all_sentences()))
    else:
        build(preview=len(sys.argv) > 1 and sys.argv[1] == "preview")
