#!/usr/bin/env python3
"""Local, deterministic screenshot-to-video renderer."""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 24
VIEW_W, VIEW_H = 960, 1536
EXTS = {".png", ".jpg", ".jpeg", ".webp"}
VERSION = "0.1.0"


def run(args):
    p = subprocess.run([str(a) for a in args], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors="replace")[-1800:])
    return p.stdout


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def font(size, custom=None):
    if custom:
        return ImageFont.truetype(str(custom), size)
    for path in (
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def make_background(path, brand, theme, custom_font):
    # Render at low resolution and upscale for a smooth, inexpensive gradient.
    colors = {"ink": ((13, 18, 34), (42, 52, 87), (116, 178, 255)),
              "paper": ((242, 246, 252), (220, 229, 244), (65, 98, 160))}
    a, b, accent = colors[theme]
    bg = Image.new("RGB", (135, 240))
    pix = bg.load()
    for y in range(240):
        for x in range(135):
            mix = min(1, .18 + .55 * y / 239 + .25 * math.exp(-((x-100)**2+(y-42)**2)/2400))
            pix[x, y] = tuple(int(c*(1-mix)+d*mix) for c,d in zip(a,b))
    bg = bg.resize((W, H), Image.Resampling.BICUBIC)
    d = ImageDraw.Draw(bg)
    if brand:
        d.rounded_rectangle((60, 78, 76, 132), radius=8, fill=accent)
        f = font(36, custom_font)
        display = brand
        while len(display) > 1 and d.textlength(display, font=f) > 900:
            display = display[:-1]
        if display != brand:
            while len(display) > 1 and d.textlength(display+"…",font=f) > 900:
                display=display[:-1]
            display += "…"
        d.text((94, 106), display, font=f, fill=accent, anchor="lm")
    d.rounded_rectangle((60, 1794, 1020, 1802), radius=4, fill=accent)
    bg.save(path)


def prepare_image(path, output):
    # Respect orientation, transparency, and aspect ratio. Never crop source
    # horizontally. Portrait images taller than the viewport become scrolls.
    with Image.open(path) as src:
        im = ImageOps.exif_transpose(src).convert("RGBA")
    white = Image.new("RGBA", im.size, "white")
    white.alpha_composite(im)
    im = white.convert("RGB")
    scale = VIEW_W / im.width
    w = VIEW_W
    # A narrow, extremely tall screenshot can require very large intermediates.
    # Refuse rather than silently truncate it.
    h = max(2, 2 * round(im.height * scale / 2))
    if h > 36000:
        raise ValueError("Screenshot exceeds 36,000 scaled pixels; split it into smaller images.")
    if h <= VIEW_H:
        scale = min(VIEW_W / im.width, VIEW_H / im.height)
        w = max(2, 2 * round(im.width * scale / 2))
        h = max(2, 2 * round(im.height * scale / 2))
    im = im.resize((w, h), Image.Resampling.LANCZOS)
    im.save(output)
    return w, h


def inspect_video(path, duration, expect_audio, decode=True):
    meta = json.loads(run(["ffprobe", "-v", "error", "-show_streams",
                           "-show_format", "-of", "json", path]))
    streams = meta["streams"]
    v = next((s for s in streams if s["codec_type"] == "video"), {})
    a = next((s for s in streams if s["codec_type"] == "audio"), None)
    actual = float(meta["format"]["duration"])
    if (v.get("width"), v.get("height"), v.get("codec_name"), v.get("pix_fmt")) != (W, H, "h264", "yuv420p"):
        raise RuntimeError("Unexpected video format")
    if abs(actual-duration) > .25:
        raise RuntimeError(f"Unexpected duration: {actual:.2f}s")
    if bool(a) != expect_audio:
        raise RuntimeError("Unexpected audio stream state")
    if decode:
        run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", path, "-f", "null", "-"])
    return {"width": W, "height": H, "seconds": round(actual, 3),
            "video_codec": "h264", "audio_codec": a.get("codec_name") if a else None}


def contact_sheet(path, duration, output, scratch):
    sheet = Image.new("RGB", (3*270, 480), (16, 18, 24))
    for i, at in enumerate((.15, duration / 2, max(.15, duration-.25))):
        frame = scratch / f"frame-{i}.png"
        run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(at), "-i", path,
             "-frames:v", "1", "-vf", "scale=270:480", "-threads", "1", "-y", frame])
        with Image.open(frame) as im:
            sheet.paste(im.convert("RGB"), (i*270, 0))
    sheet.save(output, "PNG")


def publish_new(src, dst):
    # Stage on the destination filesystem, then atomically link without
    # clobbering an existing file. Temporary data is always cleaned up.
    fd, name = tempfile.mkstemp(prefix=".stillreel-", dir=dst.parent)
    try:
        with os.fdopen(fd, "wb") as target, src.open("rb") as source:
            shutil.copyfileobj(source, target)
        os.link(name, dst)
    finally:
        Path(name).unlink(missing_ok=True)


def render(source, out, args, source_hash, audio_hash):
    with tempfile.TemporaryDirectory(prefix="stillreel-") as td:
        temp = Path(td)
        bg, pic = temp / "background.png", temp / "content.png"
        make_background(bg, args.brand, args.theme, args.font)
        w, h = prepare_image(source, pic)
        scrolling = h > VIEW_H
        viewport = min(h, VIEW_H)
        duration = args.seconds if args.seconds else (
            min(30, max(8, 3 + (h-viewport)/180)) if scrolling else 6)
        if scrolling and (h-viewport) / max(.1, duration-2) > 450:
            raise ValueError("Scroll would be too fast; increase --seconds or split this screenshot.")
        key = hashlib.sha256(json.dumps([VERSION, source_hash, audio_hash, args.theme,
            args.brand, str(args.font or ""), duration, args.volume], ensure_ascii=False).encode()).hexdigest()[:12]
        name = re.sub(r"[^\w.-]+", "-", source.stem).strip(".-")[:60] or "image"
        target = out / f"{name}-{key}.mp4"
        preview = out / f"{name}-{key}.qc.png"
        matching = sorted(out.glob(f"*-{key}.mp4"))
        if not target.exists() and matching:
            target = matching[0]
            preview = target.with_suffix(".qc.png")
        if target.exists():
            qc = inspect_video(target, duration, bool(args.audio))
            if not preview.exists():
                contact_sheet(target, duration, preview, temp)
            return {"status":"skipped", "video":target.name, "preview":preview.name,
                    "mode":"scroll" if scrolling else "still", **qc}
        # Smooth cosine ease, with a one-second hold at both ends.
        if scrolling:
            y = f"(ih-oh)*(0.5-0.5*cos(PI*clip((n-{FPS})/{max(1, (duration-2)*FPS):.5f},0,1)))"
            crop = f"[1:v]crop={w}:{viewport}:0:'{y}'[content];"
        else:
            crop = "[1:v]null[content];"
        filtergraph = crop + f"[0:v][content]overlay={(W-w)//2}:{(H-viewport)//2}:shortest=1,format=yuv420p[v]"
        tmp = temp / "render.mp4"
        cmd = ["ffmpeg","-nostdin","-v","error","-y","-filter_complex_threads","2",
               "-loop","1","-framerate",str(FPS),"-i",bg,
               "-loop","1","-framerate",str(FPS),"-i",pic]
        if args.audio:
            cmd += ["-stream_loop","-1","-i",args.audio]
        cmd += ["-filter_complex",filtergraph,"-map","[v]","-t",f"{duration:.4f}",
                "-c:v","libx264","-preset","veryfast","-crf","19","-r",str(FPS),
                "-pix_fmt","yuv420p","-threads","4","-movflags","+faststart"]
        if args.audio:
            fade = min(.6, duration/4)
            cmd += ["-map","2:a:0","-af",
                    f"volume={args.volume},afade=t=in:st=0:d={fade},afade=t=out:st={duration-fade}:d={fade},alimiter=limit=0.95",
                    "-c:a","aac","-b:a","160k","-ar","48000"]
        else:
            cmd += ["-an"]
        run(cmd + [tmp])
        qc = inspect_video(tmp, duration, bool(args.audio))
        contact_sheet(tmp, duration, temp/"qc.png", temp)
        # Stage on final filesystem; refuse to overwrite an existing publication.
        for src, dst in ((tmp, target), (temp/"qc.png", preview)):
            publish_new(src, dst)
        return {"status":"rendered","video":target.name,"preview":preview.name,
                "mode":"scroll" if scrolling else "still", **qc}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path, help="One image or a directory of images")
    p.add_argument("--output", type=Path, required=True, help="Output directory")
    p.add_argument("--recursive", action="store_true")
    p.add_argument("--audio", type=Path, help="User-owned or licensed local audio")
    p.add_argument("--volume", type=float, default=.35, help="Audio gain multiplier (0–1)")
    p.add_argument("--seconds", type=float, help="Override duration (4–90 seconds)")
    p.add_argument("--theme", choices=["ink","paper"], default="ink")
    p.add_argument("--brand", default="", help="Optional authorized display name")
    p.add_argument("--font", type=Path, help="Optional font with glyphs for your brand")
    args = p.parse_args()
    if not all(shutil.which(x) for x in ("ffmpeg","ffprobe")):
        p.error("Install FFmpeg and ensure ffmpeg and ffprobe are on PATH.")
    if args.seconds is not None and not 4 <= args.seconds <= 90:
        p.error("--seconds must be between 4 and 90")
    if not 0 <= args.volume <= 1:
        p.error("--volume must be between 0 and 1")
    if args.audio and not args.audio.is_file():
        p.error("Audio file not found")
    if args.font and not args.font.is_file():
        p.error("Font file not found")
    if not args.input.exists():
        p.error("Input not found")
    args.output.mkdir(parents=True, exist_ok=True)
    if args.input.is_file():
        files = [args.input] if args.input.suffix.lower() in EXTS else []
    else:
        if args.input.resolve() == args.output.resolve():
            p.error("Input and output directories must be different")
        glob = args.input.rglob("*") if args.recursive else args.input.glob("*")
        files = sorted((x for x in glob if x.is_file() and not x.is_symlink()
                        and x.suffix.lower() in EXTS and x.resolve() != args.output.resolve()
                        and args.output.resolve() not in x.resolve().parents), key=lambda x: str(x))
    if not files:
        p.error("No supported screenshots found (PNG/JPG/JPEG/WebP)")
    audio_hash = digest(args.audio) if args.audio else None
    seen, results = set(), []
    for source in files:
        # The manifest is local; only report basename, not machine-specific paths.
        entry = {"source":source.name}
        try:
            sh = digest(source)
            if sh in seen:
                entry["status"] = "duplicate"
            else:
                entry.update(render(source,args.output,args,sh,audio_hash))
                seen.add(sh)
        except Exception as e:
            entry.update(status="failed", error=str(e))
        results.append(entry)
        print(json.dumps(entry, ensure_ascii=False), flush=True)
    report = {"version":VERSION,"results":results}
    report_path = args.output/"manifest.json"
    tmp_report = args.output/".manifest.tmp"
    tmp_report.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    tmp_report.replace(report_path)
    return 1 if any(x["status"]=="failed" for x in results) else 0


if __name__ == "__main__":
    sys.exit(main())
