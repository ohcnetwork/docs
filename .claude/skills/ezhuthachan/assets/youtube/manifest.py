#!/usr/bin/env python3
"""Build the list of videos to upload to YouTube from the hidden video markers in docs pages.

Videos are never committed (9 December 2026). A page that will play a video carries a hidden
marker where the embed goes, directly under its Overview heading:

  {/* video: /media/<domain>/<module>/<slug>.mp4 (YouTube embed follows in a later PR) */}

The video itself stays in the session that made it. For each marker in the pages a pull request
(or a branch) changes, this finds the video and its subtitles by file name in the --videos folders,
and writes one entry: the YouTube title and description, the module (for the thumbnail), the page,
and its place in the version's sidebar, which is the playlist order. It reads git only; nothing is
changed there. embed.py later swaps each marker for its YouTube embed.

Usage:
  manifest.py --pr 150 [--pr ...] [--branch REF ...] --videos DIR [--videos DIR ...]
              -o <work>/uploads.json [--stage <work>] [--all-markers]
              [--mirror ~/.ezhuthachan/repos/docs.git] [--ref 'refs/ez/pr/{pr}']
              [--base refs/remotes/origin/main] [--version 3.1] [--site https://docs.ohc.network]
              [--version-path ''] [--hold /media/x/y.mp4]

  --pr        a pull request; its head is read from --ref in the mirror. Fetch it first, for example
              git -C <mirror> fetch origin +refs/pull/150/head:refs/ez/pr/150
  --branch    a branch or commit with no pull request yet. --mirror can be any clone or worktree of
              the docs repository, such as the session's own checkout, with --base set to a ref it has
  --videos    where the finished videos are, such as $S/media/narration/out: <slug>.mp4 and
              <slug>.vtt, or <domain>/<module>/<slug>.mp4 and .vtt (repeatable; the first match wins)
  --stage     copy each video and its subtitles into <work>/src/NNN.mp4 and NNN.vtt. Put <work> in a
              folder the uploading session can read (its scratchpad), because the browser upload only
              reads files from there. Without it, the entries point at the files in --videos
  --all-markers  take every marker in the version at that ref, not only those in the pages it
              changes: for markers that are already on main, waiting for their embeds
  --version-path  the version's part of the site URL; empty for the site's current version
  --hold      leave a video out of the queue (repeatable); it stays in the list with held: true

Running it again keeps what earlier runs recorded (YouTube ids, files, checks) and the numbers
already given; new videos get the next numbers. "order" is that stable number (the file names);
"position" is the place in the sidebar, which the queue and the playlist follow.

Title: "<page title> | Care <version>"; when a page has several videos, "<page title>: <the
heading above the video> | Care <version>". Description: the page's first paragraph, the link to
the page, and a line saying Care is from the Open Healthcare Network and the voice is AI-generated.
"""
import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys

SIDEBAR = "versioned_sidebars/version-{v}-sidebars.json"
FOOTER = ("Care is the open-source hospital management system from the Open Healthcare Network (ohc.network). "
          "The narration voice is AI-generated.")
# {/* video: /media/<domain>/<module>/<slug>.mp4 (anything) */}
MARKER = re.compile(r"\{/\*\s*video:\s*(/\S+?\.mp4)(?:\s[^*]*)?\*/\}")


def git(m, *a):
    return subprocess.run(["git", "-C", m, *a], check=True, capture_output=True, text=True).stdout


def show(m, ref, path):
    try:
        return git(m, "show", f"{ref}:{path}")
    except subprocess.CalledProcessError:
        return None


def walk(node, out, labels, trail=()):
    """Doc ids in sidebar order, and the innermost category label of each."""
    if isinstance(node, str):
        out.append(node)
        labels.setdefault(node, trail[-1] if trail else "")
    elif isinstance(node, list):
        for x in node:
            walk(x, out, labels, trail)
    elif isinstance(node, dict):
        if node.get("type") == "category":
            t = trail + (node.get("label", ""),)
            if isinstance(node.get("link"), dict) and node["link"].get("type") == "doc":
                walk(node["link"]["id"], out, labels, t)
            walk(node.get("items", []), out, labels, t)
        elif node.get("type") == "doc" and "id" in node:
            walk(node["id"], out, labels, trail)
        elif "type" not in node:
            for v in node.values():
                walk(v, out, labels, trail)


def front(text, key):
    m = re.search(r"^---\n(.*?)\n---", text or "", re.S)
    if not m:
        return None
    k = re.search(rf"^{key}:\s*(.+)$", m.group(1), re.M)
    return k.group(1).strip().strip("'\"") if k else None


def doc_id(path, text, version):
    rel = re.sub(rf"^versioned_docs/version-{re.escape(version)}/", "", path)
    rel = re.sub(r"\.mdx?$", "", rel)
    i = front(text, "id")
    return os.path.join(os.path.dirname(rel), i) if i else rel


def doc_url(site, version_path, did, text):
    slug = front(text, "slug")
    route = slug if slug and slug.startswith("/") else "/" + (os.path.join(os.path.dirname(did), slug) if slug else did)
    route = re.sub(r"/index$", "/", route)
    prefix = "/" + version_path.strip("/") if version_path.strip("/") else ""
    return site.rstrip("/") + prefix + route.rstrip("/") + "/"


def page_title(text):
    return front(text, "title") or (re.search(r"^#\s+(.+)$", text, re.M) or [None, None])[1]


def plain(s):
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"(\*\*|__|`)", "", s)
    s = re.sub(r"(?<!\w)[*_](\S[^*_]*\S|\S)[*_](?!\w)", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", s).strip()


def first_paragraph(text):
    body = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S)
    body = re.sub(r"<video\b.*?</video>|<iframe\b.*?</iframe>|\{/\*.*?\*/\}", "", body, flags=re.S)
    for para in re.split(r"\n\s*\n", body):
        p = para.strip()
        if not p or p.startswith(("#", "import ", "export ", ":::", "<", "![", "|", "-", "*", "```", ">", "{")) or re.match(r"^\d+\.", p):
            continue
        return plain(p)
    return ""


def find_video(web, dirs):
    """The finished video for a marker's path, and its subtitles, from the first --videos folder that has it."""
    rel = web.split("/media/", 1)[-1]
    slug = os.path.basename(rel)[:-4]
    for d in dirs:
        for mp4 in (os.path.join(d, rel), os.path.join(d, slug + ".mp4")):
            if os.path.isfile(mp4):
                vtt = mp4[:-4] + ".vtt"
                return os.path.abspath(mp4), os.path.abspath(vtt) if os.path.isfile(vtt) else None
    return None, None


def stage(src, dst):
    """Copy src to dst unless dst is already the same file (same size and time)."""
    if not os.path.exists(dst) or (os.path.getsize(dst), int(os.path.getmtime(dst))) != (os.path.getsize(src), int(os.path.getmtime(src))):
        shutil.copy2(src, dst)
    return dst


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--pr", type=int, action="append", default=[])
    ap.add_argument("--branch", action="append", default=[])
    ap.add_argument("--videos", action="append", default=[], required=True)
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--stage")
    ap.add_argument("--all-markers", action="store_true")
    ap.add_argument("--mirror", default=os.path.expanduser("~/.ezhuthachan/repos/docs.git"))
    ap.add_argument("--ref", default="refs/ez/pr/{pr}")
    ap.add_argument("--base", default="refs/remotes/origin/main")
    ap.add_argument("--version", default="3.1")
    ap.add_argument("--site", default="https://docs.ohc.network")
    ap.add_argument("--version-path", default="")
    ap.add_argument("--hold", action="append", default=[])
    a = ap.parse_args()
    if not a.pr and not a.branch:
        sys.exit("give at least one --pr or --branch")
    m, v = os.path.expanduser(a.mirror), a.version
    sidebar = SIDEBAR.format(v=v)
    root = f"versioned_docs/version-{v}/"

    order, labels = [], {}
    walk(json.loads(show(m, a.base, sidebar) or "[]"), order, labels)
    found, seen = [], set()
    for n, ref in [(n, a.ref.format(pr=n)) for n in a.pr] + [(None, b) for b in a.branch]:
        name = f"#{n}" if n else ref
        commit = git(m, "rev-parse", ref).strip()
        sb = show(m, ref, sidebar)
        pr_order, pr_labels = [], {}
        if sb:
            walk(json.loads(sb), pr_order, pr_labels)
        for i, d in enumerate(pr_order):  # merge this ref's sidebar into the overall order
            labels.setdefault(d, pr_labels.get(d, ""))
            if d in order:
                continue
            prev = next((pr_order[j] for j in range(i - 1, -1, -1) if pr_order[j] in order), None)
            order.insert(order.index(prev) + 1 if prev else len(order), d)
        if a.all_markers:
            pages = git(m, "ls-tree", "-r", "--name-only", ref, root).split()
        else:
            base = git(m, "merge-base", ref, a.base).strip()
            pages = git(m, "diff", "--name-only", "--diff-filter=AM", base, ref, "--", root).split()
        for p in sorted(x for x in pages if x.endswith((".md", ".mdx"))):
            t = show(m, ref, p) or ""
            marks = list(MARKER.finditer(t))
            for mk in marks:
                web = mk.group(1)
                if web in seen:
                    print(f"{name}: {web} is marked on more than one page; using the first", file=sys.stderr)
                    continue
                seen.add(web)
                heads = re.findall(r"^#{2,4}\s+(.+)$", t[:mk.start()], re.M)
                # A lettered or numbered section ("B. Link the user ...", "3. ...") is titled without its letter.
                heading = re.sub(r"^(?:[A-Z]|\d+)\.\s+", "", plain(heads[-1])) if heads else ""
                ptitle = plain(page_title(t) or os.path.basename(p))
                several = len(marks) + len(re.findall(r"<iframe\b", t)) > 1 and heading and heading.lower() != "overview"
                did = doc_id(p, t, v)
                url = doc_url(a.site, a.version_path, did, t)
                desc = first_paragraph(t)
                mp4, vtt = find_video(web, a.videos)
                if not mp4:
                    print(f"{name}: no video for {web} in {', '.join(a.videos)}", file=sys.stderr)
                elif not vtt:
                    print(f"{name}: no subtitles beside {mp4}", file=sys.stderr)
                found.append({
                    "pr": n, "ref": ref, "commit": commit, "marker": web, "mp4": "static" + web,
                    "video_file": mp4, "vtt_file": vtt,
                    "page": p, "doc_id": did, "doc_url": url, "version": v,
                    "title": (f"{ptitle}: {heading}" if several else ptitle) + f" | Care {v}",
                    "thumb_title": heading if several else ptitle,
                    "module": labels.get(did, ""),
                    "description": (desc + "\n\n" if desc else "") + f"Step-by-step guide with screenshots: {url}\n\n" + FOOTER,
                })

    # The same lock as upload_queue.py, so an id another session records meanwhile is not lost.
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(os.path.join(os.path.dirname(os.path.abspath(a.out)), "uploads.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        out, new = merge(a, found, order)
    print(json.dumps({
        "videos": len(out), "new": new,
        "held": sum(1 for e in out if e.get("held")),
        "uploaded": sum(1 for e in out if e.get("youtube_id")),
        "not_in_sidebar": sum(1 for e in out if e["position"] == 10**6),
        "without_video_file": sum(1 for e in out if "video_file" in e and not e["video_file"]),
        "without_subtitles": sum(1 for e in out if "video_file" in e and not e.get("vtt_file")),
    }))


def merge(a, found, order):
    """Merge the markers found into uploads.json, stage the files, and write it. Call under the lock."""
    hold = {"/" + h[len("static/"):] if h.startswith("static/") else h for h in a.hold}
    old = {}
    if os.path.exists(a.out):
        old = {e["mp4"]: e for e in json.load(open(a.out))}
    next_no = max([e["order"] for e in old.values()], default=0) + 1
    out, new = [], 0
    for e in found:
        prev = old.pop(e["mp4"], None)
        if prev:
            keep = {k: prev[k] for k in prev if k not in e}
            e = {**e, **keep, "order": prev["order"]}
        else:
            e = {**e, "order": next_no, "youtube_id": None, "held": False}
            next_no += 1
            new += 1
        if e["marker"] in hold:
            e["held"] = True
        out.append(e)
    out += list(old.values())  # entries from PRs not listed this time are kept as they were
    for e in out:
        e["position"] = order.index(e["doc_id"]) if e.get("doc_id") in order else 10**6
    out.sort(key=lambda e: (e["position"], e["order"]))

    this_run = {e["mp4"] for e in found}
    for e in out:
        if e["mp4"] not in this_run or e.get("youtube_id"):
            continue  # kept as it was: from another PR, or already uploaded
        if not a.stage:
            e["src_mp4"], e["src_vtt"] = e["video_file"], e["vtt_file"]
            continue
        src = os.path.join(os.path.abspath(a.stage), "src")
        os.makedirs(src, exist_ok=True)
        for key, path, ext in (("src_mp4", e["video_file"], "mp4"), ("src_vtt", e["vtt_file"], "vtt")):
            e[key] = stage(path, os.path.join(src, f"{e['order']:03d}.{ext}")) if path else None

    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    os.replace(tmp, a.out)
    return out, new


if __name__ == "__main__":
    main()
