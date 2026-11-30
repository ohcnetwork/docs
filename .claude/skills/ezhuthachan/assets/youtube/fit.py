#!/usr/bin/env python3
"""Re-encode a video for YouTube: larger, sharp, and small enough for the browser upload.

YouTube gives a higher quality stream to larger uploads, so the 1440x900 recording is scaled up to
2560x1600 (the team asked for this on 29 November 2026). The upload goes through the Claude in
Chrome file tool, which takes at most 10 MB per call, so the file must stay under 9.8 MB: the
quality step (CRF) is raised until it fits, and only then is the size lowered to 1920x1200.
The audio is copied. The timing does not change, so the subtitles still fit.

Usage: fit.py <in.mp4> <out.mp4> [--limit 9800000] [--size 2560x1600]
"""
import argparse
import json
import os
import subprocess
import sys


def encode(src, dst, w, h, crf):
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", src,
                    "-vf", f"scale={w}:{h}:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
                    "-c:a", "copy", "-movflags", "+faststart", dst], check=True, stdin=subprocess.DEVNULL)
    return os.path.getsize(dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--limit", type=int, default=9_800_000)
    ap.add_argument("--size", default="2560x1600")
    a = ap.parse_args()
    w, h = map(int, a.size.lower().split("x"))
    tmp = a.dst + ".part.mp4"  # never upload a .part file
    tries = []
    for size in ((w, h), (w * 3 // 4 // 2 * 2, h * 3 // 4 // 2 * 2)):
        for crf in (18, 21, 24, 26, 28):
            n = encode(a.src, tmp, *size, crf)
            tries.append({"size": f"{size[0]}x{size[1]}", "crf": crf, "bytes": n})
            if n <= a.limit:
                os.replace(tmp, a.dst)
                print(json.dumps({"out": a.dst, **tries[-1], "tries": len(tries)}))
                return
    os.remove(tmp)
    sys.exit(f"could not fit {a.src} under {a.limit} bytes: {tries}")


if __name__ == "__main__":
    main()
