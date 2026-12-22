import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import hook, screen


def ev(name, **k):
    return {"hook_event_name": name, "session_id": "abc", **k}


def step(i, what, t0, t1, s):
    hook.update(s, ev("PreToolUse", tool_name="Bash", tool_use_id=i, tool_input={"description": what, "command": "secret"}), t0)
    hook.update(s, ev("PostToolUse", tool_name="Bash", tool_use_id=i), t1)


def text(s, now, job=None, history=()):
    return "\n".join(screen.frame(80, now, [s] if s else [], job, list(history), None))


def test_question():
    assert hook.is_question("All done.\n\nShould I send it?")
    assert hook.is_question("**Is it OK?**")
    assert not hook.is_question("Why? Because.\n\nDone.")
    assert not hook.is_question(None)


def test_steps_and_waiting():
    s = {}
    hook.update(s, ev("UserPromptSubmit"), 0)
    step("1", "Long one", 1, 20, s)
    step("2", "Short one", 21, 22, s)
    assert [x["what"] for x in s["steps"]] == ["Long one"]
    assert "secret" not in json.dumps(s)
    hook.update(s, ev("Stop", last_assistant_message="Which one?"), 30)
    assert s["state"] == "wait" and "WAITING FOR YOUR ANSWER" in text(s, 40)
    hook.update(s, ev("Stop", last_assistant_message="Done."), 50)
    assert s["state"] == "idle"


def test_permission():
    s = hook.update({}, ev("Notification", notification_type="permission_prompt"), 0)
    assert s["state"] == "wait"
    assert hook.update(s, ev("PostToolUse", tool_use_id="x"), 5)["state"] == "work"


def test_bar_only_with_a_number():
    job = {"label": "render", "start": 0}
    assert "%" not in text(None, 10, job)
    assert "50%" in text(None, 10, {**job, "n": 30, "total": 60})


def test_old_sessions_disappear(tmp_path):
    (tmp_path / "session-a.json").write_text(json.dumps({"state": "work", "what": "x", "since": 0, "seen": 0, "steps": []}))
    assert screen.sessions(str(tmp_path), 100)
    assert not screen.sessions(str(tmp_path), 5000)


def test_no_terminal_codes_from_outside():
    assert "\033]" not in text({"state": "work", "what": "\033]0;x\a", "since": 0, "steps": []}, 1)


def test_hook_program(tmp_path):
    run = lambda data: subprocess.run([sys.executable, str(ROOT / "hook.py")], input=data, text=True, capture_output=True, env={"CLAUDE_STATUS_DIR": str(tmp_path)})
    r = run(json.dumps(ev("UserPromptSubmit")))
    assert (r.returncode, r.stdout) == (0, "")
    assert json.loads((tmp_path / "session-abc.json").read_text())["state"] == "work"
    assert run("broken").returncode == 0
