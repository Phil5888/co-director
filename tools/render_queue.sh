#!/usr/bin/env bash
# Render queue: runs the scripts in jobs/pending/ one after the other.
# Start (in a terminal, stays open):  cd ~/repos/MY_FILM && ./film queue
# Work off the existing jobs once and quit:  ./film queue --once
# Sign of life: jobs/.alive ("<unix time> <job or -> <start time or 0>"), every INTERVAL s when idle, during a job only at start and end;
#   ./film queue-status reads it (an entry in jobs/running/ counts as alive too). The file is deleted on exit.
# Result per job: jobs/done/<name>.sh, <name>.log (output), <name>.status ("<exit code> <seconds>").
# Safety: whatever lies in jobs/pending/ gets executed. Run it only in your own project folder.
# Compatible with macOS bash 3.2.
set -u
ROOT="${FILM_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"
PEND="$ROOT/jobs/pending"; RUN="$ROOT/jobs/running"; DONE="$ROOT/jobs/done"
mkdir -p "$PEND" "$RUN" "$DONE"
ONCE=0; [ "${1:-}" = "--once" ] && ONCE=1
INTERVAL="${QUEUE_INTERVAL:-2}"
KEEP=""; command -v caffeinate >/dev/null 2>&1 && KEEP="caffeinate -i"   # the Mac stays awake while rendering
ALIVE="$ROOT/jobs/.alive"
pulse() { echo "$(date +%s) ${1:--} ${2:-0}" > "$ALIVE"; }
notify() {  # notification on the Mac: notify TITLE TEXT (values as arguments, not as script text)
  command -v osascript >/dev/null 2>&1 || return 0
  osascript -e 'on run argv' -e 'display notification (item 2 of argv) with title (item 1 of argv)' -e 'end run' "$1" "$2" >/dev/null 2>&1 || true
}
trap 'rm -f "$ALIVE"; echo; echo "Queue stopped."; exit 0' INT TERM HUP

echo "Queue running in $ROOT (Ctrl-C stops it). Jobs: $PEND/*.sh"
while true; do
  pulse
  found=0
  for job in "$PEND"/*.sh; do   # sorted by name, folders may contain spaces
    [ -e "$job" ] || continue
    found=1
    name="$(basename "$job" .sh)"
    mv "$job" "$RUN/$name.sh"
    echo "[$(date '+%H:%M:%S')] Start  $name"
    start=$(date +%s)
    pulse "$name" "$start"
    ( cd "$ROOT" && $KEEP bash "$RUN/$name.sh" ) > "$DONE/$name.log" 2>&1
    code=$?
    echo "$code $(( $(date +%s) - start ))" > "$DONE/$name.status"   # exit code and seconds
    mv "$RUN/$name.sh" "$DONE/$name.sh"
    pulse
    short="$(printf '%s' "$name" | sed -E 's/^[0-9]+_[0-9]+_//; s/_/ /g')"; left=$(ls "$PEND"/*.sh 2>/dev/null | wc -l | tr -d ' ')
    if [ "$code" = 0 ]; then notify "Render finished: $short" "$left left in the queue"
    else notify "Render failed: $short" "Exit $code, details: ./film result $name"; fi
    echo "[$(date '+%H:%M:%S')] End    $name (Exit $code, $(( $(date +%s) - start )) s)"
  done
  [ "$ONCE" = 1 ] && [ "$found" = 0 ] && break
  [ "$ONCE" = 1 ] && continue
  sleep "$INTERVAL"
done
rm -f "$ALIVE"
