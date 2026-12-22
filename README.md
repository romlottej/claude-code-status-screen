# claude-code-status-screen

Shows what Claude Code is doing on an old laptop or a second monitor. When Claude is waiting for you, it says so in big yellow letters, so you don't have to keep checking the terminal.

![The status screen](screen.png)

Two small Python files, no packages. Steps are shown in plain words. The commands themselves are not saved.

## Set it up

1. Clone this repo into your home folder.
2. Copy the `hooks` part of `settings-example.json` into `~/.claude/settings.json`. If you already have hooks there, add these next to them.
3. Start a new Claude Code session, and in another terminal run:

       python3 ~/claude-code-status-screen/screen.py

`Ctrl+C` closes the screen.

## On another computer

Claude and the screen need one folder both can reach, for example over NFS or SSHFS.

- For Claude, put the folder in front of the command in every hook: `CLAUDE_STATUS_DIR=/mnt/share/status python3 ~/claude-code-status-screen/hook.py`
- On the other computer: `python3 screen.py --claude /mnt/share/status`

Over a shared folder the screen can be a few seconds behind.

## Together with spare-computer-worker

If that computer also takes over slow jobs with [spare-computer-worker](https://github.com/romlottej/spare-computer-worker), the screen shows the running job and the last four.

A progress bar appears only when the job reports a number such as `120/600`. Otherwise you see how long it has been running, not a bar stuck at 0%.

## Good to know

- "Waiting" means that Claude's last paragraph ends with a question mark, or that it needs your OK for a step.
- If you interrupt Claude, no message is sent. The screen then forgets the session after 10 minutes, or after 3 hours if a step was running.
- Work that Claude starts in the background counts as finished as soon as it has started.
- The step descriptions are on the screen for anyone who walks by.
- Processor and memory use are shown on Linux only.

Tested on Linux. Tests: `pip install pytest`, then `pytest`.

Idea and testing: Bence Gregus. The code was written with Claude Code. MIT licence. Not an Anthropic product.
