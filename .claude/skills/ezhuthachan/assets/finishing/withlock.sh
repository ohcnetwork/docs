#!/bin/sh
# Runs one command under the lock of the Care stack it uses, so every session and helper on this
# machine takes turns on that stack: one take, one off-camera write or one render at a time. Renders
# take it too, because a render slows a take on the same machine. Hold it for one command, not a stage.
# Usage, from the session's media folder:
#   ./withlock.sh npx playwright test <spec>        ./withlock.sh python3 ../probes/seed.py
# The stack comes from EZ_API_URL (or EZ_STACK=<host>-<port>); the lock is ~/.ezhuthachan/locks/<host>-<port>,
# and its `owner` file holds the session id: this folder's parent, or EZ_SESSION.
set -u
[ $# -gt 0 ] || { echo "usage: ./withlock.sh <command> [args]" >&2; exit 2; }
stack="${EZ_STACK:-}"
if [ -z "$stack" ]; then
  url="${EZ_API_URL:-}"
  [ -n "$url" ] || { echo "withlock: set EZ_API_URL (or EZ_STACK=<host>-<port>) to the stack this command uses" >&2; exit 2; }
  hostport="${url#*://}"; hostport="${hostport%%/*}"
  host="${hostport%:*}"; port="${hostport##*:}"
  if [ "$host" = "$hostport" ]; then case "$url" in https:*) port=443 ;; *) port=80 ;; esac; fi
  case "$host" in localhost | "[::1]") host=127.0.0.1 ;; esac # one stack, one lock name
  stack="$host-$port"
fi
here="$(cd "$(dirname "$0")" && pwd)"
ID="${EZ_SESSION:-$(basename "$(dirname "$here")")}"
LOCKS="$HOME/.ezhuthachan/locks"
L="$LOCKS/$stack"

# Already inside this lock (finish.sh run under withlock.sh): just run.
[ "${EZ_LOCK_HELD:-}" = "$L" ] && exec "$@"

# The lock itself is taken with plain mkdir, which fails while it exists. Never mkdir -p it.
mkdir -p "$LOCKS"
waited=0
until mkdir "$L" 2>/dev/null; do
  if [ $((waited % 60)) -eq 0 ]; then
    holder="$(cat "$L/owner" 2>/dev/null || echo "someone")"
    pid="$(cat "$L/pid" 2>/dev/null || true)"
    note=""
    if [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null; then
      note=" (its process $pid has ended; if that session is not running, tell the user before removing $L)"
    fi
    echo "withlock: $stack is held by $holder$note; waiting ${waited}s so far" >&2
  fi
  [ "$waited" -ge "${EZ_LOCK_WAIT:-3600}" ] && { echo "withlock: gave up after ${waited}s" >&2; exit 75; }
  sleep 5
  waited=$((waited + 5))
done
echo "$ID" >"$L/owner"
echo $$ >"$L/pid"
# Remove the lock only while it is still ours: the same session id and this very process.
release() { [ "$(cat "$L/owner" 2>/dev/null)" = "$ID" ] && [ "$(cat "$L/pid" 2>/dev/null)" = "$$" ] && rm -r "$L"; }
trap release EXIT
trap 'exit 130' INT TERM HUP
EZ_LOCK_HELD="$L" "$@"
