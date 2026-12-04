#!/usr/bin/env python3
"""Earpiece: log which process triggers macOS system sounds.

Source: systemsoundserverd "Incoming Request" lines in the unified log.
Output: JSONL at ~/Library/Logs/Earpiece/sounds.jsonl

Usage:
  earpiece.py run                 stream and log (foreground)
  earpiece.py report [--hours N]  summarize logged sounds by process
  earpiece.py tail                follow the JSONL log
  earpiece.py install             install + start a LaunchAgent
  earpiece.py uninstall           stop + remove the LaunchAgent
"""
import argparse, json, os, plistlib, re, subprocess, sys, time
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

LOG_DIR = Path.home() / "Library/Logs/Earpiece"
LOG_FILE = LOG_DIR / "sounds.jsonl"
LABEL = "com.si.earpiece"
PLIST = Path.home() / f"Library/LaunchAgents/{LABEL}.plist"
PREDICATE = 'process == "systemsoundserverd" AND eventMessage CONTAINS "Incoming Request"'
REQ = re.compile(r"actionID (\d+), inClientPID (\d+)\((.*?)\)")


def sh(*args):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=3).stdout.strip()
    except Exception:
        return ""


def bundle_for(path):
    """Walk up from an executable path to the enclosing .app and read its bundle id."""
    p = Path(path)
    for parent in [p, *p.parents]:
        if parent.suffix == ".app":
            try:
                with open(parent / "Contents/Info.plist", "rb") as f:
                    return parent.name, plistlib.load(f).get("CFBundleIdentifier")
            except Exception:
                return parent.name, None
    return None, None


def describe(pid):
    """Resolve full path, bundle, and parent for a PID. Must run immediately; PIDs vanish."""
    out = sh("ps", "-o", "ppid=,comm=", "-p", str(pid))
    if not out:
        return {"gone": True}
    ppid, _, exe = out.strip().partition(" ")
    exe = exe.strip()
    app, bid = bundle_for(exe)
    info = {"exe": exe, "app": app, "bundle_id": bid, "ppid": int(ppid)}
    pcomm = sh("ps", "-o", "comm=", "-p", ppid)
    if pcomm:
        info["parent_exe"] = pcomm
    return info


def run():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    cmd = ["/usr/bin/log", "stream", "--style", "ndjson", "--level", "default", "--predicate", PREDICATE]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
    print(f"earpiece: streaming, writing to {LOG_FILE}", file=sys.stderr)
    with open(LOG_FILE, "a", buffering=1) as out:
        for line in proc.stdout:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            m = REQ.search(ev.get("eventMessage", ""))
            if not m:
                continue
            action, pid, name = int(m[1]), int(m[2]), m[3]
            rec = {"ts": ev.get("timestamp"), "pid": pid, "name": name, "action_id": action}
            rec.update(describe(pid))
            out.write(json.dumps(rec) + "\n")
            who = rec.get("app") or rec.get("exe") or name
            print(f"{rec['ts']}  {who}  (pid {pid}, action {action})")
    return proc.wait()


def read_records(hours):
    if not LOG_FILE.exists():
        return []
    cutoff = datetime.now() - timedelta(hours=hours)
    recs = []
    for line in LOG_FILE.read_text().splitlines():
        try:
            r = json.loads(line)
            if datetime.strptime(r["ts"][:19], "%Y-%m-%d %H:%M:%S") >= cutoff:
                recs.append(r)
        except Exception:
            continue
    return recs


def report(hours):
    recs = read_records(hours)
    if not recs:
        print(f"No sounds logged in the last {hours}h.")
        return
    c = Counter((r.get("app") or r.get("exe") or r["name"]) for r in recs)
    print(f"{len(recs)} sound requests in the last {hours}h:")
    for who, n in c.most_common():
        print(f"{n:5d}  {who}")


def install():
    script = Path(__file__).resolve()
    plist = {
        "Label": LABEL,
        "ProgramArguments": [sys.executable, str(script), "run"],
        "RunAtLoad": True,
        "KeepAlive": True,
        "StandardErrorPath": str(LOG_DIR / "earpiece.err"),
    }
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    with open(PLIST, "wb") as f:
        plistlib.dump(plist, f)
    uid = os.getuid()
    subprocess.run(["launchctl", "bootout", f"gui/{uid}/{LABEL}"], capture_output=True)
    subprocess.run(["launchctl", "bootstrap", f"gui/{uid}", str(PLIST)], check=True)
    print(f"Installed and started {LABEL}")


def uninstall():
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    PLIST.unlink(missing_ok=True)
    print(f"Removed {LABEL}. Log kept at {LOG_FILE}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="run", choices=["run", "report", "tail", "install", "uninstall"])
    ap.add_argument("--hours", type=float, default=24)
    a = ap.parse_args()
    if a.cmd == "run":
        sys.exit(run())
    elif a.cmd == "report":
        report(a.hours)
    elif a.cmd == "tail":
        os.execvp("tail", ["tail", "-n", "20", "-f", str(LOG_FILE)])
    elif a.cmd == "install":
        install()
    else:
        uninstall()


if __name__ == "__main__":
    main()
