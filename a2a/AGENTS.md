# labflow — Unified A2A 1.0 Workbench Transport Layer

Read [../AGENTS.md](../AGENTS.md) for repository conventions. This directory owns the cross-workbench **Agent2Agent (A2A 1.0) transport, session-addressing, and interrupt layer** for Labflow.

## Architectural Boundary (Pure Primitives, Zero Policy)

- **Strict 1:1 A2A 1.0 mapping**:
  - **A2A `Agent`** = Workbench application (`antigravity` permanently online at `http://127.0.0.1:7778`; `codex` permanently online at `http://127.0.0.1:7779`). Neither endpoint goes offline when a desktop GUI restarts.
  - **A2A `contextId`** = Concrete GUI conversation/session (`conversation_id` in Antigravity App `conversation_summaries.db`; `thread_id` in Codex Desktop `session_index.jsonl` / `sessions/*.jsonl`), addressable by UUID, conversation title substring, `latest`, or `new` (Codex).
  - **A2A `Task` (`taskId`)** = Single request-reply exchange (`TASK_STATE_SUBMITTED` → `TASK_STATE_WORKING` → `TASK_STATE_COMPLETED` / `TASK_STATE_FAILED` / `TASK_STATE_CANCELED`) carrying text and optional local `FilePart` attachments.
- **Transport Neutrality & Harness Isolation (RSI Principle)**: `a2a/` is strictly a connection, addressing, and delivery layer. Never interfere with or wrap a peer application's own internal harness loop (for example, do not override Codex's intra-turn async wait/poll behavior or Antigravity's reactive background-task runtime). Upper-level collaboration norms live in skills (`a2a-collab`, `a2a-research`), never inside `labflow_a2a/`.
- **Zero hidden fallback policies**: Messages addressed to an Antigravity App session stay strictly inside that `conversation_id`'s isolated mailbox and never silently invoke `agy` CLI to clone/fork the thread. If the target GUI tab has not armed `wait-irq`, the task deterministically remains `TASK_STATE_WORKING` in that session's inbox and emits a desktop notification.
- **Unified Codex new/cold/active/hot state machine**:
  - `session="new"`: starts a thread via `codex app-server --stdio` with `Codex Desktop` client identity (`source="vscode"`), passes documented `approvalPolicy` (default `"never"`), `sandbox` (default `"danger-full-access"`), `serviceTier` (default `"default"` standard speed via `LABFLOW_A2A_CODEX_SERVICE_TIER` so A2A never silently inherits a host GUI's `priority`/fast tier; callers may explicitly pass `service_tier="fast"` or `"inherit"`), and optional `model` / `effort` / `title`, and drives the initial turn to its exact parent `(threadId, turnId)` `turn/completed` (filtering out multiplexed subagent `turn/completed` notifications).
  - Existing session (active in `labflow-a2a`'s own `app-server`): supports two `delivery_mode` primitives — default `steer` (immediate live mid-turn injection via official `turn/steer`) and optional `interrupt` (`turn/interrupt` followed by clean `thread/resume` + `turn/start`). Legacy `"queue"` mode is retired and maps to `"steer"`.
  - Existing session (cold/dormant): `thread/resume` succeeds on `app-server --stdio` and drives `turn/start` to `turn/completed` without `<turn_aborted>` disconnects.
  - Existing session (hot/open in Codex Desktop GUI): `thread/resume` detects `already has an active writer` in `<50ms` and dispatches via native `codex queue -c desktop.followUpQueueMode="steer" --thread <UUID>`. When `delivery_mode` is `"interrupt"` (or `"steer"` while `~/.codex/config.toml` sets `[desktop].followUpQueueMode != "steer"`), Labflow flags the exact degradation explicitly (`codex_hot_gui_queued_*_degraded`, `metadata.deliveryDegraded=true`, `metadata.deliveryWarning`, plus a non-blocking desktop alert) instead of silently pretending live `turn/steer` succeeded. Default daemon turn timeout is `LABFLOW_A2A_TURN_TIMEOUT_SEC=14400` (4h).
- **Live reply push-back to non-blocking Codex senders**: When `complete_task()` finishes an inbound task whose `fromAgent == "codex"` and no caller is currently blocked in `create_and_dispatch()` (e.g., Codex sent `blocking=False` or its blocking call already timed out), `labflow-a2a` automatically live-steers the reply (`format_reply_push_message`) back into that Codex session (`metadata.replyPushDelivery`) with a clear no-reply-loop footer—so Codex receives answers immediately without polling `a2a_get_task`.
- **Bidirectional zero-CPU IRQ (`wait-irq`)**: `labflow-a2a wait-irq --agent <agent> --session <sid> [--task <id1> --task <id2>]` (also accepts comma-separated `--task id1,id2`) wakes immediately on Linux `inotify` for either a new `inbound_task` (mid-task peer question/update) or `task_done` (when any tracked task completes/fails or the peer's Codex turn terminates), reporting `remaining_task_ids` when multiple tasks are watched. For Antigravity `a2a_send` calls that return `TASK_STATE_WORKING`, the MCP wrapper attaches a ready-to-run `wait_irq_command`.

## Tracked Vs. Host-Local State

- **Tracked in Git (`a2a/`)**: `labflow_a2a/` (`__init__.py`, `config.py`, `sessions.py`, `codex_driver.py`, `coordinator.py`, `http_server.py`, `mcp_server.py`, `irq.py`, `cli.py`), `install.sh`, `doctor.sh`, `README.md`, `AGENTS.md`.
- **Host-local only (never commit)**: `~/.local/bin/a2a`, `~/.local/bin/labflow-a2a`, `~/.local/share/labflow-a2a/`, `~/.local/state/labflow-a2a/` (persisted tasks and per-session `armed.json` / `irq.json`), `~/.config/systemd/user/labflow-a2a.service`, and host config backups (`*.bak-*`).

## Validation

```bash
bash -n a2a/install.sh a2a/doctor.sh
python3 -m py_compile a2a/labflow_a2a/*.py
./a2a/install.sh
./a2a/doctor.sh --e2e
```
