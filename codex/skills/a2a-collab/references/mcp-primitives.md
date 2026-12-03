# A2A MCP Primitives Reference

Both Antigravity (`:7778`) and Codex (`:7779`) expose the same six deterministic MCP tools backed by the local `labflow-a2a` daemon.

## Tool Inventory

| Tool | Purpose | Key Parameters |
| --- | --- | --- |
| `a2a_list_agents` | Verify local A2A workbench endpoints are online | none |
| `a2a_list_sessions` | Discover GUI conversations, `session_id` (`contextId`), `title`, `cwd`, `irq_armed`, and `pending_inbox_count` | `agent` (`codex` \| `antigravity` \| `all`), `query`, `cwd`, `limit` |
| `a2a_send` | Send a natural-language message (and optional local file attachments) to a target session | `agent`, `session`, `text`, `attachments`, `cwd`, `delivery_mode` (`steer` \| `interrupt`), `blocking`, `timeout_sec`, plus Codex overrides (`model`, `effort`, `service_tier`, `approval_policy`, `sandbox`, `title`) |
| `a2a_get_task` | Inspect current `Task` state (`WORKING` / `COMPLETED` / `FAILED` / `CANCELED`), `metadata.delivery`, `metadata.replyPushDelivery`, and reply artifacts | `agent`, `task_id` |
| `a2a_inbox` | Read pending inbound tasks isolated to the calling session (needed only when a message exceeds the 12,000-char inline bubble limit or when polling manually) | `session` (`auto` \| `all` \| UUID/title) |
| `a2a_reply` | Complete an inbound `task_id` with reply prose and optional `attachments`, immediately unblocking blocking senders, waking Antigravity's `wait-irq`, or live-steering the reply back into a non-blocking Codex sender | `task_id`, `text`, `attachments` |

## Choosing `a2a_send` vs `a2a_reply`

- **Use `a2a_reply(task_id=...)`** only when answering/closing an inbound task that was sent to you. Completing a task transitions it permanently to `TASK_STATE_COMPLETED`, signals Antigravity's `--task` watcher, and automatically live-steers the reply back into Codex if Codex was not blocked waiting on `a2a_send`.
- **Use `a2a_send(agent=..., session=...)`** when initiating work, sending a mid-task course correction (`delivery_mode="steer"`), asking a clarifying question mid-flight, or posting a milestone update while keeping the primary task open.
- **Blocking vs async**: Use `blocking=True` (with reasonable `timeout_sec`, e.g., `60–120`) for quick clarifying questions that expect an immediate short answer. Use `blocking=False` for multi-minute implementation, search, or compute tasks—and on Antigravity, **always** arm the returned `wait_irq_command` immediately so the peer's reply wakes your session automatically.

## Local File Attachments (`FilePart`)

Pass absolute local file paths in `attachments=[...]` on either `a2a_send` or `a2a_reply`. `labflow-a2a` encodes them as standard A2A 1.0 `FilePart` URIs (`file://...`) with inferred MIME types and also renders a clean `[附件 / Local Attachments]` block in Codex chat bubbles so the peer can inspect images, videos, JSON manifests, diffs, or logs directly on disk.

```json
{
  "task_id": "<task-uuid>",
  "text": "Evaluation finished. Summary metrics in body; plots and report attached.",
  "attachments": [
    "/abs/path/to/report.json",
    "/abs/path/to/preview.jpg",
    "/abs/path/to/rollout.mp4"
  ]
}
```

## Codex Session Creation & Override Parameters

When `agent="codex"` and `session="new"` (or resuming a cold thread), `a2a_send` accepts optional session controls:

- `cwd`: Absolute workspace directory for the new thread (aligns sidebar project grouping).
- `title`: Human-readable sidebar thread name (`thread/name/set`).
- `model`, `effort`, `service_tier`: Optional per-turn/session overrides (for example, `model="gpt-6.2-astra"`, `effort="max"`, `service_tier="default"`). Omit them to inherit the user's `~/.codex/config.toml` defaults unless a specific profile was requested.
- `approval_policy` (default `"never"`) and `sandbox` (default `"danger-full-access"`): Passed via documented `codex app-server` `thread/start`, `thread/resume`, and `turn/start` schemas so unattended daemon turns never deadlock waiting on an absent interactive modal.
