# Codex Delivery Modes (`steer` / `queue` / `interrupt`) and Writer-Lock States

How a message arrives at a Codex session depends on **who currently holds that thread's `app-server` writer lock** (`~/.codex/thread-writer-locks/`) and which `delivery_mode` you pass to `a2a_send`.

## State Matrix

| Codex Thread State | Who Holds Writer Lock | `delivery_mode="steer"` (Default) | `delivery_mode="queue"` | `delivery_mode="interrupt"` |
| --- | --- | --- | --- | --- |
| **New (`session="new"`)** | `labflow-a2a` creates thread via `thread/start` | Starts initial turn immediately (`codex_new_session_started`) | Same | Same |
| **Cold / Idle** | Nobody | Resumes via `thread/resume` + `turn/start` (`codex_cold_session_resumed`) | Same | Same |
| **Active in `labflow-a2a`** | `labflow-a2a`'s `codex app-server --stdio` | Injects immediately into the live turn via official `turn/steer` (`codex_active_turn_steered`) | Enqueues in daemon memory and runs immediately after current turn ends (`codex_daemon_turn_queued`) | Aborts current turn via `turn/interrupt`, waits for clean exit, then starts fresh turn (`codex_active_turn_interrupted_and_started`) |
| **Hot in Codex Desktop GUI** | ChatGPT / Codex Desktop's own `app-server` | Dispatches via `codex queue --thread <id>`. Runs immediately if GUI thread is idle; if busy, follows `[desktop].followUpQueueMode` in `~/.codex/config.toml` (`"steer"` auto-steers; `"queue"` queues and returns `codex_hot_gui_queued_steer_degraded` + `deliveryDegraded=true`) | Same (`codex_hot_gui_queued`) | Returns `codex_hot_gui_queued_interrupt_degraded` + `deliveryDegraded=true` (external processes cannot interrupt a GUI-owned writer; notify human to click Stop/Steer if urgent) |

## Practical Guidance

- **Keep default `delivery_mode="steer"` for streaming collaboration**: When you need to tell an actively running daemon-driven Codex partner about a user requirement change, a new commit on the shared branch, or a quick course correction, `steer` injects the note straight into the active turn without losing context or aborting long work.
- **Use `delivery_mode="queue"` for sequential next tasks**: When you want to line up the next independent task behind an ongoing turn without distracting the current turn, pass `delivery_mode="queue"`.
- **Use `delivery_mode="interrupt"` sparingly**: Reserve `interrupt` for genuine pivots where continuing the current run wastes compute or is no longer wanted (for example, wrong config or superseded goal).
- **Desktop GUI lock note**: While `labflow-a2a` drives a Codex turn, Codex Desktop still displays the thread live in its sidebar and shows *"Open in another app / 已在另一个应用中打开"* until the turn finishes and releases the writer lock. Restarting Codex Desktop does **not** interrupt a `labflow-a2a`-managed turn. Advise humans not to click *"Fork chat / 创建聊天分叉"* while a turn is running; once the turn finishes, clicking *"Retry / 重试"* seamlessly unlocks the thread in the GUI.
- **Steer task lifecycle**: A mid-turn `turn/steer` creates a lightweight secondary `task_id` while the primary turn continues. If your steer message asks for a direct answer (`blocking=True` or explicit question), the peer calls `a2a_reply(task_id=<steer_task_id>)`; if it is an informational course-correction (`blocking=False`), the peer either sends a brief `a2a_reply` acknowledgment or folds it into the ongoing turn without closing the primary task early.
