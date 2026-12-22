#!/usr/bin/env python3
"""Shows what Claude Code is doing, in any terminal. Good for an old laptop or a second monitor.

  screen.py                 what Claude is doing on this computer
  screen.py --claude DIR    the status folder is somewhere else, for example on a shared drive
  screen.py --jobs DIR      job folder of spare-computer-worker (default ~/.local/state/offload)
  screen.py --once          draw once and stop
"""
import argparse, glob, json, os, shutil, time

B, D, X = "\033[1m", "\033[2m", "\033[0m"
RED, GREEN, YELLOW, CYAN = "\033[31m", "\033[32m", "\033[33m", "\033[36m"
QUIET, STUCK, OLD = 600, 3 * 3600, 12 * 3600


def clean(text):
    return "".join(c for c in str(text) if c.isprintable())


def clock(seconds):
    s = max(0, int(seconds))
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def bar(part, width, colour):
    n = round(max(0, min(1, part)) * width)
    return f"{colour}{'█' * n}{D}{'░' * (width - n)}{X}"


def load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def sessions(folder, now):
    out = []
    for f in glob.glob(os.path.join(folder, "session-*.json")):
        s = load(f)
        if not s:
            continue
        quiet = now - s.get("seen", 0)
        running = any("end" not in x for x in s.get("steps", []))
        # Claude sends no message when it is interrupted or closed: after a while, stop believing the file
        if s.get("state") == "work" and quiet < (STUCK if running else QUIET) or s.get("state") == "wait" and quiet < OLD:
            out.append(s)
    return sorted(out, key=lambda s: (s["state"] != "wait", s["since"]))


def machine(before):
    """Processor and memory use (Linux only)."""
    try:
        with open("/proc/stat") as f:
            v = list(map(int, f.readline().split()[1:9]))
        with open("/proc/meminfo") as f:
            m = {k: int(x.split()[0]) for k, x in (line.split(":") for line in f)}
    except (OSError, ValueError):
        return None, before
    now = (v[3] + v[4], sum(v))
    cpu = 1 - (now[0] - before[0]) / max(1, now[1] - before[1]) if before else 0
    return (cpu, (m["MemTotal"] - m["MemAvailable"]) / 2**20, m["MemTotal"] / 2**20), now


def frame(width, now, talks, job, history, mach):
    L = [f"{B}CLAUDE CODE{X}" + " " * max(1, width - 16) + f"{B}{time.strftime('%H:%M', time.localtime(now))}{X}", D + "─" * width + X]
    for s in talks:
        L.append("")
        if s["state"] == "wait":
            L += [f"{B}{YELLOW}?? {clean(s['what']).upper()}{X}", f"   for {clock(now - s['since'])}"]
            continue
        L += [f"{B}{GREEN}>> WORKING{X}  {B}{clean(s['what'])[:width - 12]}{X}", f"   for {clock(now - s['since'])}"]
        steps = s.get("steps", [])
        done = sum("end" in x for x in steps)
        if done:
            L.append(f"   {D}longer steps finished: {done}{X}")
        for x in [x for x in steps if "end" in x][-4:]:
            mark = f"{RED}[!!]{X}" if x.get("failed") else f"{GREEN}[OK]{X}"
            L.append(f"   {mark} {clean(x['what'])[:width - 20]:<{width - 20}} {D}{clock(x['end'] - x['start']):>8}{X}")
    if job:
        L += ["", f"{B}{CYAN}>> HELPER{X}   {B}{clean(job['label'])[:width - 12]}{X}", f"   for {clock(now - job['start'])}"]
        if job.get("total"):  # no number known = no bar, instead of a bar stuck at 0%
            L.append(f"   {bar(job['n'] / job['total'], width - 24, CYAN)} {job['n']}/{job['total']}  {100 * job['n'] // job['total']}%")
    if not talks and not job:
        L += ["", f"{D}-- nothing is running{X}"]
    if history:
        L += ["", f"{B}LAST JOBS{X}"]
        for h in history:
            mark = f"{GREEN}OK  {X}" if h["rc"] == 0 else f"{RED}FAIL{X}"
            L.append(f"   {mark} {time.strftime('%H:%M', time.localtime(h['end']))}  {clean(h['label'])[:width - 26]:<{width - 26}} {D}{clock(h['end'] - h['start']):>8}{X}")
    if mach:
        cpu, used, total = mach
        L += ["", f"{B}THIS COMPUTER{X}", f"   CPU  {bar(cpu, width - 24, YELLOW)} {100 * cpu:3.0f}%",
              f"   RAM  {bar(used / total, width - 24, YELLOW)} {used:.1f}/{total:.1f} GB"]
    return L


def jobs(folder):
    try:
        with open(os.path.join(folder, "history.jsonl")) as f:
            history = [json.loads(x) for x in f.read().splitlines()[-4:]][::-1]
    except (OSError, ValueError):
        history = []
    return load(os.path.join(folder, "current.json")), history


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--claude", default=os.environ.get("CLAUDE_STATUS_DIR") or "~/.local/state/claude-status")
    ap.add_argument("--jobs", default="~/.local/state/offload")
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    before = None
    _, before = machine(before)
    try:
        while True:
            time.sleep(0.3 if a.once else 2)
            cols, rows = shutil.get_terminal_size((90, 40))
            mach, before = machine(before)
            now = time.time()
            lines = frame(max(50, cols - 1), now, sessions(os.path.expanduser(a.claude), now), *jobs(os.path.expanduser(a.jobs)), mach)
            if a.once:
                print("\n".join(lines))
                return
            print("\033[?25l\033[H" + "\n".join(x + "\033[K" for x in lines[:rows - 1]) + "\033[J", end="", flush=True)
    except KeyboardInterrupt:
        print()
    finally:
        if not a.once:
            print("\033[?25h", end="")


if __name__ == "__main__":
    main()
