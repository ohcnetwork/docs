#!/usr/bin/env python3
"""Swap the hidden video markers in a docs checkout for their YouTube embeds.

A page that will play a video carries a marker where the embed goes (see manifest.py):

  {/* video: /media/<domain>/<module>/<slug>.mp4 (YouTube embed follows in a later PR) */}

For every marker whose video has a YouTube id in uploads.json, this replaces the marker with a
youtube-nocookie iframe (16:10, full width on a phone), titled with the page title, the same
markup as the pages on main. It skips a video YouTube removed, and lists markers that still wait for
an upload. It stages the pages it changed and prints what it did. It does not commit, build or push.
Videos are never in the repository, so there are no video files to remove.

Usage:
  embed.py <uploads.json> <checkout> [--pr N] [--fake-ids] [--dry]
                                       --pr N     only the videos manifest.py found in pull request N
                                       --fake-ids try it before any upload, in a throwaway worktree
                                       --dry      change nothing; print what it would do
  embed.py --replace <old id> <new id> <checkout>
                                       point the one embed of a video at its new upload
                                       (a re-recorded video)
"""
import argparse
import json
import os
import re
import subprocess
import sys

ID =re.compile(r"^[A-Za-z0-9_-]{11}$")
MARKER = re.compile(r"\{/\*\s*video:\s*(/\S+?\.mp4)(?:\s[^*]*)?\*/\}")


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
    argv = sys.argv[1:]
    if argv and argv[0] == "--replace":
        if len(argv) != 4:
            sys.exit(__doc__)
        return replace(argv[1], argv[2], argv[3])
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument("uploads")
    ap.add_argument("checkout")
    ap.add_argument("--pr", type=int)
    ap.add_argument("--fake-ids", action="store_true")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    uploads, co, pr, fake, dry = a.uploads, a.checkout, a.pr, a.fake_ids, a.dry
    entries = {}
    for u in json.load(open(uploads)):
        web = u.get("marker") or ("/" + u["mp4"][len("static/"):] if u["mp4"].startswith("static/") else "/" + u["mp4"])
        if pr is None or u.get("pr") == pr:
            entries[web] = u

    files = subprocess.run(["git", "-C", co, "ls-files", "--", "versioned_docs", "docs"], check=True, capture_output=True, text=True).stdout.split()
    embedded, waiting, removed, unknown, changed = [], [], [], [], []
    for rel in files:
        if not rel.endswith((".md", ".mdx")):
            continue
        page = os.path.join(co, rel)
        text = open(page).read()
        if "video:" not in text:
            continue
        new = text
        for mk in MARKER.finditer(text):
            web = mk.group(1)
            u = entries.get(web)
            if not u:
                if pr is None:
                    unknown.append(f"{rel}: {web}")
                continue
            if u.get("removed_at"):
                removed.append(f"{rel}: {web} ({u.get('youtube_id')}, removed {u['removed_at']})")
                continue
            vid = u.get("youtube_id") or (f"FAKEID{u['order']:05d}" if fake else None)
            if not vid:
                waiting.append(f"{rel}: {web}")
                continue
            new = new.replace(mk.group(0), iframe(vid, u["title"].rsplit(" | ", 1)[0]), 1)
            embedded.append(f"{rel}: {web} -> {vid}")
        if new != text:
            changed.append(rel)
            if not dry:
                open(page, "w").write(new)
    if changed and not dry:
        subprocess.run(["git", "-C", co, "add", *changed], check=True)
    print(json.dumps({"pr": pr, "dry": dry, "pages": len(changed), "embedded": len(embedded), "waiting_for_upload": waiting,
                      "removed_by_youtube": removed, "no_entry_in_uploads_json": unknown}, indent=1))


if __name__ == "__main__":
    main()
