#!/usr/bin/env python3
"""The YouTube upload queue: prepare each video, then hand them out one at a time, in sidebar order.

Usage: upload_queue.py <work>/uploads.json <command> ...

  prepare [N ...] --media DIR [--again] [--blur [--names F] [--personas F]]
                          thumbnail and fit every video still to upload (or only orders N), into
                          DIR/thumbs and DIR/fit. DIR must be a folder the Chrome upload can read
                          (the uploading conversation's scratchpad or working folder). Nothing is
                          blurred: the data on camera is invented (4 December 2026). --blur first runs
                          blur.py into DIR/blurred and DIR/sheets, and the thumbnail and the upload come
                          from the blurred file: only for a video YouTube removed, when the user decides
                          to publish it again blurred
  checked N [N ...]       a person or Claude has looked at the blur sheet of N and found nothing left
                          (only videos prepared with --blur have a sheet)
  batch --playlist P --altered yes|no
                          today's settings: the playlist, and the user's answer to YouTube's altered
                          or synthetic content question for this batch (ask them; never decide it)
  next                    the next video to upload, with its files and the helper call to paste
  record N ID [--thumb-pending]
                          store the YouTube id of order N once it is published. --thumb-pending when
                          the custom thumbnail did not take, for example at YouTube's daily limit
  thumbs [--limit K]      uploaded videos still waiting for their custom thumbnail, each with its edit
                          page and its JPG, for the thumbnail pass (youtube.md)
  thumbset N [N ...]      the custom thumbnail of N is set (Studio showed "Changes saved")
  removed N --reason R    YouTube removed N: log it in removed.txt and carry on with the others
  replace N               clear N's id so a new version is uploaded (only on the user's go-ahead);
                          the old video stays on the channel until the user removes it
  status                  counts, uploads in the last 24 hours, and what waits on what

The queue refuses to hand out a video that is not prepared, a video prepared with --blur whose sheet
is not checked, and any video once the uploads of the last 24 hours reach --cap (YouTube stopped a
batch at about 100 uploads a day on 29 November 2026). A removed video does not stop the queue: it is
logged in removed.txt next to uploads.json, an appeal comes first, and the user decides what happens
to it (1 and 2 December 2026).

Every change re-reads uploads.json and writes it under the lock uploads.lock next to it, so several
sessions and scripts can record into one list without losing one another's ids. A YouTube id can
start with "-"; pass it as it is.
"""
import argparse
import contextlib
import datetime as dt
import fcntl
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
        self.items = self.load()

    def load(self):
        with open(self.path) as f:
            return json.load(f)

    @contextlib.contextmanager
    def change(self):
        """Re-read uploads.json under the lock, let the caller change self.items, then save it.
        Nothing is saved when the caller exits with an error."""
        with open(os.path.join(self.work, "uploads.lock"), "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.items = self.load()
            yield self
            tmp = self.path + ".tmp"
            with open(tmp, "w") as f:
                json.dump(self.items, f, indent=1, ensure_ascii=False)
            os.replace(tmp, self.path)

    def update(self, order, **fields):
        """Merge fields into one entry, keeping whatever another session recorded meanwhile."""
        with self.change():
            self.get(order).update(fields)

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
    media = os.path.abspath(a.media)
    for o in q.todo():
        if want and o["order"] not in want:
            continue
        order, n = o["order"], f"{o['order']:03d}"
        src = o.get("src_mp4")
        if not src or not os.path.exists(src):
            print(f"{n}: no staged video (run manifest.py with --videos and --stage)")
            continue
        thumb = os.path.join(media, "thumbs", n + ".jpg")
        fit = os.path.join(media, "fit", n + ".mp4")
        for d in (thumb, fit):
            os.makedirs(os.path.dirname(d), exist_ok=True)
        # Switching between blurred and not redoes the thumbnail and the fitted file.
        redo = a.again or bool(o.get("blur")) != a.blur
        video, report = src, ""
        if a.blur:
            blurred = os.path.join(media, "blurred", n + ".mp4")
            sheet = os.path.join(media, "sheets", n + "-sheet.png")
            for d in (blurred, sheet):
                os.makedirs(os.path.dirname(d), exist_ok=True)
            if redo or not os.path.exists(blurred):
                extra = sum((["--names", f] for f in a.names), []) + (["--personas", a.personas] if a.personas else [])
                for b in o.get("boxes", []):
                    extra += ["--box", b]
                rep = json.loads(py("blur.py", src, "-o", blurred, "--sheet", sheet, *extra))
                left = rep.get("left_after_check", [])
                q.update(order, blur=True, blurred_file=blurred, blur_sheet=sheet, blur_checked=False, blur_regions=rep["regions"], blur_left=left)
                report = f"; {rep['regions']} blurred areas, {len(left)} frames with something left; check the sheet {sheet}"
            video = blurred
        elif o.get("blur"):
            q.update(order, blur=False)
        if redo or not os.path.exists(thumb):
            rep = json.loads(py("thumbnail.py", video, "-o", thumb, "--title", o.get("thumb_title") or o["title"].rsplit(" | ", 1)[0],
                                "--module", o.get("module", ""), "--version", o.get("version", "3.1")))
            q.update(order, thumb_file=thumb, thumb_note=rep["note"])
            report += f"; thumbnail {thumb} ({rep['note']})"
        if redo or not os.path.exists(fit):
            py("fit.py", video, fit)
            q.update(order, fit_file=fit)
        print(f"{n}: ready{report}; {os.path.getsize(fit) / 1e6:.1f} MB")


def batch_settings(q):
    p = os.path.join(q.work, "batch.json")
    if not os.path.exists(p):
        return None
    b = json.load(open(p))
    return b if b.get("date") == dt.date.today().isoformat() else None


def args(argv):
    """argparse reads an id that starts with "-" as an option (2 December 2026): put "--" before
    record's order and id."""
    if len(argv) >= 2 and argv[1] == "record" and "--" not in argv:
        rest = argv[2:]
        argv = argv[:2] + [x for x in rest if x == "--thumb-pending"] + ["--"] + [x for x in rest if x != "--thumb-pending"]
    return argv


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("uploads")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("orders", nargs="*", type=int)
    p.add_argument("--media", required=True)
    p.add_argument("--again", action="store_true", help="redo files that exist")
    p.add_argument("--blur", action="store_true", help="blur first: only for a video YouTube removed")
    p.add_argument("--names", action="append", default=[])
    p.add_argument("--personas")
    p = sub.add_parser("checked")
    p.add_argument("orders", nargs="+", type=int)
    p = sub.add_parser("batch")
    p.add_argument("--playlist", required=True)
    p.add_argument("--altered", choices=["yes", "no"], required=True)
    p = sub.add_parser("next")
    p.add_argument("--cap", type=int, default=95)
    p = sub.add_parser("record")
    p.add_argument("--thumb-pending", action="store_true")
    p.add_argument("order", type=int)
    p.add_argument("id")
    p = sub.add_parser("thumbs")
    p.add_argument("--limit", type=int, default=10)
    p = sub.add_parser("thumbset")
    p.add_argument("orders", nargs="+", type=int)
    p = sub.add_parser("removed")
    p.add_argument("order", type=int)
    p.add_argument("--reason", required=True, help="what Studio said, word for word")
    p = sub.add_parser("replace")
    p.add_argument("order", type=int)
    sub.add_parser("status")
    a = ap.parse_args(args(sys.argv[1:]))
    q = Q(a.uploads)

    if a.cmd == "prepare":
        if not a.blur and (a.names or a.personas):
            sys.exit("--names and --personas are for --blur only")
        prepare(q, a)
    elif a.cmd == "checked":
        with q.change():
            for n in a.orders:
                o = q.get(n)
                if not o.get("blur"):
                    sys.exit(f"{n}: not prepared with --blur, so there is no sheet to check")
                o["blur_checked"] = True
        print("checked", " ".join(map(str, a.orders)))
    elif a.cmd == "batch":
        json.dump({"date": dt.date.today().isoformat(), "playlist": a.playlist, "altered": a.altered},
                  open(os.path.join(q.work, "batch.json"), "w"), indent=1)
        print(f"batch for {dt.date.today()}: playlist {a.playlist!r}, altered or synthetic content: {a.altered}")
    elif a.cmd == "record":
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", a.id):
            sys.exit(f"not a YouTube id: {a.id}")
        with q.change():
            o = q.get(a.order)
            if o.get("youtube_id") and o["youtube_id"] != a.id:
                sys.exit(f"order {a.order} already has {o['youtube_id']}; use replace first, on the user's go-ahead")
            o["youtube_id"] = a.id
            o["uploaded_at"] = now().isoformat(timespec="seconds")
            if a.thumb_pending:
                o["thumb_pending"] = True
            else:
                o.pop("thumb_pending", None)
                o["thumb_set"] = "with the upload"
            done = sum(1 for x in q.items if x.get("youtube_id"))
        print(f"recorded {a.order} {a.id}; uploaded {done}/{len(q.items)}" + ("; custom thumbnail still to set" if a.thumb_pending else ""))
    elif a.cmd == "thumbs":
        wait = sorted((o for o in q.items if o.get("youtube_id") and o.get("thumb_pending") and not o.get("removed_at")),
                      key=lambda o: (o.get("position", 10**6), o["order"]))
        print(f"{len(wait)} uploaded videos wait for a custom thumbnail")
        for o in wait[:a.limit]:
            print(o["order"], o["youtube_id"], f"https://studio.youtube.com/video/{o['youtube_id']}/edit", o.get("thumb_file") or "(no JPG: run prepare)")
    elif a.cmd == "thumbset":
        at = dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
        with q.change():
            for n in a.orders:
                o = q.get(n)
                if not o.get("youtube_id"):
                    sys.exit(f"{n}: not uploaded yet")
                o.pop("thumb_pending", None)
                o["thumb_set"] = f"{at}, on the edit page"
        print("thumbnail set", " ".join(map(str, a.orders)))
    elif a.cmd == "removed":
        at = dt.datetime.now().astimezone().isoformat(timespec="minutes")
        reason = " ".join(a.reason.split())
        with q.change():
            o = q.get(a.order)
            o["removed_at"], o["removed_reason"] = at, reason
            line = "\t".join([str(o["order"]), o.get("youtube_id") or "-", o["title"], at, reason])
            with open(os.path.join(q.work, "removed.txt"), "a") as f:
                f.write(line + "\n")
        print(f"logged in {os.path.join(q.work, 'removed.txt')}: {line}\nThe queue carries on. Tell the user what YouTube said: "
              "an appeal comes first, and they decide what happens to this video.")
    elif a.cmd == "replace":
        with q.change():
            o = q.get(a.order)
            if o.get("youtube_id"):
                o.setdefault("replaced_youtube_ids", []).append(o["youtube_id"])
            if o.get("removed_at"):
                o.setdefault("removed_history", []).append({"youtube_id": o.get("youtube_id"), "at": o.pop("removed_at"),
                                                            "reason": o.pop("removed_reason", "")})
            o["youtube_id"] = None
            for k in ("uploaded_at", "thumb_pending", "thumb_set"):
                o.pop(k, None)
        print(f"{a.order} will be uploaded again. The old video stays on the channel and in the playlist; "
              "removing it is the user's decision and the user's click.")
    elif a.cmd == "status":
        day = q.last_day()
        todo = q.todo()
        print(json.dumps({
            "videos": len(q.items), "uploaded": sum(1 for o in q.items if o.get("youtube_id")),
            "held": sum(1 for o in q.items if o.get("held")), "to_upload": len(todo),
            "not_prepared": [o["order"] for o in todo if not o.get("fit_file")][:40],
            "blur_not_checked": [o["order"] for o in todo if o.get("blur") and not o.get("blur_checked")][:40],
            "thumb_pending": [o["order"] for o in q.items if o.get("youtube_id") and o.get("thumb_pending") and not o.get("removed_at")][:40],
            "removed": [o["order"] for o in q.items if o.get("removed_at")],
            "uploads_last_24h": len(day),
            "first_in_window": day[0].isoformat() if day else None,
        }, indent=1))
    elif a.cmd == "next":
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
        if o.get("blur") and not o.get("blur_checked"):
            why.append(f"blur sheet not checked ({o.get('blur_sheet')})")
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
