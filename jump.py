#!/usr/bin/env python3
"""
jump.py SLOT

Read ~/.local/share/windowmarks.json for SLOT and jump to that window:
  1) try saved win_xid
  2) else search by wm_class (or wm_name fallback)
     - if multiple matches, pick window with largest _NET_WM_USER_TIME
  3) focus chosen window with xdotool
  4) if none found, attempt to launch using saved cmdline and poll for new window

Dependencies: xdotool, xprop (x11-utils), notify-send (libnotify-bin optional)
"""

import json
import os
import subprocess
import sys
import time

BOOKMARK_PATH = os.path.expanduser("~/.local/share/windowmarks.json")
POLL_INTERVAL = 0.25
POLL_TIMEOUT = 8.0  # seconds to wait after launching

def run(cmd):
    """Run cmd (list) and return stdout stripped. Return '' on failure."""
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, text=True)
        return out.strip()
    except subprocess.CalledProcessError:
        return ""
    except FileNotFoundError:
        return ""

def notify(title, body):
    try:
        subprocess.Popen(["notify-send", title, body])
    except Exception:
        pass

def load_bookmarks():
    try:
        with open(BOOKMARK_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def xid_exists(xid):
    if not xid:
        return False
    # xdotool windowexists returns 0 exit code if exists. we mimic that by calling it
    try:
        subprocess.check_call(["xdotool", "windowexists", xid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except subprocess.CalledProcessError:
        return False
    except FileNotFoundError:
        return False

def activate_xid(xid):
    if not xid:
        return False
    try:
        subprocess.check_call(["xdotool", "windowactivate", "--sync", xid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False

def search_by_class(wm_class):
    if not wm_class:
        return []
    out = run(["xdotool", "search", "--class", wm_class])
    if not out:
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]

def search_by_name(wm_name):
    if not wm_name:
        return []
    out = run(["xdotool", "search", "--name", wm_name])
    if not out:
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]

def get_user_time(xid):
    if not xid:
        return 0
    out = run(["xprop", "-id", xid, "_NET_WM_USER_TIME"])
    if "=" in out:
        try:
            val = out.split("=", 1)[1].strip()
            return int(val.split()[0])
        except Exception:
            return 0
    return 0

def pick_most_recent(xids):
    """Pick xid with largest _NET_WM_USER_TIME; fallback to first."""
    best = None
    best_time = -1
    for x in xids:
        t = get_user_time(x)
        if t > best_time:
            best_time = t
            best = x
    return best or (xids[0] if xids else None)

def attempt_launch(cmdline):
    """Attempt to launch cmdline. Returns True if a launch was started."""
    if not cmdline:
        return False
    try:
        # run in background, start new session so it doesn't get killed with this script
        subprocess.Popen(cmdline, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except Exception:
        return False

def find_and_activate(entry):
    xid = entry.get("win_xid") or ""
    if xid and xid_exists(xid):
        if activate_xid(xid):
            return True
    wm_class = entry.get("wm_class") or ""
    candidates = search_by_class(wm_class)
    if not candidates:
        wm_name = entry.get("wm_name") or ""
        candidates = search_by_name(wm_name)
    if candidates:
        chosen = pick_most_recent(candidates)
        if chosen and activate_xid(chosen):
            return True
    return False

def main():
    if len(sys.argv) < 2:
        print("usage: jump.py SLOT", file=sys.stderr)
        sys.exit(2)
    slot = str(sys.argv[1])
    bookmarks = load_bookmarks()
    entry = bookmarks.get(slot)
    if not entry:
        notify("Jump failed", f"slot {slot} not set")
        sys.exit(1)

    if find_and_activate(entry):
        sys.exit(0)

    # No running window found — attempt to launch using cmdline (if any)
    cmdline = entry.get("cmdline") or ""
    launched = False
    if cmdline:
        launched = attempt_launch(cmdline)
        if not launched:
            # sometimes cmdline is awkward try the first token as fallback
            first = cmdline.split()[0]
            launched = attempt_launch(first) if first else False

    if launched:
        wm_class = entry.get("wm_class") or ""
        wm_name  = entry.get("wm_name") or ""
        deadline = time.time() + POLL_TIMEOUT
        while time.time() < deadline:
            cands = search_by_class(wm_class)
            if cands:
                chosen = pick_most_recent(cands)
                if chosen and activate_xid(chosen):
                    sys.exit(0)
            cands = search_by_name(wm_name)
            if cands:
                chosen = pick_most_recent(cands)
                if chosen and activate_xid(chosen):
                    sys.exit(0)
            time.sleep(POLL_INTERVAL)
        notify("Jump failed", f"No window appeared for slot {slot} after launch")
        sys.exit(1)

    notify("Jump failed", f"No running window found for slot {slot} and no launch command available")
    sys.exit(1)

if __name__ == "__main__":
    main()

