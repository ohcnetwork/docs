#!/usr/bin/env python3
"""The YouTube upload queue: prepare each video, then hand them out one at a time, in sidebar order.

Usage: upload_queue.py <work>/uploads.json <command> ...

  prepare [N ...] --media DIR [--names F] [--personas F]
                          blur, thumbnail and fit every video still to upload (or only orders N),
                          into DIR/blurred, sheets, thumbs and fit. DIR must be a folder the Chrome
                          upload can read (the uploading conversation's scratchpad or working folder)
  checked N [N ...]       a person or Claude has looked at the blur sheet of N and found nothing left
  batch --playlist P --altered yes|no
                          today's settings: the playlist, and the user's answer to YouTube's altered
                          or synthetic content question for this batch (ask them; never decide it)
  next                    the next video to upload, with its files and the helper calls to paste
  record N ID             store the YouTube id of order N once it is published
  replace N               clear N's id so a new version is uploaded (only on the user's go-ahead);
                          the old video stays on the channel until the user removes it
  status                  counts, uploads in the last 24 hours, and what waits on what

The queue refuses to hand out a video while the file HOLD sits next to uploads.json, while a
video's blur sheet is not checked, or once the uploads of the last 24 hours reach --cap (YouTube
stopped a batch at about 100 uploads a day on 29 November 2026).
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIMIT = 9_800_000


def now():
    return dt.datetime.now(dt.timezone.utc)


class Q:
    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.work = os.path.dirname(self.path)
        self.items = json.load(open(self.path))

    def save(self):
        tmp = self.path + ".tmp"
        json.dump(self.items, open(tmp, "w"), indent=1, ensure_ascii=False)
        os.replace(tmp, self.path)

    def get(self, n):
        for o in self.items:
            if o["order"] == n:
                return o
        sys.exit(f"no order {n}")

    def todo(self):
        return sorted((o for o in self.items if not o.get("youtube_id") and not o.get("held")), key=lambda o: (o.get("position", 10**6), o["order"]))

    def last_day(self):
        since = now() - dt.timedelta(hours=24)
        return sorted(dt.datetime.fromisoformat(o["uploaded_at"]) for o in self.items
                      if o.get("uploaded_at") and dt.datetime.fromisoformat(o["uploaded_at"]) > since)


def py(script, *args):
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, script), *args], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if p.returncode:
        sys.exit(f"{script} failed on {args[0]}:\n{p.stderr[-1500:]}")
    return p.stdout


def prepare(q, a):
    want = set(a.orders)
    for o in q.todo():
        if want and o["order"] not in want:
            continue
        n = f"{o['order']:03d}"
        src = o.get("src_mp4")
        if not src or not os.path.exists(src):
            print(f"{n}: no staged video (run manifest.py --stage)")
            continue
        media = os.path.abspath(a.media)
        blurred = os.path.join(media, "blurred", n + ".mp4")
        sheet = os.path.join(media, "sheets", n + "-sheet.png")
        thumb = os.path.join(media, "thumbs", n + ".jpg")
        fit = os.path.join(media, "fit", n + ".mp4")
        for d in (blurred, sheet, thumb, fit):
            os.makedirs(os.path.dirname(d), exist_ok=True)
        if not os.path.exists(blurred) or a.again:
            extra = sum((["--names", f] for f in a.names), []) + (["--personas", a.personas] if a.personas else [])
            for b in o.get("boxes", []):
                extra += ["--box", b]
            rep = json.loads(py("blur.py", src, "-o", blurred, "--sheet", sheet, *extra))
            o.update(blurred_file=blurred, blur_sheet=sheet, blur_checked=False, blur_regions=rep["regions"],
                     blur_left=rep.get("left_after_check", []))
            q.save()
        if not os.path.exists(thumb) or a.again:
            rep = json.loads(py("thumbnail.py", blurred, "-o", thumb, "--title", o.get("thumb_title") or o["title"].rsplit(" | ", 1)[0],
                                "--module", o.get("module", ""), "--version", o.get("version", "3.1")))
            o.update(thumb_file=thumb, thumb_note=rep["note"])
            q.save()
        if not os.path.exists(fit) or a.again:
            py("fit.py", blurred, fit)
            o["fit_file"] = fit
            q.save()
        left = len(o.get("blur_left") or [])
        print(f"{n}: ready to check; {o.get('blur_regions')} blurred areas, {left} frames with something left; sheet {sheet}; thumbnail {thumb}")


def batch_settings(q):
    p = os.path.join(q.work, "batch.json")
    if not os.path.exists(p):
        return None
    b = json.load(open(p))
    return b if b.get("date") == dt.date.today().isoformat() else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("uploads")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("orders", nargs="*", type=int)
    p.add_argument("--media", required=True)
    p.add_argument("--names", action="append", default=[])
    p.add_argument("--personas")
    p.add_argument("--again", action="store_true", help="redo files that exist")
    p = sub.add_parser("checked")
    p.add_argument("orders", nargs="+", type=int)
    p = sub.add_parser("batch")
    p.add_argument("--playlist", required=True)
    p.add_argument("--altered", choices=["yes", "no"], required=True)
    p = sub.add_parser("next")
    p.add_argument("--cap", type=int, default=95)
    p = sub.add_parser("record")
    p.add_argument("order", type=int)
    p.add_argument("id")
    p = sub.add_parser("replace")
    p.add_argument("order", type=int)
    sub.add_parser("status")
    a = ap.parse_args()
    q = Q(a.uploads)

    if a.cmd == "prepare":
        prepare(q, a)
    elif a.cmd == "checked":
        for n in a.orders:
            o = q.get(n)
            if not o.get("blurred_file"):
                sys.exit(f"{n}: not blurred yet")
            o["blur_checked"] = True
        q.save()
        print("checked", " ".join(map(str, a.orders)))
    elif a.cmd == "batch":
        json.dump({"date": dt.date.today().isoformat(), "playlist": a.playlist, "altered": a.altered},
                  open(os.path.join(q.work, "batch.json"), "w"), indent=1)
        print(f"batch for {dt.date.today()}: playlist {a.playlist!r}, altered or synthetic content: {a.altered}")
    elif a.cmd == "record":
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", a.id):
            sys.exit(f"not a YouTube id: {a.id}")
        o = q.get(a.order)
        if o.get("youtube_id") and o["youtube_id"] != a.id:
            sys.exit(f"order {a.order} already has {o['youtube_id']}; use replace first, on the user's go-ahead")
        o["youtube_id"] = a.id
        o["uploaded_at"] = now().isoformat(timespec="seconds")
        q.save()
        print(f"recorded {a.order} {a.id}; uploaded {sum(1 for x in q.items if x.get('youtube_id'))}/{len(q.items)}")
    elif a.cmd == "replace":
        o = q.get(a.order)
        if o.get("youtube_id"):
            o.setdefault("replaced_youtube_ids", []).append(o["youtube_id"])
        o["youtube_id"] = None
        o.pop("uploaded_at", None)
        q.save()
        print(f"{a.order} will be uploaded again. The old video stays on the channel and in the playlist; "
              "removing it is the user's decision and the user's click.")
    elif a.cmd == "status":
        day = q.last_day()
        waiting = [o for o in q.todo() if not o.get("blur_checked")]
        print(json.dumps({
            "videos": len(q.items), "uploaded": sum(1 for o in q.items if o.get("youtube_id")),
            "held": sum(1 for o in q.items if o.get("held")), "to_upload": len(q.todo()),
            "blur_not_checked": [o["order"] for o in waiting][:40],
            "uploads_last_24h": len(day),
            "first_in_window": day[0].isoformat() if day else None,
            "hold_file": os.path.exists(os.path.join(q.work, "HOLD")),
        }, indent=1))
    elif a.cmd == "next":
        hold = os.path.join(q.work, "HOLD")
        if os.path.exists(hold):
            sys.exit("HOLD: uploads are on hold. " + open(hold).read().strip())
        b = batch_settings(q)
        if not b:
            sys.exit("no batch settings for today: ask the user the altered-content question, then run "
                     "upload_queue.py <uploads.json> batch --playlist '<name>' --altered yes|no")
        day = q.last_day()
        if len(day) >= a.cap:
            again = (day[0] + dt.timedelta(hours=24)).astimezone()
            sys.exit(f"DAILY LIMIT: {len(day)} uploads in the last 24 hours. Resume after {again:%d %b %H:%M %Z}.")
        todo = q.todo()
        if not todo:
            print("ALL DONE")
            return
        o = todo[0]
        why = []
        if not o.get("blur_checked"):
            why.append(f"blur sheet not checked ({o.get('blur_sheet') or 'not blurred yet'})")
        fit = o.get("fit_file")
        if not fit or not os.path.exists(fit):
            why.append("no fitted file (upload_queue.py prepare)")
        elif os.path.getsize(fit) > LIMIT:
            why.append(f"{fit} is over 9.8 MB")
        if not o.get("thumb_file") or not os.path.exists(o["thumb_file"]):
            why.append("no thumbnail")
        if not o.get("src_vtt") or not os.path.exists(o["src_vtt"]):
            why.append("no subtitles file")
        if why:
            sys.exit(f"WAIT order {o['order']}: " + "; ".join(why))
        opts = {"playlist": b["playlist"], "altered": b["altered"]}
        print(f"ORDER {o['order']} | position {o.get('position')} | {len(todo)} left | {os.path.getsize(fit) / 1e6:.1f} MB | "
              f"{len(day)} uploaded in the last 24 h")
        print("MP4  ", fit)
        print("THUMB", o["thumb_file"])
        print("VTT  ", o["src_vtt"])
        print("JS    await window.__yt.details(" + json.dumps(o["title"]) + ", " + json.dumps(o["description"]) + ", " + json.dumps(opts) + ")")


if __name__ == "__main__":
    main()
