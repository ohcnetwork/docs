#!/usr/bin/env python3
"""Blur personal details in a finished video, for a video that YouTube removed.

Videos are not blurred by default: since 4 December 2026 every name and number on camera is
invented. When YouTube removes a video and keeps it removed after an appeal, and the user decides
to publish it again blurred, re-record it with EZ_BLUR=1 (assets/recording/blur.ts), or blur the
finished video with this script (upload_queue.py prepare --blur runs it). It reads sampled frames with on-device OCR (ocr.swift, macOS Vision), finds what
must not be shown, and blurs those areas for as long as they are on screen, in one ffmpeg pass.
The audio is copied and the timing does not change, so the subtitles still fit.

What it blurs:
  names        every name in --names files (and --personas), whole or a first or last name alone,
               and the names the video shows next to an avatar with their initials or under a
               Name label, which it learns and then blurs wherever they appear
  contact      phone numbers, e-mail addresses, the value under an Address, PIN code, Location,
               Phone or Emergency contact label
  ids          ABHA numbers and addresses, Aadhaar-style numbers, hospital card numbers, MRNs,
               any run of 5 or more digits, dates of birth, a year alone, QR codes and barcodes, values under
               Password, Token or API key labels, long random-looking strings
  images       faces, and areas that look like a photo or a clinical image rather than flat UI
  boxes        anything you add with --box, for what OCR cannot see

Then it checks its own work: it reads the blurred video again at the frames half-way between
the samples, blurs anything it still finds, and reports what is left. Look at the contact sheet
it writes before the video is uploaded.

Usage:
  blur.py <in.mp4> -o <out.mp4> [--names names.txt] [--personas ~/.ezhuthachan/personas.md]
          [--box 12-20:100,200,300,80] [--box 0-end:x,y,w,h] [--every 0.5] [--pad 8]
          [--sheet out-sheet.png] [--dry-run] [--no-photos] [--no-label-values]

  --names       a text file, one name per line (# starts a comment). Use the cast of the video.
  --personas    reads the names in the "Patients" table(s) of the personas file.
  --box         t0-t1:x,y,w,h in video pixels; t as seconds or m:ss, t1 may be "end".
  --dry-run     find and write the regions file and sheet (outlined on the original), no video.

Writes <out>.regions.json (every blurred area with its time, kind and the text that caused it),
<out>-sheet.png and <out>-sheet.txt (the sheet's index). The text in those files is the invented
data from the video; keep them in the session, not in a pull request.

Needs ffmpeg, ffprobe and the Xcode command line tools (swiftc). Compiles ocr.swift once into
~/.ezhuthachan/bin/ez-ocr (EZ_OCR_BIN overrides).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OCR_SRC = os.path.join(HERE, "ocr.swift")
OCR_BIN = os.environ.get("EZ_OCR_BIN") or os.path.expanduser("~/.ezhuthachan/bin/ez-ocr")
SHRINK = 8  # the blur: the frame shrunk 8 times and scaled back up; 12 px text becomes a smudge

# Labels whose value (on the same line, to the right, or the lines under them) is personal.
LABELS = [
    ("name", r"(full |patient |first |last |middle |father'?s? |mother'?s? |spouse'?s? |guardian'?s? )?name"),
    ("contact", r"[\w&'/ -]{0,30}\baddress\b[\w&'/ -]{0,30}"),
    ("contact", r"(phone|mobile|contact|telephone)( number| no\.?)?|emergency contact( number| name)?|contact (number|details)"),
    ("contact", r"e-?mail( address)?"),
    ("contact", r"pin ?code|pincode|postal code|zip( code)?"),
    ("contact", r"location|route to home"),
    ("ids", r"(date of birth|dob|birth date|d\.o\.b\.?|year of birth)( ?/ ?age)?( ?\(yyyy\))?"),
    ("ids", r"(hospital card|mrn|uhid|patient id|ip|op|registration|medical record|health id|national id|passport)( number| no\.?| id)?"),
    ("ids", r"abha( number| address| id)?|aadhaa?r( number| no\.?)?"),
    ("ids", r"password|new password|confirm password|current password|token|api key|secret|otp|access key"),
]
LABEL_RES = [(k, re.compile(r"^\s*(?:" + p + r")\s*[*:]?\s*$", re.I)) for k, p in LABELS]
LABEL_PREFIX_RES = [(k, re.compile(r"^\s*(?:" + p + r")\s*[*:]\s*(?P<v>\S.*)$", re.I)) for k, p in LABELS]

PATTERNS = [
    ("ids", re.compile(r"\b\d{2}-\d{4}-\d{4}-\d{4}\b")),                         # ABHA number
    ("ids", re.compile(r"\b[\w.]+@(?:abdm|sbx)\b", re.I)),                        # ABHA address
    ("contact", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),                      # e-mail
    ("contact", re.compile(r"(?:\+\d{1,3}[\s-]?)?\(?\d{2,5}\)?(?:[\s-]?\d){6,}")),  # phone, Aadhaar
    ("ids", re.compile(r"\b\d{5,}\b")),                                            # long numbers, typed digits
    ("ids", re.compile(r"\b[A-Z]{2,6}[-/]?\d{4,}\b")),                              # card numbers, MRNs
    ("ids", re.compile(r"\b\d{1,2}[\s/.-](?:[A-Za-z]{3,9}|\d{1,2})[\s/.-]\d{4}\s*\(\s*\d+\s*y", re.I)),  # DOB with age
    ("ids", re.compile(r"^\s*(?:19|20)\d{2}\s*$")),                                 # a year alone: a typed year of birth
    ("ids", re.compile(r"\beyJ[\w-]{10,}(?:\.[\w-]+)*")),                         # JWT
    ("ids", re.compile(r"\b(?=[\w-]*\d)(?=[\w-]*[a-z])(?=[\w-]*[A-Z])[\w-]{24,}\b")),  # random-looking key
]


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL, **kw)


def probe(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
               "-of", "json", path]).stdout
    j = json.loads(out)
    s = j["streams"][0]
    return int(s["width"]), int(s["height"]), float(j["format"]["duration"])


def ocr_bin():
    if os.path.exists(OCR_BIN) and os.path.getmtime(OCR_BIN) >= os.path.getmtime(OCR_SRC):
        return OCR_BIN
    os.makedirs(os.path.dirname(OCR_BIN), exist_ok=True)
    print(f"compiling {OCR_SRC} -> {OCR_BIN} (once; takes a few minutes the first time)", file=sys.stderr)
    subprocess.run(["swiftc", "-O", OCR_SRC, "-o", OCR_BIN], check=True, stdin=subprocess.DEVNULL)
    return OCR_BIN


def frames_grid(video, start, step, duration, folder, prefix):
    """One PNG every `step` seconds from `start`, in one ffmpeg pass. Returns [(t, path)]."""
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", f"{start:.3f}", "-i", video, "-vf", f"fps=1/{step}",
                    "-start_number", "0", os.path.join(folder, f"{prefix}%05d.png")], check=True, stdin=subprocess.DEVNULL)
    out = []
    i = 0
    while True:
        p = os.path.join(folder, f"{prefix}{i:05d}.png")
        t = start + i * step
        if not os.path.exists(p) or t >= duration - 0.02:
            break
        out.append((round(t, 3), p))
        i += 1
    return out


def ocr(frames):
    """Run the Vision helper over the frames, in batches. Returns {path: result}."""
    exe = ocr_bin()
    res = {}
    first = {}  # identical frames (a screen that does not change) are read once
    same = {}
    for _, p in frames:
        h = hashlib.sha1(open(p, "rb").read()).hexdigest()
        same[p] = first.setdefault(h, p)
    paths = sorted(set(same.values()))
    for i in range(0, len(paths), 40):
        out = run([exe, *paths[i:i + 40]]).stdout
        for line in out.splitlines():
            if line.strip():
                j = json.loads(line)
                res[j["file"]] = j
    return {p: res.get(q, {"lines": []}) for p, q in same.items()}


# ---------------------------------------------------------------- finding

def load_names(files, personas):
    names = []
    for f in files or []:
        for line in open(os.path.expanduser(f), encoding="utf-8"):
            line = line.split("#", 1)[0].strip()
            if line:
                names.append(line)
    if personas:
        section = None
        for line in open(os.path.expanduser(personas), encoding="utf-8"):
            if line.startswith("#"):
                section = line.strip("# \n").lower()
                continue
            if section and section.startswith("patient") and line.startswith("|"):
                cell = line.strip("|\n").split("|")[0].strip()
                if cell and cell.lower() not in ("name", "thing") and not set(cell) <= set("-: "):
                    names.append(cell)
    seen, out = set(), []
    for n in names:
        n = re.sub(r"^(dr|mr|mrs|ms)\.?\s+", "", n, flags=re.I).strip()
        if n and n.lower() not in seen:
            seen.add(n.lower())
            out.append(n)
    return out


def name_res(names, parts=True):
    res = []
    for n in names:
        res.append(re.compile(r"(?<!\w)" + r"\s+".join(map(re.escape, n.split())) + r"(?!\w)", re.I))
        if parts:
            for p in n.split():
                if len(p) >= 4:
                    res.append(re.compile(r"(?<!\w)" + re.escape(p) + r"(?!\w)", re.I))
    return res


def span_box(line, start, end):
    """The box of the characters start..end of an OCR line, from its word boxes."""
    xs = [w for w in line.get("words", []) if w[1] > start and w[0] < end]
    if not xs:
        return list(line["b"])
    x0 = min(w[2] for w in xs)
    y0 = min(w[3] for w in xs)
    x1 = max(w[2] + w[4] for w in xs)
    y1 = max(w[3] + w[5] for w in xs)
    return [x0, y0, x1 - x0, y1 - y0]


def label_kind(text):
    for k, r in LABEL_RES:
        if r.match(text):
            return k
    return None


DOB_LABEL = re.compile(r"birth|dob|d\.o\.b", re.I)


def values_of_label(label, lines):
    """Lines that hold the value of a label: under it (left-aligned) or to its right on the same row."""
    lx, ly, lw, lh = label["b"]
    lh = max(lh, 8)
    out = []
    below = []
    for ln in lines:
        if ln is label:
            continue
        x, y, w, h = ln["b"]
        cy = y + h / 2
        if ly - 0.3 * lh <= cy <= ly + lh * 1.3 and x >= lx + lw - 2 and x - (lx + lw) <= 14 * lh:
            out.append(ln)  # same row, to the right
        elif ly + lh * 0.6 <= y <= ly + lh * 3.2 and abs(x - lx) <= 3 * lh:
            below.append(ln)
    below.sort(key=lambda l: l["b"][1])
    if below:
        first = below[0]
        out.append(first)
        fx, fy, fw, fh = first["b"]
        # a date of birth can sit in separate day, month and year boxes on one row
        row = [] if not DOB_LABEL.search(label["t"]) else sorted((l for l in lines if l is not first and l is not label and abs((l["b"][1] + l["b"][3] / 2) - (fy + fh / 2)) <= 0.6 * fh
                      and l["b"][0] > fx), key=lambda l: l["b"][0])
        right = fx + fw
        for ln in row:
            if ln["b"][0] - right > 4 * lh or label_kind(ln["t"]):
                break
            out.append(ln)
            right = ln["b"][0] + ln["b"][2]
        # an address can wrap onto more lines
        prev = first
        for ln in below[1:]:
            if ln in out:
                continue
            if ln["b"][1] - (prev["b"][1] + prev["b"][3]) <= 0.6 * lh and abs(ln["b"][0] - fx) <= 2 * lh and label_kind(ln["t"]) is None:
                out.append(ln)
                prev = ln
            elif ln["b"][1] > prev["b"][1] + prev["b"][3]:
                break
    return out


NOT_A_NAME = re.compile(r"\b(enter|select|search|add|patient|name|phone|number|new|edit|save|cancel|details|home|list|all|none|no|"
                        r"the|of|and|for|by|with|hospital|clinic|ward|room|department|facility|care|general|today)\b", re.I)


def clean_name(text):
    """Drop what OCR adds around a name: a bullet or icon before it, a chevron after it, a title."""
    t = re.sub(r"^\W+\s*", "", text.strip())
    t = re.sub(r"(\s+(\W+|[a-z]))+$", "", t)
    t = re.sub(r"'s$", "", t)
    return re.sub(r"^(dr|mr|mrs|ms)\.?\s+", "", t, flags=re.I).strip()


def looks_like_name(text):
    t = clean_name(text)
    words = t.split()
    return 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Z][a-zA-Z'.-]+", w) for w in words) and not NOT_A_NAME.search(t)


def learn_names(results):
    """Names this video shows: next to an avatar with the person's initials ("DK" + "David Kumar"),
    or as the value of a Name label. They are then blurred wherever else they appear."""
    found = set()
    for res in results:
        lines = [l for l in res.get("lines", []) if l["t"].strip()]
        for av in lines:
            code = av["t"].strip()
            if not re.fullmatch(r"[A-Z]{2,3}", code):
                continue
            ax, ay, aw, ah = av["b"]
            for ln in lines:
                x, y, w, h = ln["b"]
                if ln is av or not (0 <= x - (ax + aw) <= 6 * ah) or abs((y + h / 2) - (ay + ah / 2)) > 1.5 * max(ah, h):
                    continue
                name = clean_name(ln["t"])
                words = name.split()
                if looks_like_name(name) and code[0] == words[0][0] and code[-1] in (words[-1][0], words[1][0]):
                    found.add(name)
        for ln in lines:
            if label_kind(ln["t"]) == "name":
                for v in values_of_label(ln, lines):
                    if looks_like_name(v["t"]):
                        found.add(clean_name(v["t"]))
    return sorted(found)


def find(result, names_re, photos=True, label_values=True):
    """Personal details on one frame: [(kind, box, text)]."""
    lines = [l for l in result.get("lines", []) if l["t"].strip()]
    dets = []
    for ln in lines:
        t = ln["t"]
        for kind, rx in PATTERNS:
            for m in rx.finditer(t):
                dets.append((kind, span_box(ln, m.start(), m.end()), m.group(0)))
        for rx in names_re:
            for m in rx.finditer(t):
                dets.append(("names", span_box(ln, m.start(), m.end()), m.group(0)))
        if label_values:
            for kind, rx in LABEL_PREFIX_RES:
                m = rx.match(t)
                if m:
                    dets.append((kind, span_box(ln, m.start("v"), m.end("v")), m.group("v")))
                    break
    if label_values:
        for ln in lines:
            kind = label_kind(ln["t"])
            if not kind:
                continue
            for v in values_of_label(ln, lines):
                if label_kind(v["t"]) is None and not v["t"].strip().endswith(":"):
                    dets.append((kind if kind != "name" else "names", list(v["b"]), v["t"]))
    for c in result.get("codes", []):
        dets.append(("ids", list(c["b"]), "code:" + c.get("kind", "")))
    for f in result.get("faces", []):
        dets.append(("images", list(f), "face"))
    if photos:
        for p in result.get("photos", []):
            dets.append(("images", list(p), "photo-like area"))  # a camera view can fill the screen
    return dets


# ---------------------------------------------------------------- regions

def iou(a, b):
    ax1, ay1, bx1, by1 = a[0] + a[2], a[1] + a[3], b[0] + b[2], b[1] + b[3]
    iw = max(0, min(ax1, bx1) - max(a[0], b[0]))
    ih = max(0, min(ay1, by1) - max(a[1], b[1]))
    inter = iw * ih
    u = a[2] * a[3] + b[2] * b[3] - inter
    return inter / u if u else 0


def union(a, b):
    x0, y0 = min(a[0], b[0]), min(a[1], b[1])
    x1, y1 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
    return [x0, y0, x1 - x0, y1 - y0]


def contains(a, b, slack=4):
    return a[0] - slack <= b[0] and a[1] - slack <= b[1] and a[0] + a[2] + slack >= b[0] + b[2] and a[1] + a[3] + slack >= b[1] + b[3]


def same_thing(d1, d2):
    (k1, b1, t1), (k2, b2, t2) = d1, d2
    if iou(b1, b2) >= 0.15:
        return True
    h = max(b1[3], b2[3], 8)
    if re.sub(r"\W", "", t1.lower()) == re.sub(r"\W", "", t2.lower()) and abs(b1[0] - b2[0]) <= 2 * h:
        return True  # the same text moved: a scroll
    if k1 == k2 and abs(b1[0] - b2[0]) <= 1.5 * h and abs((b1[1] + b1[3] / 2) - (b2[1] + b2[3] / 2)) <= 0.6 * h:
        return True  # text growing as it is typed
    return False


def regions_from(samples, step, duration):
    """samples: [(t, [det])] in time order. Returns merged regions [{t0,t1,b,kind,text}]."""
    regs = []
    for t, dets in samples:
        for k, b, txt in dets:
            regs.append({"t0": t - step, "t1": t + step, "b": b, "kind": k, "text": txt})
    for (ta, da), (tb, db) in zip(samples, samples[1:]):
        if tb - ta > 2.5 * step:
            continue
        # something that stays put is not a thing that moved, even if the same text shows elsewhere
        still_a = [any(iou(d1[1], d2[1]) >= 0.5 for d2 in db) for d1 in da]
        still_b = [any(iou(d1[1], d2[1]) >= 0.5 for d1 in da) for d2 in db]
        for d1, s1 in zip(da, still_a):
            for d2, s2 in zip(db, still_b):
                if s1 or s2:
                    continue
                if same_thing(d1, d2):
                    regs.append({"t0": ta, "t1": tb, "b": union(d1[1], d2[1]), "kind": d1[0], "text": d1[2]})
    for r in regs:
        r["t0"], r["t1"] = max(0.0, r["t0"]), min(duration, r["t1"])
    return merge(regs)


def merge(regs):
    regs = sorted(regs, key=lambda r: (r["t0"], r["b"][1], r["b"][0]))
    changed = True
    while changed:
        changed = False
        out = []
        for r in regs:
            for o in out:
                overlap = r["t0"] <= o["t1"] + 0.05 and o["t0"] <= r["t1"] + 0.05
                if not overlap:
                    continue
                o_covers = contains(o["b"], r["b"]) and o["t0"] <= r["t0"] + 0.05 and r["t1"] <= o["t1"] + 0.05
                r_covers = contains(r["b"], o["b"]) and r["t0"] <= o["t0"] + 0.05 and o["t1"] <= r["t1"] + 0.05
                if iou(o["b"], r["b"]) >= 0.5 or o_covers or r_covers:
                    if r_covers:
                        o["b"] = list(r["b"])
                    elif not o_covers:
                        o["b"] = union(o["b"], r["b"])
                    o["t0"], o["t1"] = min(o["t0"], r["t0"]), max(o["t1"], r["t1"])
                    if r["text"] not in o["text"].split(" | ") and len(o["text"]) < 120:
                        o["text"] += " | " + r["text"]
                    changed = True
                    break
            else:
                out.append(dict(r))
        regs = out
    return regs


def finish_boxes(regs, W, H, pad):
    for r in regs:
        x, y, w, h = r["b"]
        x0, y0 = max(0, int(x - pad)) & ~1, max(0, int(y - pad)) & ~1
        x1, y1 = min(W, int(x + w + pad + 1)), min(H, int(y + h + pad + 1))
        w2, h2 = max(2, (x1 - x0) & ~1), max(2, (y1 - y0) & ~1)
        r["b"] = [x0, y0, min(w2, (W - x0) & ~1), min(h2, (H - y0) & ~1)]
    return regs


def parse_t(s, duration):
    if s in ("end", ""):
        return duration
    if ":" in s:
        m, sec = s.split(":", 1)
        return int(m) * 60 + float(sec)
    return float(s)


def parse_box(spec, duration):
    m = re.match(r"^\s*([\d.:]+|start)?\s*-\s*([\d.:]+|end)\s*:\s*(\d+),(\d+),(\d+),(\d+)\s*$", spec)
    if not m:
        sys.exit(f"--box {spec!r}: expected t0-t1:x,y,w,h, for example 12-20:100,200,300,80 or 0-end:0,0,200,80")
    t0 = 0.0 if m.group(1) in (None, "start") else parse_t(m.group(1), duration)
    t1 = parse_t(m.group(2), duration)
    return {"t0": t0, "t1": t1, "b": [int(m.group(i)) for i in range(3, 7)], "kind": "boxes", "text": "--box " + spec}


# ---------------------------------------------------------------- rendering

def render(src, dst, regs, workdir, W, H):
    if not regs:
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", src, "-c", "copy", "-movflags", "+faststart", dst],
                       check=True, stdin=subprocess.DEVNULL)
        return
    n = len(regs)
    small = f"{max(2, W // SHRINK) // 2 * 2}:{max(2, H // SHRINK) // 2 * 2}"
    parts = [f"[0:v]split=2[base][tmp];[tmp]scale={small}:flags=area,gblur=sigma=1.5,scale={W}:{H}:flags=bicubic,split={n}" +
             "".join(f"[b{i}]" for i in range(n))]
    prev = "base"
    for i, r in enumerate(regs):
        x, y, w, h = r["b"]
        out = "vout" if i == n - 1 else f"v{i}"
        parts.append(f"[b{i}]crop={w}:{h}:{x}:{y}[c{i}]")
        parts.append(f"[{prev}][c{i}]overlay={x}:{y}:enable='between(t,{r['t0']:.3f},{r['t1']:.3f})'[{out}]")
        prev = out
    fg = os.path.join(workdir, "filter.txt")
    open(fg, "w").write(";\n".join(parts))
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", src, "-/filter_complex", fg,
                    "-map", "[vout]", "-map", "0:a?", "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", "-movflags", "+faststart", dst], check=True, stdin=subprocess.DEVNULL)


def sheet(video, regs, dst, workdir, duration, cols=3, max_tiles=30):
    """Frames of `video` at the regions' middles, each blurred area outlined in red, tiled."""
    mids = sorted((r["t0"] + r["t1"]) / 2 for r in regs)
    times = []
    for t in mids:
        if not times or t - times[-1] >= 1.0:
            times.append(min(t, duration - 0.05))
    if len(times) > max_tiles:
        k = len(times) / max_tiles
        times = [times[int(i * k)] for i in range(max_tiles)]
    if not times:
        times = [duration / 2]
    index = []
    for i, t in enumerate(times):
        active = [r for r in regs if r["t0"] <= t <= r["t1"]]
        boxes = ",".join(f"drawbox=x={r['b'][0]}:y={r['b'][1]}:w={r['b'][2]}:h={r['b'][3]}:color=red@0.9:t=3" for r in active)
        vf = (boxes + "," if boxes else "") + "scale=720:-2"
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-vf", vf, "-frames:v", "1", "-update", "1",
                        os.path.join(workdir, f"tile{i:03d}.png")], check=True, stdin=subprocess.DEVNULL)
        index.append(f"tile {i + 1} (row {i // cols + 1}, column {i % cols + 1}) at {t:.1f} s: " +
                     ("; ".join(f"{r['kind']} {r['text'][:60]!r}" for r in active) or "nothing blurred"))
    rows = (len(times) + cols - 1) // cols
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-framerate", "1", "-i", os.path.join(workdir, "tile%03d.png"),
                    "-vf", f"tile={cols}x{rows}:padding=8:margin=8:color=white", "-frames:v", "1", "-update", "1", dst],
                   check=True, stdin=subprocess.DEVNULL)
    open(os.path.splitext(dst)[0] + ".txt", "w").write("\n".join(index) + "\n")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--names", action="append", default=[])
    ap.add_argument("--personas")
    ap.add_argument("--box", action="append", default=[])
    ap.add_argument("--every", type=float, default=0.5, help="seconds between sampled frames (default 0.5)")
    ap.add_argument("--pad", type=int, default=8)
    ap.add_argument("--sheet")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-photos", action="store_true")
    ap.add_argument("--no-label-values", action="store_true")
    ap.add_argument("--no-name-parts", action="store_true", help="match only full names, not a first or last name alone")
    ap.add_argument("--keep", action="store_true", help="keep the frames folder")
    a = ap.parse_args()

    W, H, duration = probe(a.src)
    names = load_names(a.names, a.personas)
    if not names:
        print("warning: no names given (--names / --personas); only labels and avatars will find names", file=sys.stderr)
    base = os.path.splitext(a.out)[0]
    sheet_path = a.sheet or base + "-sheet.png"
    for d in (a.out, sheet_path):
        os.makedirs(os.path.dirname(os.path.abspath(d)), exist_ok=True)
    work = tempfile.mkdtemp(prefix=".ez-blur-", dir=os.path.dirname(os.path.abspath(a.out)) or ".")
    opts = dict(photos=not a.no_photos, label_values=not a.no_label_values)
    try:
        step = a.every
        frames = frames_grid(a.src, 0.0, step, duration, work, "a")
        res = ocr(frames)
        learned = [n for n in learn_names(res.values()) if n.lower() not in {x.lower() for x in names}]
        nres = name_res(names + learned, parts=not a.no_name_parts)
        samples = [(t, find(res[p], nres, **opts)) for t, p in frames]
        regs = regions_from(samples, step, duration)
        regs += [parse_box(b, duration) for b in a.box]
        regs = finish_boxes(merge(regs), W, H, a.pad)
        report = {"video": a.src, "names_given": len(names), "names_learned": learned, "every": step, "frames": len(frames), "pass1": len(regs)}

        if a.dry_run:
            sheet(a.src, regs, sheet_path, work, duration)
        else:
            render(a.src, a.out, regs, work, W, H)
            # Check: read the blurred video half-way between the samples, where motion could slip through.
            vframes = frames_grid(a.out, step / 2, step, duration, work, "b")
            vres = ocr(vframes)
            left = [(t, find(vres[p], nres, photos=False, label_values=False)) for t, p in vframes]
            left = [(t, d) for t, d in left if d]
            report["pass2_extra"] = 0
            if left:
                extra = finish_boxes(merge([{"t0": max(0, t - step), "t1": min(duration, t + step), "b": b, "kind": k, "text": x}
                                            for t, ds in left for k, b, x in ds]), W, H, a.pad)
                report["pass2_extra"] = len(extra)
                regs = merge(regs + extra)
                regs = finish_boxes(regs, W, H, 0)
                render(a.src, a.out, regs, work, W, H)
                vframes = frames_grid(a.out, step / 2, step, duration, work, "c")
                vres = ocr(vframes)
                left = [(t, find(vres[p], nres, photos=False, label_values=False)) for t, p in vframes]
                left = [(t, d) for t, d in left if d]
            report["left_after_check"] = [{"t": round(t, 2), "found": [(k, x) for k, _, x in d]} for t, d in left]
            sheet(a.out, regs, sheet_path, work, duration)

        kinds = {}
        for r in regs:
            kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
        report["regions"] = len(regs)
        report["by_kind"] = kinds
        report["sheet"] = sheet_path
        json.dump({"report": report, "regions": [{**r, "t0": round(r["t0"], 3), "t1": round(r["t1"], 3)} for r in regs]},
                  open(base + ".regions.json", "w"), indent=1)
        print(json.dumps(report, indent=1))
    finally:
        if a.keep:
            print("frames kept in", work, file=sys.stderr)
        else:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
