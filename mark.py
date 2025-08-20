#!/usr/bin/env python3
"""
mark.py SLOT
Record metadata about the currently focused X11 window into
~/.local/share/windowmarks.json under the key SLOT (string).
Dependencies: xdotool, xprop (part of x11-utils).
"""

import subprocess
import json
import os
import sys
import tempfile
from datetime import datetime

BOOKMARK_PATH = os.path.expanduser("~/.local/share/windowmarks.json")

def run(cmd):
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, text=True)
        return out.strip()
    except subprocess.CalledProcessError:
        return ""

def get_active_xid():
    return run(["xdotool", "getactivewindow"])

def get_window_name(xid):
    if not xid:
        return ""
    return run(["xdotool", "getwindowname", xid])

def get_wm_class(xid):
    if not xid:
        return ""
    # xprop output example: WM_CLASS(STRING) = "gedit", "Gedit"
    out = run(["xprop", "-id", xid, "WM_CLASS"])
    if not out:
        return ""
    parts = []
    q = False
    cur = ""
    for ch in out:
        if ch == '"':
            if q:
                parts.append(cur)
                cur = ""
                q = False
            else:
                q = True
            continue
        if q:
            cur += ch
    if parts:
        return parts[-1]
    return ""

def get_net_wm_pid(xid):
    if not xid:
        return ""
    out = run(["xprop", "-id", xid, "_NET_WM_PID"])
    if "=" in out:
        try:
            return out.split("=",1)[1].strip()
        except Exception:
            return ""
    return ""

def get_cmdline_from_pid(pid):
    if not pid:
        return ""
    path = f"/proc/{pid}/cmdline"
    try:
        with open(path, "rb") as f:
            data = f.read()
        parts = [p.decode(errors="replace") for p in data.split(b"\0") if p]
        return " ".join(parts)
    except Exception:
        return ""

def read_bookmarks():
    try:
        with open(BOOKMARK_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        return {}

def atomic_write(path, obj):
    dirn = os.path.dirname(path)
    os.makedirs(dirn, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dirn)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except Exception:
                pass

def main():
    if len(sys.argv) < 2:
        print("usage: mark.py SLOT")
        sys.exit(2)
    slot = str(sys.argv[1])

    xid = get_active_xid()
    wm_class = get_wm_class(xid)
    wm_name = get_window_name(xid)
    pid = get_net_wm_pid(xid)
    cmdline = get_cmdline_from_pid(pid) if pid else ""

    entry = {
        "saved_at": datetime.utcnow().isoformat() + "Z",
        "win_xid": xid,
        "wm_class": wm_class,
        "wm_name": wm_name,
        "net_wm_pid": pid,
        "cmdline": cmdline
    }

    bookmarks = read_bookmarks()
    bookmarks[slot] = entry
    atomic_write(BOOKMARK_PATH, bookmarks)

    try:
        subprocess.Popen(["notify-send", "Window bookmarked", f"slot {slot}: {wm_class or wm_name or xid}"])
    except Exception:
        pass

if __name__ == "__main__":
    main()

