# Labflow Unified A2A 1.0 Workbench Layer

`a2a/` provides a single, zero-dependency, host-portable [A2A 1.0](https://a2a-protocol.org/latest/) transport service (`labflow-a2a`) connecting **Antigravity App** (`127.0.0.1:7778`) and **Codex Desktop App** (`127.0.0.1:7779`) at the **individual conversation/session level**, strictly decoupled from upper-level workflow skills (`a2a-collab`, `a2a-research`).

## Core Design

- **Always-On Endpoints**: `labflow-a2a.service` keeps `antigravity` (`:7778`) and `codex` (`:7779`) permanently online across GUI restarts and registers both in the official `a2a` CLI contact book.
- **Session-Level Addressing (`contextId`)**: List and target specific conversations by **UUID**, **conversation title**, `latest`, or `new` (Codex).
- **Local `FilePart` Attachments**: Both `a2a_send` and `a2a_reply` accept `attachments=[...]` local paths encoded as standard A2A 1.0 `FilePart` URIs (`file://...`) with inferred MIME types.
- **New, Cold, Active (`steer` / `interrupt`), and Hot Codex Sessions**: Daemon-driven active Codex turns support immediate mid-turn `turn/steer` (default `delivery_mode="steer"`) or explicit `delivery_mode="interrupt"`; dormant threads revive with full history via `thread/resume`; GUI-owned hot threads wake via `codex queue -c desktop.followUpQueueMode="steer"`.
- **Automatic Reply Push-Back to Codex**: When Codex sends an async (`blocking=False`) message and Antigravity answers via `a2a_reply`, `labflow-a2a` automatically live-steers the reply straight back into the Codex session (with a no-loop footer) instead of requiring Codex to poll `a2a_get_task`.
- **Race-Free Antigravity GUI Interrupt (`wait-irq`)**: Arming `labflow-a2a wait-irq [--task <id1> --task <id2>]` blocks on Linux `inotify` at **0% CPU / 0 tokens** and wakes that exact GUI tab in `<1ms` on either an inbound peer message (`inbound_task`) or completion/failure of any tracked outbound task (`task_done`). Never silently clones App sessions into `agy` CLI.

## Quickstart (New Host Deployment)

```bash
./a2a/install.sh
./a2a/doctor.sh --e2e
```

## MCP Primitives (Shared Across Both Workbenches)

| Tool | Purpose |
| :--- | :--- |
| `a2a_list_agents` | Check online health of `antigravity` (`:7778`) and `codex` (`:7779`) |
| `a2a_list_sessions` | List GUI conversations (`session_id`, `title`, `cwd`, `irq_armed`, `pending_inbox_count`) |
| `a2a_send` | Send message + optional `attachments` to `agent` + `session` (`<UUID \| title \| latest \| new>`), with `delivery_mode` (`steer` \| `interrupt`), `blocking`, and optional Codex overrides (`model`, `effort`, `service_tier`, `approval_policy`, `sandbox`, `title`) |
| `a2a_get_task` | Inspect task status, delivery telemetry, and reply artifacts by `task_id` |
| `a2a_inbox` | Read pending tasks isolated to the current GUI session |
| `a2a_reply` | Attach reply prose + optional `attachments`, mark `TASK_STATE_COMPLETED`, wake Antigravity's `wait-irq`, or auto-steer the reply back into a non-blocking Codex sender |

## CLI & Interrupt Usage

```bash
# Inspect Agent Cards or send messages via official a2a CLI
a2a card get codex
a2a card get antigravity
a2a send -a codex --context-id "Respond to greeting" "Check this hypothesis"

# Arm zero-CPU interrupt wakeup for both mid-task peer messages and outbound task completion
~/.local/bin/labflow-a2a wait-irq --agent antigravity --session <my-session-uuid> --task <outbound-task-uuid>
```
