#!/bin/bash
# Run one heavy job at a time across this Mac: a recording run, an ffmpeg render or narration
# stitch, a docs site build (npm run build / docusaurus build), or a bulk seeding script.
#
# Usage: withheavy.sh <session-id> <command> [args...]
#   e.g. ~/.ezhuthachan/bin/withheavy.sh 2026-11-30-supply-inventory-75dd npm run build
# Every session runs the one copy in ~/.ezhuthachan/bin/; install or update it from the skill with
#   mkdir -p ~/.ezhuthachan/bin && cp <this skill>/assets/finishing/withheavy.sh ~/.ezhuthachan/bin/
#
# It waits for the lock ~/.ezhuthachan/locks/heavy, writes "<id>:<pid>:<start>" to its owner
# file, runs the command, and on exit removes the lock only if it still owns it. A lock whose
# holder process is gone, or that has had no owner for over a minute, is cleared.
# Before starting it also waits (up to EZ_LOAD_WAIT seconds, default 900) for the 1-minute load
# average to fall below EZ_MAX_LOAD (default 40), so a swapping machine can recover first.
# The per-stack lock (~/.ezhuthachan/locks/<backend-host>) is separate: a recording takes both.
set -u
ID="${1:-}"
[ -n "$ID" ] && [ $# -ge 2 ] || { echo "usage: withheavy.sh <session-id> <command> [args...]" >&2; exit 2; }
shift
LOCKS="$HOME/.ezhuthachan/locks"
LOCK="$LOCKS/heavy"
MAX_LOAD="${EZ_MAX_LOAD:-40}"
LOAD_WAIT="${EZ_LOAD_WAIT:-900}"
mkdir -p "$LOCKS"
TOKEN="$ID:$$:$(date +%s)"

waited=0
while ! mkdir "$LOCK" 2>/dev/null; do
  owner=$(cat "$LOCK/owner" 2>/dev/null || true)
  if [ -n "$owner" ]; then
    pid=$(printf '%s' "$owner" | cut -d: -f2)
    if [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null; then
      if [ "$(cat "$LOCK/owner" 2>/dev/null || true)" = "$owner" ]; then
        rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null
        echo "withheavy: cleared a lock left by a finished process ($owner)" >&2
      fi
      continue
    fi
  else
    age=$(( $(date +%s) - $(stat -f %m "$LOCK" 2>/dev/null || date +%s) ))
    if [ "$age" -gt 60 ]; then rmdir "$LOCK" 2>/dev/null; continue; fi
  fi
  if [ $((waited % 60)) -eq 0 ]; then echo "withheavy: waiting for $LOCK (held by ${owner:-nobody yet})" >&2; fi
  sleep 5; waited=$((waited + 5))
done
printf '%s\n' "$TOKEN" > "$LOCK/owner"

release() {
  if [ "$(cat "$LOCK/owner" 2>/dev/null || true)" = "$TOKEN" ]; then
    rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null
  fi
}
trap release EXIT
trap 'release; exit 130' INT
trap 'release; exit 143' TERM HUP

t=0
while :; do
  load=$(sysctl -n vm.loadavg | awk '{print int($2)}')
  [ "$load" -lt "$MAX_LOAD" ] && break
  [ "$t" -ge "$LOAD_WAIT" ] && { echo "withheavy: load still $load after ${LOAD_WAIT}s; starting anyway" >&2; break; }
  [ $((t % 60)) -eq 0 ] && echo "withheavy: load $load, waiting for it to fall below $MAX_LOAD" >&2
  sleep 10; t=$((t + 10))
done

"$@"
