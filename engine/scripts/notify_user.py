#!/usr/bin/env python3
"""Alert the user that a job needs them (or was submitted). Cross-platform.

Usage:
    python3 apply_mod/scripts/notify_user.py "<Company>: <what you need, one line>"
    python3 apply_mod/scripts/notify_user.py --title "Apply" --mode sound "Acme: type the password"
    python3 apply_mod/scripts/notify_user.py --help

How it alerts comes from workflow.notify in apply_mod/config.json (the user's
choice; "banner" if the key or the file is missing); --mode overrides it once:
  banner  a desktop notification
  sound   a desktop notification plus a sound
  off     no notification (the user chose silence)
The message is always printed to stdout as well, whatever the mode.

Per platform (each step is skipped quietly if the tool is not there):
  macOS    osascript notification; sound: afplay a system sound
  Linux    notify-send; sound: paplay / canberra-gtk-play, else the terminal bell
  Windows  PowerShell: BurntToast toast if that module is installed, else
           `msg` to the current session; sound: a system sound
Exit code is 0 even when no notifier is available (the printed line, the
pane's To do list and the chat reply still tell the user).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"
MODES = ("banner", "sound", "off")


def configured_mode() -> str:
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        mode = str((cfg.get("workflow") or {}).get("notify") or "banner").strip().lower()
    except (OSError, json.JSONDecodeError):
        mode = "banner"
    return mode if mode in MODES else "banner"


def run(cmd: list[str], env: dict | None = None, background: bool = False) -> bool:
    try:
        if background:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
            return True
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, timeout=20)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def notify_macos(title: str, msg: str, sound: bool) -> bool:
    ok = False
    if shutil.which("osascript"):
        # Pass the text as arguments so quotes in the message cannot break the script.
        ok = run(["osascript", "-e", "on run argv", "-e",
                  "display notification (item 2 of argv) with title (item 1 of argv)",
                  "-e", "end run", title, msg])
    if sound and shutil.which("afplay"):
        for name in ("Glass", "Ping", "Funk"):
            path = f"/System/Library/Sounds/{name}.aiff"
            if Path(path).exists():
                run(["afplay", path], background=True)
                break
    return ok


def notify_linux(title: str, msg: str, sound: bool) -> bool:
    ok = run(["notify-send", "--app-name=Apply", title, msg]) if shutil.which("notify-send") else False
    if sound:
        played = False
        for cmd in (["paplay", "/usr/share/sounds/freedesktop/stereo/complete.oga"],
                    ["canberra-gtk-play", "-i", "complete"]):
            if shutil.which(cmd[0]) and (cmd[0] != "paplay" or Path(cmd[1]).exists()):
                played = run(cmd, background=True)
                if played:
                    break
        if not played:
            sys.stdout.write("\a")
            sys.stdout.flush()
    return ok


def notify_windows(title: str, msg: str, sound: bool) -> bool:
    shell = shutil.which("powershell") or shutil.which("pwsh")
    env = dict(os.environ, APPLY_NOTIFY_TITLE=title, APPLY_NOTIFY_MSG=msg)
    ok = False
    if shell:
        script = (
            "if (Get-Module -ListAvailable -Name BurntToast) { "
            "Import-Module BurntToast; New-BurntToastNotification -Text $env:APPLY_NOTIFY_TITLE, $env:APPLY_NOTIFY_MSG; exit 0 } "
            "else { exit 3 }"
        )
        ok = run([shell, "-NoProfile", "-NonInteractive", "-Command", script], env=env)
        if sound:
            run([shell, "-NoProfile", "-NonInteractive", "-Command",
                 "[System.Media.SystemSounds]::Exclamation.Play(); Start-Sleep -Milliseconds 600"], background=True)
    if not ok and shutil.which("msg"):
        ok = run(["msg", os.environ.get("USERNAME", "*"), "/TIME:30", f"{title}: {msg}"])
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 usage=argparse.SUPPRESS)
    ap.add_argument("message", nargs="*", help="one line: what the user needs to do")
    ap.add_argument("--title", default="Apply: needs you", help='notification title (default "Apply: needs you")')
    ap.add_argument("--mode", choices=MODES, help="override workflow.notify for this call")
    a = ap.parse_args()
    msg = " ".join(a.message).strip() or "A job needs you"
    mode = a.mode or configured_mode()

    print(f"[{a.title}] {msg}")
    if mode == "off":
        return 0
    sound = mode == "sound"
    if sys.platform == "darwin":
        ok = notify_macos(a.title, msg, sound)
    elif sys.platform.startswith("win"):
        ok = notify_windows(a.title, msg, sound)
    else:
        ok = notify_linux(a.title, msg, sound)
    if not ok:
        print("(no desktop notifier available; the message above is the notification)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
