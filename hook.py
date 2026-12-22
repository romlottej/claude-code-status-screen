#!/usr/bin/env python3
"""Claude Code calls this at every step. It writes what Claude is doing into a small file for screen.py.

It never blocks Claude and never prints. Only the plain description of a step is saved, not the command.
"""
import fcntl, json, os, re, sys, time

DIR = os.path.expanduser(os.environ.get("CLAUDE_STATUS_DIR") or "~/.local/state/claude-status")
LONG = 8  # steps shorter than this are not worth a line


def is_question(text):
    """True when the last paragraph ends with a question mark."""
    parts = [p for p in re.split(r"\n\s*\n", text or "") if p.strip()]
    return bool(parts) and re.sub(r"[*_`)\"'\s]+$", "", parts[-1]).endswith("?")


def describe(tool, inp):
    if inp.get("description"):
        return str(inp["description"])
    name = os.path.basename(str(inp.get("file_path") or ""))
    words = {"Read": f"Reading {name}", "Edit": f"Editing {name}", "Write": f"Writing {name}", "Bash": "Running a command",
             "WebSearch": "Searching the web", "WebFetch": "Reading a web page"}
    if tool.startswith("mcp__"):
        return " ".join(tool.split("__")[1:]).replace("_", " ")
    return words.get(tool, tool)


def update(s, d, now):
    """s = what we know about this session, d = what Claude Code just told us."""
    ev, tool = d.get("hook_event_name"), d.get("tool_name", "")
    steps = s.setdefault("steps", [])
    s["seen"] = now
    if ev == "UserPromptSubmit":
        s.update(state="work", what="Thinking", since=now, steps=[])
    elif ev == "Stop":
        waiting = is_question(d.get("last_assistant_message"))
        s.update(state="wait" if waiting else "idle", what="Waiting for your answer" if waiting else "", since=now)
        for x in steps:
            x.setdefault("end", now)
    elif ev == "SessionEnd":
        s.update(state="idle", what="", since=now)
    elif ev == "Notification" and d.get("notification_type") == "permission_prompt":
        s.update(state="wait", what="Waiting for your OK on a step", since=now)
    elif ev == "PreToolUse":
        what = describe(tool, d.get("tool_input") or {})[:120]
        if tool == "AskUserQuestion":
            s.update(state="wait", what="Waiting for your answer", since=now)
        else:
            s.update(state="work", what=what, since=now)
            steps.append({"id": d.get("tool_use_id"), "what": what, "start": now})
    elif ev in ("PostToolUse", "PostToolUseFailure"):
        if s.get("state") == "wait":
            s.update(state="work", what="Thinking", since=now)
        for x in steps:
            if x["id"] == d.get("tool_use_id") and "end" not in x:
                x.update(end=now, failed=ev == "PostToolUseFailure")
        s["steps"] = [x for x in steps if "end" not in x or x["end"] - x["start"] >= LONG][-30:]
    return s


def main():
    d = json.load(sys.stdin)
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    name = re.sub(r"[^\w-]", "", str(d["session_id"]))
    path = os.path.join(DIR, f"session-{name}.json")
    with open(os.path.join(DIR, ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # Claude can run several steps at once
        try:
            with open(path) as f:
                s = json.load(f)
        except (OSError, ValueError):
            s = {}
        s = update(s, d, time.time())
        with open(path + ".tmp", "w") as f:
            json.dump(s, f)
        os.replace(path + ".tmp", path)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
