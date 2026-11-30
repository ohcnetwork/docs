#!/usr/bin/env python3
"""Build the list of videos to upload to YouTube from documentation pull requests.

For each pull request it lists the .mp4 files the PR adds, finds the page that shows each one,
and writes one entry per video: the YouTube title and description, the module (for the
thumbnail), the page, its subtitles and poster, and its place in the version's sidebar, which
is the playlist order. It reads the docs mirror only; nothing is changed there.

Usage:
  manifest.py --pr 113 --pr 120 [--pr ...] -o <work>/uploads.json [--stage <work>]
              [--mirror ~/.ezhuthachan/repos/docs.git] [--ref 'refs/ez/pr/{pr}']
              [--base refs/remotes/origin/main] [--version 3.1] [--site https://docs.ohc.network]
              [--version-path ''] [--hold static/media/x/y.mp4]

  --ref       where each PR's head is in the mirror. Fetch it first, for example
              git -C <mirror> fetch origin +refs/pull/113/head:refs/ez/pr/113
  --stage     copy each video and its subtitles out of git into <work>/src/NNN.mp4 and NNN.vtt.
              Put <work> in a folder the uploading session can read (its scratchpad), because the
              browser upload only reads files from there.
  --version-path  the version's part of the site URL; empty for the site's current version.
  --hold      leave a video out of the queue (repeatable); it stays in the list with held: true.

Running it again keeps what earlier runs recorded (YouTube ids, files, checks) and the numbers
already given; new videos get the next numbers. "order" is that stable number (the file names);
"position" is the place in the sidebar, which the queue and the playlist follow.

Title: "<page title> | Care <version>"; when a page has several videos, "<page title>: <the
heading above the video> | Care <version>". Description: the page's first paragraph, the link to
the page, and a line saying Care is from the Open Healthcare Network and the voice is AI-generated.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.parse

SIDEBAR = "versioned_sidebars/version-{v}-sidebars.json"
FOOTER = ("Care is the open-source hospital management system from the Open Healthcare Network (ohc.network). "
          "The narration voice is AI-generated.")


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
    body = re.sub(r"<video\b.*?</video>|<iframe\b.*?</iframe>", "", body, flags=re.S)
    for para in re.split(r"\n\s*\n", body):
        p = para.strip()
        if not p or p.startswith(("#", "import ", "export ", ":::", "<", "![", "|", "-", "*", "```", ">")) or re.match(r"^\d+\.", p):
            continue
        return plain(p)
    return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--pr", type=int, action="append", required=True)
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--stage")
    ap.add_argument("--mirror", default=os.path.expanduser("~/.ezhuthachan/repos/docs.git"))
    ap.add_argument("--ref", default="refs/ez/pr/{pr}")
    ap.add_argument("--base", default="refs/remotes/origin/main")
    ap.add_argument("--version", default="3.1")
    ap.add_argument("--site", default="https://docs.ohc.network")
    ap.add_argument("--version-path", default="")
    ap.add_argument("--hold", action="append", default=[])
    a = ap.parse_args()
    m, v = os.path.expanduser(a.mirror), a.version
    sidebar = SIDEBAR.format(v=v)

    order, labels = [], {}
    walk(json.loads(show(m, a.base, sidebar) or "[]"), order, labels)
    found = []
    for n in a.pr:
        ref = a.ref.format(pr=n)
        commit = git(m, "rev-parse", ref).strip()
        base = git(m, "merge-base", ref, a.base).strip()
        added = [l.split("\t", 1)[1] for l in git(m, "diff", "--name-status", "--diff-filter=A", base, ref, "--", "*.mp4").splitlines()]
        sb = show(m, ref, sidebar)
        pr_order, pr_labels = [], {}
        if sb:
            walk(json.loads(sb), pr_order, pr_labels)
        for i, d in enumerate(pr_order):  # merge this PR's sidebar into the overall order
            labels.setdefault(d, pr_labels.get(d, ""))
            if d in order:
                continue
            prev = next((pr_order[j] for j in range(i - 1, -1, -1) if pr_order[j] in order), None)
            order.insert(order.index(prev) + 1 if prev else len(order), d)
        pages = [p for p in git(m, "ls-tree", "-r", "--name-only", ref, f"versioned_docs/version-{v}").split() if p.endswith((".md", ".mdx"))]
        texts = {}
        for mp4 in added:
            web = "/" + mp4[len("static/"):] if mp4.startswith("static/") else "/" + mp4
            forms = {web, urllib.parse.quote(web)}
            hits = []
            for p in pages:
                if p not in texts:
                    texts[p] = show(m, ref, p) or ""
                if any(f in texts[p] for f in forms):
                    hits.append(p)
            if not hits:
                print(f"#{n}: {mp4} is on no {v} page; left out", file=sys.stderr)
                continue
            if len(hits) > 1:
                print(f"#{n}: {mp4} is on {len(hits)} pages; using {hits[0]}", file=sys.stderr)
            p = hits[0]
            t = texts[p]
            blocks = [b for b in re.findall(r"<video\b.*?</video>", t, re.S) if any(f in b for f in forms)]
            block = blocks[0] if blocks else ""
            track = re.search(r"<track\b[^>]*\bsrc=\"([^\"]+)\"", block)
            poster = re.search(r"\bposter=\"([^\"]+)\"", block)
            pos = t.find(block) if block else -1
            heads = re.findall(r"^#{2,4}\s+(.+)$", t[:pos], re.M) if pos > 0 else []
            heading = plain(heads[-1]) if heads else ""
            ptitle = plain(page_title(t) or os.path.basename(p))
            several = len(re.findall(r"<video\b", t)) > 1 and heading and heading.lower() != "overview"
            did = doc_id(p, t, v)
            url = doc_url(a.site, a.version_path, did, t)
            desc = first_paragraph(t)
            found.append({
                "pr": n, "commit": commit, "mp4": mp4,
                "vtt": ("static" + urllib.parse.unquote(track.group(1))) if track else None,
                "poster": ("static" + urllib.parse.unquote(poster.group(1))) if poster else None,
                "page": p, "doc_id": did, "doc_url": url, "version": v,
                "title": (f"{ptitle}: {heading}" if several else ptitle) + f" | Care {v}",
                "thumb_title": heading if several else ptitle,
                "module": labels.get(did, ""),
                "description": (desc + "\n\n" if desc else "") + f"Step-by-step guide with screenshots: {url}\n\n" + FOOTER,
            })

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
            e = {**e, "order": next_no, "youtube_id": None, "blur_checked": False, "held": False}
            next_no += 1
            new += 1
        if e["mp4"] in a.hold:
            e["held"] = True
        out.append(e)
    out += list(old.values())  # entries from PRs not listed this time are kept as they were
    for e in out:
        e["position"] = order.index(e["doc_id"]) if e.get("doc_id") in order else 10**6
    out.sort(key=lambda e: (e["position"], e["order"]))

    if a.stage:
        src = os.path.join(a.stage, "src")
        os.makedirs(src, exist_ok=True)
        for e in out:
            for key, path, ext in (("src_mp4", e["mp4"], "mp4"), ("src_vtt", e.get("vtt"), "vtt")):
                if not path:
                    continue
                dst = os.path.join(os.path.abspath(src), f"{e['order']:03d}.{ext}")
                if not os.path.exists(dst):
                    data = subprocess.run(["git", "-C", m, "show", f"{e['commit']}:{path}"], check=True, capture_output=True).stdout
                    open(dst, "wb").write(data)
                e[key] = dst

    tmp = a.out + ".tmp"
    json.dump(out, open(tmp, "w"), indent=1, ensure_ascii=False)
    os.replace(tmp, a.out)
    print(json.dumps({
        "videos": len(out), "new": new,
        "held": sum(1 for e in out if e.get("held")),
        "uploaded": sum(1 for e in out if e.get("youtube_id")),
        "not_in_sidebar": sum(1 for e in out if e["position"] == 10**6),
        "without_subtitles": sum(1 for e in out if not e.get("vtt")),
    }))


if __name__ == "__main__":
    main()
