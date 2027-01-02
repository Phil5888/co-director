#!/usr/bin/env bash
# Double-click in the Finder: starts render queue and review tool (./film start) and opens the browser.
# Leave the window open; closing it or Ctrl+C ends both. First time: right-click → Open, if macOS asks.
cd "$(dirname "$0")" || exit 1
printf '\033]0;Film: review and queue\007'
./film start
status=$?
[ $status -ne 0 ] && { echo; echo "Something went wrong (code $status). Send these lines to the assistant."; read -r -p "Press Enter to close the window." _; }
exit $status
