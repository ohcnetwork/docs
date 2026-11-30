#!/usr/bin/env python3
"""Swap a pull request's videos for their YouTube embeds, in a checkout of the PR's branch.

For every video of that PR that has a YouTube id in uploads.json, it replaces the page's
<video>...</video> block with a youtube-nocookie iframe (16:10, full width on a phone), and
removes the .mp4, the .vtt and the poster image with git rm (the poster only when no other page
uses it). It stages the pages and prints what it changed. It does not commit, build or push.

Usage:
  embed.py <uploads.json> <checkout> <pr> [--fake-ids]     --fake-ids tries it before any upload
  embed.py --replace <old id> <new id> <checkout>           point the one embed of a video at its
                                                            new upload (a re-recorded video)
"""
import json
import os
import re
import subprocess
import sys
import urllib.parse

ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def iframe(vid, title):
    t = title.replace('"', "&quot;")
    return (
        "<iframe\n"
        f'  src="https://www.youtube-nocookie.com/embed/{vid}"\n'
        f'  title="{t}"\n'
        '  width="720"\n'
        '  height="450"\n'
        "  style={{maxWidth: '100%', height: 'auto', aspectRatio: '16 / 10', border: 0}}\n"
        '  allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"\n'
        '  referrerPolicy="strict-origin-when-cross-origin"\n'
        "  allowFullScreen\n"
        "></iframe>"
    )


def replace(old, new, co):
    if not (ID.match(old) and ID.match(new)):
        sys.exit("both ids must be YouTube ids (11 characters)")
    hits = subprocess.run(["git", "-C", co, "grep", "-l", "-F", f"embed/{old}"], capture_output=True, text=True).stdout.split()
    if len(hits) != 1:
        sys.exit(f"expected one page that embeds {old}, found {len(hits)}: {hits}")
    page = os.path.join(co, hits[0])
    text = open(page).read()
    if text.count(f"embed/{old}") != 1:
        sys.exit(f"{hits[0]} embeds {old} more than once")
    open(page, "w").write(text.replace(f"embed/{old}", f"embed/{new}"))
    subprocess.run(["git", "-C", co, "add", hits[0]], check=True)
    print(json.dumps({"page": hits[0], "old": old, "new": new}))


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "--replace":
        return replace(sys.argv[2], sys.argv[3], sys.argv[4])
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    uploads, co, pr = sys.argv[1], sys.argv[2], int(sys.argv[3])
    fake = "--fake-ids" in sys.argv
    items = [u for u in json.load(open(uploads)) if u["pr"] == pr]
    removed, changed, skipped = [], set(), []
    for u in items:
        vid = u.get("youtube_id") or (f"FAKEID{u['order']:05d}" if fake else None)
        if not vid:
            skipped.append(u["mp4"])
            continue
        page = os.path.join(co, u["page"])
        text = open(page).read()
        web = "/" + u["mp4"][len("static/"):] if u["mp4"].startswith("static/") else "/" + u["mp4"]
        forms = (web, urllib.parse.quote(web))
        blocks = [b for b in re.findall(r"<video\b.*?</video>", text, re.S) if any(f in b for f in forms)]
        if len(blocks) != 1:
            sys.exit(f"{u['page']}: expected one <video> block for {web}, found {len(blocks)}")
        block = blocks[0]
        poster = re.search(r'\bposter="([^"]+)"', block)
        title = u["title"].rsplit(" | ", 1)[0]
        text = text.replace(block, iframe(vid, title))
        open(page, "w").write(text)
        changed.add(u["page"])
        for f in (u["mp4"], u.get("vtt")):
            if f and os.path.exists(os.path.join(co, f)):
                subprocess.run(["git", "-C", co, "rm", "-q", f], check=True)
                removed.append(f)
        if poster:
            pweb = urllib.parse.unquote(poster.group(1))
            pfile = "static" + pweb
            refs = subprocess.run(["git", "-C", co, "grep", "-l", "-F", "-e", pweb, "-e", poster.group(1), "--", "versioned_docs", "docs", "src"],
                                  capture_output=True, text=True).stdout.split()
            if not refs and os.path.exists(os.path.join(co, pfile)):
                subprocess.run(["git", "-C", co, "rm", "-q", pfile], check=True)
                removed.append(pfile)
    if changed:
        subprocess.run(["git", "-C", co, "add", *sorted(changed)], check=True)
    print(json.dumps({"pr": pr, "pages": len(changed), "removed": len(removed), "skipped": skipped}))


if __name__ == "__main__":
    main()
