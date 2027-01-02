#!/usr/bin/env python3
"""Starts Blender so that it can never hang unnoticed. Used by ./film for every Blender call.

Usage:  run_blender.py --name NAME --stall SECONDS -- BLENDER ARGS...     (run from the film folder)

- Blender gets no input (stdin closed), so nothing can wait for typing.
- If Blender prints nothing and writes no file under renders/ for SECONDS, it is stopped (exit 124, "HUNG").
- While it runs, renders/.running/<pid> holds "<name> <start> <last progress>" for ./film running.
"""
import argparse
import os
import queue
import signal
import subprocess
import sys
import threading
import time

STATE_DIR = os.path.join("renders", ".running")


def newest_file(top="renders"):
    """Time of the latest write below `top` (the state folder does not count)."""
    latest = 0.0
    for folder, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if d != ".running"]
        for f in files:
            try:
                latest = max(latest, os.path.getmtime(os.path.join(folder, f)))
            except OSError:
                pass
    return latest


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--stall", type=int, default=600)
    p.add_argument("command", nargs=argparse.REMAINDER)
    a = p.parse_args()
    cmd = a.command[1:] if a.command[:1] == ["--"] else a.command

    child = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def stop():
        child.terminate()
        try:
            child.wait(10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()

    def on_signal(number, _frame):   # Ctrl+C, closed window or a caller that gives up: Blender must not stay behind
        stop()
        sys.exit(128 + number)

    for s in ("SIGINT", "SIGTERM", "SIGHUP"):       # Windows has no SIGHUP
        if hasattr(signal, s):
            signal.signal(getattr(signal, s), on_signal)

    start = progress = noted = time.time()
    state = os.path.join(STATE_DIR, str(os.getpid()))

    def note():
        try:
            os.makedirs(STATE_DIR, exist_ok=True)
            with open(state, "w", encoding="utf-8") as f:
                f.write(f"{a.name.replace(' ', '_')} {int(start)} {int(progress)}\n")
        except OSError:
            pass

    hung = False
    note()
    try:
        # a thread reads, because Windows cannot wait for a pipe with a time limit
        chunks = queue.Queue()

        def reader():
            out = child.stdout.fileno()
            while True:
                data = os.read(out, 65536)
                chunks.put(data)
                if not data:
                    return

        threading.Thread(target=reader, daemon=True).start()
        open_pipe = True
        while open_pipe or child.poll() is None:
            data = None
            if open_pipe:
                try:
                    data = chunks.get(timeout=1.0)
                except queue.Empty:
                    pass
            if data is not None:
                if data:
                    progress = time.time()
                    try:
                        sys.stdout.buffer.write(data)
                        sys.stdout.buffer.flush()
                    except OSError:
                        pass
                else:
                    open_pipe = False
            elif not open_pipe:
                time.sleep(0.2)
            now = time.time()
            if now - noted >= min(10, a.stall / 4):
                noted = now
                if now - progress >= min(30, a.stall / 2):   # silent: a render may still be writing pictures
                    progress = max(progress, newest_file())
                note()
                if a.stall > 0 and now - progress >= a.stall and child.poll() is None:
                    hung = True
                    stop()
                    break
    finally:
        try:
            os.remove(state)
        except OSError:
            pass

    if hung:
        print(f"\nERROR HUNG: Blender printed nothing and wrote no file for {int(a.stall)} s, so it was stopped. "
              f"Check the script for a loop or a wait; raise STALL_TIMEOUT in film.conf only if one picture really takes that long.",
              flush=True)
        return 124
    code = child.wait()
    return 128 - code if code < 0 else code


sys.exit(main())
