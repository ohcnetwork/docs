#!/usr/bin/env python3
"""Convert PNG screenshots under static/media/ to WebP and point the pages at them.

Each PNG becomes a WebP next to it: at most 1440 pixels wide (wider ones are scaled down,
keeping the aspect ratio), lossy at quality 85 with sharp colour conversion, no metadata. The
PNG is deleted, and every page that links to /media/<path>.png is changed to /media/<path>.webp.
At 1440 pixels the text in a screenshot stays sharp on a high-density screen, and the file is
about 40% of the PNG captured at 2880 pixels.

Usage:
  python3 -I scripts/webp.py [--repo .] [--rewrite DIR ...] [--dry-run] [PATH ...]

  PATH       files or folders under static/media/ (default: all of static/media/)
  --rewrite  folders whose .md/.mdx pages to update (default: versioned_docs docs i18n blog src)

Needs cwebp (brew install webp). Run it again at any time: PNGs that are already converted are
gone, so it only converts new ones. A PNG copied in for a re-shot screenshot replaces the WebP
of the same name.
"""
import argparse
import concurrent.futures
import os
import re
import shutil
import struct
import subprocess
import sys

MAX_WIDTH = 1440
CWEBP = ["-quiet", "-q", "85", "-sharp_yuv", "-m", "6", "-metadata", "none"]
PAGE_DIRS = ("versioned_docs", "docs", "i18n", "blog", "src")
PAGE_EXT = (".md", ".mdx")


def die(msg):
    sys.exit(f"webp.py: {msg}")


def png_width(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        die(f"{path} is not a PNG")
    return struct.unpack(">I", head[16:20])[0]


def pngs(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in sorted(files):
                    if f.lower().endswith(".png"):
                        yield os.path.join(root, f)
        elif p.lower().endswith(".png") and os.path.isfile(p):
            yield p
        elif not os.path.exists(p):
            die(f"{p}: no such file or folder")


def convert(png):
    # A WebP of the same name is replaced: the PNG beside it is a newer shot of the same step.
    out = os.path.splitext(png)[0] + ".webp"
    resize = ["-resize", str(MAX_WIDTH), "0"] if png_width(png) > MAX_WIDTH else []
    r = subprocess.run(["cwebp", *CWEBP, *resize, png, "-o", out], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out):
        die(f"cwebp failed on {png}: {r.stderr.strip()}")
    before, after = os.path.getsize(png), os.path.getsize(out)
    os.remove(png)
    return png, out, before, after


def pages(dirs):
    for d in dirs:
        for root, sub, files in os.walk(d):
            sub[:] = [s for s in sub if s not in ("node_modules", ".docusaurus", "build")]
            for f in files:
                if f.endswith(PAGE_EXT):
                    yield os.path.join(root, f)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--rewrite", nargs="*")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("paths", nargs="*")
    a = ap.parse_args()
    if not shutil.which("cwebp"):
        die("cwebp is not installed (brew install webp)")
    repo = os.path.abspath(a.repo)
    media = os.path.join(repo, "static", "media")
    todo = list(pngs([os.path.abspath(p) for p in a.paths] or [media]))
    outside = [p for p in todo if not p.startswith(media + os.sep)]
    if outside:
        die(f"only files under static/media/ are converted; not {outside[0]}")
    if a.dry_run:
        print(f"{len(todo)} PNGs, {sum(map(os.path.getsize, todo)) / 2**20:.1f} MB, would be converted")
        return

    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 4) as pool:
        done = list(pool.map(convert, todo))

    # /media/<path>.png -> /media/<path>.webp wherever the WebP exists and the PNG does not.
    # Decided from the files on disk, so a run that stopped halfway is repaired by the next one.
    def swap(m):
        rel = m.group(1)[len("/media/"):]
        webp, png = os.path.join(media, rel + ".webp"), os.path.join(media, rel + ".png")
        return m.group(1) + ".webp" if os.path.exists(webp) and not os.path.exists(png) else m.group(0)

    pat = re.compile(r"(?<![\w.-])(/media/[A-Za-z0-9._/-]+?)\.png(?![\w.-])")
    dirs = [os.path.join(repo, d) for d in (a.rewrite or PAGE_DIRS)]
    changed = 0
    for page in pages([d for d in dirs if os.path.isdir(d)]):
        text = open(page, encoding="utf-8").read()
        new = pat.sub(swap, text)
        if new != text:
            open(page, "w", encoding="utf-8").write(new)
            changed += 1
    before = sum(d[2] for d in done)
    after = sum(d[3] for d in done)
    print(f"converted {len(done)} PNGs: {before / 2**20:.1f} MB -> {after / 2**20:.1f} MB "
          f"({100 * after / max(before, 1):.0f}%); {changed} pages updated")


if __name__ == "__main__":
    main()
