#!/usr/bin/env python3
"""Make the YouTube thumbnail of a documentation video: 1280x720 JPG, under 2 MB.

The look was set by the product team on 30 November 2026: a light grey background, the module
name in green capitals and the task title in large type on the left, a "CARE 3.1" pill under it,
and the flow's result screen on the right with rounded corners and a soft shadow, running off the
right edge. It is rendered from HTML by the system Chrome, headless; nothing is installed.

The screen is a settled frame near the end of the video (the result of the flow), taken from the
video that is uploaded, so it shows nothing the video does not: the blurred video when one was
blurred after YouTube removed it. The kit's cursor is found and removed: it is patched from an
earlier frame where the same spot shows without it, or filled in from around it.

Usage:
  thumbnail.py <video.mp4> -o <out.jpg> --title "Register a patient" --module "Patient"
               [--at 55.2] [--frame shot.png] [--version 3.1] [--chrome <path>] [--keep]
  thumbnail.py --uploads uploads.json --order 2 -o <out.jpg>      title, module and video from the list

  --at       take the frame at this time (seconds) instead of the last settled screen
  --frame    use this image instead of a video frame (blurred already when the video is)
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
LIMIT = 2_000_000

# The kit's cursor (assets/recording/pointer.ts), drawn the same way to find it in a frame.
CURSOR_SVG = ('<svg width="24" height="24" viewBox="0 0 24 24" fill="none" style="filter:drop-shadow(0 1px 2px rgba(0,0,0,.45))">'
              '<path d="M5 2.5 L5 19 L9.2 15.1 L11.9 21.2 L14.9 19.9 L12.2 13.9 L18 13.6 Z" fill="#fff" stroke="#111" '
              'stroke-width="1.2" stroke-linejoin="round"/></svg>')
FOUND = 0.3  # find_rect score: 0 is a perfect match; a frame without the cursor scores about 0.5

PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><style>
html,body{{margin:0}}
body{{width:1280px;height:720px;background:#eef1f4;font-family:-apple-system,Helvetica,Arial,sans-serif;overflow:hidden;position:relative}}
#col{{position:absolute;left:64px;top:0;bottom:0;width:440px;display:flex;flex-direction:column;justify-content:center}}
#module{{font-size:24px;font-weight:700;letter-spacing:3px;color:#0d7d5f;text-transform:uppercase}}
#title{{font-size:84px;font-weight:800;line-height:1.02;color:#111827;margin-top:18px;overflow-wrap:normal}}
#pill{{margin-top:36px;display:inline-block;width:max-content;background:#111827;color:#fff;font-size:24px;font-weight:700;padding:10px 20px;border-radius:10px}}
#shot{{position:absolute;left:540px;top:110px;width:820px;border-radius:14px;box-shadow:0 24px 60px rgba(0,0,0,.25)}}
</style></head><body>
<div id="col"><div id="module">{module}</div><div id="title">{title}</div><div id="pill">CARE {version}</div></div>
<img id="shot" src="{shot}">
<script>
// Fit the title to the 440 px column: shrink step by step to 60 px on two lines, then allow three.
(function () {{
  var t = document.getElementById('title');
  function lines() {{ return Math.round(t.getBoundingClientRect().height / (parseFloat(t.style.fontSize) * 1.02)); }}
  function fits(max) {{ return t.scrollWidth <= 440 && lines() <= max; }}
  var s = 84;
  t.style.fontSize = s + 'px';
  while (s > 60 && !fits(2)) {{ s -= 4; t.style.fontSize = s + 'px'; }}
  while (s > 44 && !fits(3)) {{ s -= 4; t.style.fontSize = s + 'px'; }}
}})();
</script>
</body></html>
"""


def run(cmd, **kw):
    if "input" not in kw:
        kw["stdin"] = subprocess.DEVNULL
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


def probe(path):
    j = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                        "-of", "json", path]).stdout)
    return int(j["streams"][0]["width"]), int(j["streams"][0]["height"]), float(j["format"]["duration"])


def settled_time(video, duration):
    """A moment in the last stretch where the screen does not change (the flow's result)."""
    err = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", video, "-vf", "freezedetect=n=0.002:d=0.5", "-map", "0:v", "-f", "null", "-"],
                         capture_output=True, text=True, stdin=subprocess.DEVNULL).stderr
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", err)]
    spans = [(s, ends[i] if i < len(ends) else duration) for i, s in enumerate(starts)]
    spans = [(s, e) for s, e in spans if e - s >= 0.8 and s < duration - 0.3]
    if not spans:
        return max(0.0, duration - 1.0)
    s, e = spans[-1]
    return max(s + 0.2, e - min(1.0, (e - s) / 2))


def raw_frame(video, t, W, H):
    data = run(["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]).stdout
    if len(data) < W * H * 3:
        return None
    return bytearray(data[:W * H * 3])


def cursor_template(chrome, work):
    page = os.path.join(work, "cursor.html")
    open(page, "w").write(f'<html><body style="margin:0;background:#fafafa"><div style="position:absolute;left:0;top:0">{CURSOR_SVG}</div></body></html>')
    shot = os.path.join(work, "cursor.png")
    chrome_shot(chrome, page, shot, work, 400, 300)
    pgm = os.path.join(work, "cursor.pgm")
    run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", shot, "-vf", "crop=22:24:2:1,format=gray", "-update", "1", pgm])
    return pgm


def find_cursors(inputs, vf_pre, template, area=None):
    """Cursor box (x, y, w, h) or None for each frame of an ffmpeg input, in order. `area` (x0, y0, x1, y1)
    limits the search, which is slow over a whole frame."""
    limit = f":xmin={area[0]}:ymin={area[1]}:xmax={area[2]}:ymax={area[3]}" if area else ""
    err = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", *inputs, "-vf",
                          f"{vf_pre}format=gray,find_rect=object={template}:threshold=0.99:mipmaps=1{limit},metadata=print",
                          "-f", "null", "-"], capture_output=True, text=True, stdin=subprocess.DEVNULL).stderr
    found = {}
    parts = re.split(r"frame:(\d+)\s+pts:", err)
    for idx, block in zip(parts[1::2], parts[2::2]):
        m = {k: float(v) for k, v in re.findall(r"lavfi\.rect\.(x|y|w|h|score)=([\d.]+)", block)}
        if "score" in m and m["score"] <= FOUND:
            found[int(idx)] = (int(m["x"]), int(m["y"]), int(m.get("w", 22)), int(m.get("h", 24)))
    n = max([int(i) for i in parts[1::2]], default=-1) + 1
    return [found.get(i) for i in range(n)]


def find_cursor(img_png, template):
    found = find_cursors(["-i", img_png], "", template)
    return found[0] if found else None


def save_png(raw, W, H, path):
    run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-", "-update", "1", path], input=bytes(raw))


def ring_diff(a, b, W, H, box, ring=8):
    """Mean difference of the pixels around box (not inside it) between frames a and b."""
    x0, y0, x1, y1 = box
    X0, Y0, X1, Y1 = max(0, x0 - ring), max(0, y0 - ring), min(W, x1 + ring), min(H, y1 + ring)
    total = n = 0
    for y in range(Y0, Y1):
        for x in range(X0, X1):
            if x0 <= x < x1 and y0 <= y < y1:
                continue
            i = (y * W + x) * 3
            total += abs(a[i] - b[i]) + abs(a[i + 1] - b[i + 1]) + abs(a[i + 2] - b[i + 2])
            n += 3
    return total / n if n else 999


def is_cursor(frame, W, H, x, y, template):
    """find_rect also likes some text. The kit's cursor is a white arrow with a dark outline: where the
    template is dark the frame must be dark, and where it is white the frame must be light."""
    data = open(template, "rb").read()
    head = data.split(maxsplit=4)
    tw, th = int(head[1]), int(head[2])
    pix = data[len(data) - tw * th:]
    dark, light = [], []
    for j in range(th):
        for i in range(tw):
            v = pix[j * tw + i]
            if (v < 90 or v > 235) and 0 <= x + i < W and 0 <= y + j < H:
                k = ((y + j) * W + x + i) * 3
                lum = (frame[k] * 3 + frame[k + 1] * 6 + frame[k + 2]) / 10
                (dark if v < 90 else light).append(lum)
    if not dark or not light:
        return False
    d, l = sum(dark) / len(dark), sum(light) / len(light)
    return l > 200 and l - d > 110


def remove_cursor(video, t, W, H, png, template, work):
    """Patch the cursor out of the frame saved at png. Returns how."""
    c = find_cursor(png, template)
    if not c:
        return "no cursor found"
    x, y, w, h = c
    box = (max(0, x - 4), max(0, y - 4), min(W, x + w + 6), min(H, y + h + 8))  # the shadow falls below and right
    frame = raw_frame(video, t, W, H)
    if frame is not None and not is_cursor(frame, W, H, x, y, template):
        return f"no cursor found (a near match at {x},{y} is not the cursor)"
    t0 = max(0.0, t - 12)  # look back up to 12 s, 5 frames a second, for the same spot without the cursor
    if frame is not None and t - t0 > 0.2:
        ring = 8
        rx, ry = max(0, box[0] - ring), max(0, box[1] - ring)
        rw, rh = min(W, box[2] + ring) - rx, min(H, box[3] + ring) - ry
        inner = (box[0] - rx, box[1] - ry, box[2] - rx, box[3] - ry)
        here = bytearray(b"".join(frame[((ry + yy) * W + rx) * 3:((ry + yy) * W + rx + rw) * 3] for yy in range(rh)))
        span = ["-ss", f"{t0:.3f}", "-t", f"{t - t0 - 0.1:.3f}", "-i", video]
        cursors = find_cursors(span, "fps=5,", template, (max(0, x - 60), max(0, y - 60), min(W - 23, x + 60), min(H - 25, y + 60)))
        raw = run(["ffmpeg", "-nostdin", "-loglevel", "error", *span, "-vf", f"fps=5,crop={rw}:{rh}:{rx}:{ry}",
                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]).stdout
        size = rw * rh * 3
        crops = [raw[i:i + size] for i in range(0, len(raw) - size + 1, size)]
        for k in range(min(len(crops), len(cursors)) - 1, -1, -1):
            cand, cc = crops[k], cursors[k]
            if cc and not (cc[0] > box[2] + 8 or cc[0] + cc[2] < box[0] - 8 or cc[1] > box[3] + 8 or cc[1] + cc[3] < box[1] - 8):
                continue  # the cursor is still at or near that spot
            if ring_diff(here, cand, rw, rh, inner, ring) > 2.0:
                continue  # the screen around it changed
            for yy in range(inner[1], inner[3]):
                a = ((ry + yy) * W + box[0]) * 3
                frame[a:a + (box[2] - box[0]) * 3] = cand[(yy * rw + inner[0]) * 3:(yy * rw + inner[2]) * 3]
            save_png(frame, W, H, png)
            return f"cursor at {x},{y} patched from {t0 + k / 5:.1f} s"
    run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", png, "-vf", f"delogo=x={box[0]}:y={box[1]}:w={box[2] - box[0]}:h={box[3] - box[1]}",
         "-update", "1", png + ".tmp.png"])
    os.replace(png + ".tmp.png", png)
    return f"cursor at {x},{y} filled in from around it (check the spot)"


def chrome_shot(chrome, page, out, work, w=1280, h=720):
    # A fresh profile for every run: never the user's own, and never one a previous run still holds.
    profile = tempfile.mkdtemp(prefix="chrome-", dir=work)
    p = subprocess.run([chrome, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--no-first-run",
                        "--no-default-browser-check", f"--user-data-dir={profile}", "--virtual-time-budget=3000",
                        f"--window-size={w},{h}", f"--screenshot={out}", "file://" + page],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    # Chrome can exit with an error while shutting down after the screenshot is written; the file decides.
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        sys.exit(f"Chrome could not render {page} (exit {p.returncode}): {p.stderr[-600:]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("video", nargs="?")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--title")
    ap.add_argument("--module", default="")
    ap.add_argument("--version", default="3.1")
    ap.add_argument("--at", type=float)
    ap.add_argument("--frame")
    ap.add_argument("--uploads")
    ap.add_argument("--order", type=int)
    ap.add_argument("--chrome", default=os.environ.get("EZ_CHROME", CHROME))
    ap.add_argument("--keep", action="store_true", help="keep the HTML and frame next to the output")
    a = ap.parse_args()

    if a.uploads:
        entry = next(o for o in json.load(open(a.uploads)) if o["order"] == a.order)
        a.video = a.video or (entry.get("blurred_file") if entry.get("blur") else entry.get("src_mp4"))
        a.title = a.title or entry.get("thumb_title") or entry["title"].rsplit(" | ", 1)[0]
        a.module = a.module or entry.get("module", "")
        a.version = entry.get("version", a.version)
    if not a.title or not (a.video or a.frame):
        sys.exit("need a video (or --frame) and a --title")
    if not os.path.exists(a.chrome):
        sys.exit(f"no Chrome at {a.chrome}; pass --chrome")

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    work = tempfile.mkdtemp(prefix=".ez-thumb-", dir=os.path.dirname(os.path.abspath(a.out)))
    try:
        shot = os.path.join(work, "shot.png")
        note = ""
        if a.frame:
            shutil.copy(a.frame, shot)
        else:
            W, H, duration = probe(a.video)
            t = a.at if a.at is not None else settled_time(a.video, duration)
            run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", a.video, "-frames:v", "1", "-update", "1", shot])
            note = f"frame at {t:.2f} s; " + remove_cursor(a.video, t, W, H, shot, cursor_template(a.chrome, work), work)
        page = os.path.join(work, "thumb.html")
        open(page, "w", encoding="utf-8").write(PAGE.format(module=html.escape(a.module), title=html.escape(a.title),
                                                            version=html.escape(a.version), shot="shot.png"))
        png = os.path.join(work, "thumb.png")
        chrome_shot(a.chrome, page, png, work)
        for q in (2, 3, 5, 8):
            run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", png, "-vf", "scale=1280:720", "-q:v", str(q), "-update", "1", a.out])
            if os.path.getsize(a.out) < LIMIT:
                break
        size = os.path.getsize(a.out)
        if a.keep:
            keep = os.path.splitext(a.out)[0]
            shutil.copy(page, keep + ".html")
            shutil.copy(shot, os.path.join(os.path.dirname(os.path.abspath(a.out)), "shot.png"))
        print(json.dumps({"out": a.out, "bytes": size, "under_2MB": size < LIMIT, "note": note}))
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
