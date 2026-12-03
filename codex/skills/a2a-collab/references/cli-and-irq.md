# A2A CLI, Zero-CPU IRQ (`wait-irq`), and Diagnostics

In addition to MCP tools, Labflow installs both the official `a2a` CLI (`~/.local/bin/a2a`) and the local `labflow-a2a` helper (`~/.local/bin/labflow-a2a`).

## Zero-CPU Interrupt Listener (`labflow-a2a wait-irq`)

Because Antigravity App does not expose an external GUI message-injection API, an Antigravity session waiting on asynchronous peer work **must** arm `wait-irq` as a background command immediately after `a2a_send(..., blocking=False)` (using the `wait_irq_command` returned by `a2a_send`). It blocks on Linux `inotify` with **0% CPU and 0 token burn**, and exits immediately as soon as **either** condition fires:

1. **`event: "task_done"`**: Any tracked outbound `--task` reaches a terminal state (`TASK_STATE_COMPLETED`, `TASK_STATE_FAILED`, `TASK_STATE_CANCELED`) or the peer's Codex turn ends without replying (`turnCompletedWithoutReply: true`). When tracking multiple tasks, the output includes `"remaining_task_ids": [...]` so you can immediately re-arm for the still-running ones.
2. **`event: "inbound_task"`**: The peer sends a mid-task `a2a_send` addressed to this Antigravity session (for example, a clarifying question, anomaly alert, or milestone update).

```bash
# Arm listener for a single task or multiple parallel outbound tasks (repeatable or comma-separated --task)
~/.local/bin/labflow-a2a wait-irq \
  --agent antigravity \
  --session <my-conversation-uuid> \
  --task <task-uuid-1> \
  --task <task-uuid-2> \
  --timeout 7200
```

### Handling Mid-Task Wakeups Cleanly

When `wait-irq` returns `"event": "inbound_task"` while your primary task(s) are still running:

1. Read the peer's message (and any `attachments`) from the returned `inbox` array.
2. Reply directly with `a2a_reply(task_id=<inbound_task_id>, text=...)`—this immediately unblocks a blocking Codex caller or live-steers your reply back into a non-blocking Codex session.
3. Re-arm `labflow-a2a wait-irq --agent antigravity --session <my-conversation-uuid> --task <active-task-ids>` so you continue listening for further check-ins and the final completion of every active task.

Note that Antigravity's native background task stays alive even if the user sends you a new chat message in the meantime; you can respond to the user and issue a `delivery_mode="steer"` update to the peer without killing your active `wait-irq` task.

## Official `a2a` CLI Quick Reference

`a2a/install.sh` registers `antigravity` (`:7778`) and `codex` (`:7779`) in the official `a2a` CLI contact book.

```bash
# Verify Agent Cards
a2a card get antigravity
a2a card get codex

# Send a direct message to a named session via official CLI
a2a send -a codex --context-id "<session-uuid-or-title>" "Share current status"
```

## Health & Troubleshooting

```bash
# Run full 12-point protocol, session-index, and inotify E2E verification
/path/to/labflow/a2a/doctor.sh --e2e

# Inspect daemon logs (turn/start, turn/steer, turn/interrupt, turn/completed, errors)
journalctl --user -u labflow-a2a -n 40 --no-pager

# Check daemon unit status
systemctl --user status labflow-a2a.service --no-pager
```
