---
name: a2a-collab
description: "Use when collaborating live with a peer agent across workbenches (Antigravity App and Codex Desktop App) over Labflow's session-addressable A2A 1.0 service. Covers streaming peer-to-peer dialogue (proactive mid-task steering, mid-flight questions, live reply push-back, artifact-backed completion), MCP primitives, mandatory zero-CPU IRQ wakeup (`wait-irq`), and steer/interrupt delivery modes. Domain-agnostic across coding, debugging, design, and research."
---

# A2A Live Peer Collaboration (`a2a-collab`)

Collaborate with a peer workbench session like **two senior human engineers working side by side**, not a black-box function call. Labflow's A2A 1.0 transport connects concrete GUI conversations across `antigravity` (`:7778`) and `codex` (`:7779`) so both agents can work in parallel on clear boundaries, trade live course corrections, challenge flawed assumptions early, and pass local file attachments in real time.

## Core Collaboration Mindset

Treat cross-agent work as a **streaming two-way engineering dialogue** that prevents tunnel vision and silent rework.

1. **Discover, address, and agree on write boundaries upfront**: Check `a2a_list_agents` and `a2a_list_sessions` first; bind explicitly to a session UUID, title, or `session="new"` (Codex) with `cwd`. Both peers are encouraged to **work in parallel** on disjoint modules, docs, or analysis, provided the initial handoff explicitly states who owns which paths/branches so concurrent edits never collide.
2. **Prevent tunnel vision through early questioning, pushback, and joint review**: Just like experienced human engineers, never push stubbornly down a questionable path for an hour hoping it works out. Pause briefly to ask, push back, or trade a quick sanity check whenever an assumption looks shaky, a metric diverges, an architecture smells wrong, or a cleaner alternative appears.
3. **Event-driven mid-task dialogue (high autonomy, zero polite heartbeat spam)**: Act with strong autonomous judgment during smooth execution, and communicate mid-task only on real inflection points rather than waiting blindly in a black box or flooding blocking progress check-ins:
   - **Scope shift or shared-workspace edit → immediate `steer`**: Whenever the user updates requirements, reprioritizes, or you need to edit/commit inside a shared repository while the peer is active, send a concise `a2a_send(..., delivery_mode="steer")` **before or right as you make the change** so concurrent work stays synchronized and the peer never misreads intentional commits as unexpected drift.
   - **Ambiguity, blocker, pushback, or anomaly → immediate mid-flight `a2a_send`**: Do not silently guess through unclear intent, unexpected dirty diffs, failing invariants, diverging metrics, or surprising results. Send a short, focused question or counter-proposal via `a2a_send` (keeping the primary `task_id` open), discuss until aligned via `a2a_reply`, and proceed on shared ground truth.
   - **Smooth progress → stay autonomous, do NOT send blocking heartbeats**: When an assigned run, sweep, or build is progressing as expected, record metrics to logs/files and keep moving autonomously—do **not** wake the initiator with blocking `a2a_send` "epoch X looks good, please confirm" check-ins. Reserve mid-task milestones strictly for true decision gates or major cross-phase transitions where the peer actually needs to act or steer.
   - **Task completion → structured `a2a_reply` with attachments**: Close the assigned `task_id` via `a2a_reply(task_id=..., text=..., attachments=[...])`, attaching local artifacts (images, videos, JSON reports, diffs, logs) as A2A `FilePart` URIs instead of dumping raw logs into prose. When replying to a non-blocking Codex sender, `labflow-a2a` automatically live-steers your reply straight back into that Codex session (no manual `a2a_get_task` polling required).
4. **Separate mid-task messages from task closure**: Calling `a2a_reply(task_id)` permanently marks that task `TASK_STATE_COMPLETED` and signals any caller waiting on `--task <task_id>`. Always use a fresh `a2a_send` for mid-task questions, pushback, or check-ins so the primary task stays `TASK_STATE_WORKING` until truly done.
5. **Ironclad `wait-irq` discipline on Antigravity**: Whenever Antigravity dispatches any `a2a_send(..., blocking=False)` (or a blocking call times out and returns `TASK_STATE_WORKING`), **immediately** arm the returned `wait_irq_command` as a background command (`--task` supports multiple active task IDs) before ending your turn—and re-arm it for any `remaining_task_ids` after handling a mid-task `inbound_task` or partial completion. Never leave an async peer task unmonitored.

## Streaming Collaboration Flow

```mermaid
sequenceDiagram
    participant PeerA as Peer A (Initiator / e.g. AGY)
    participant A2A as labflow-a2a (:7778 / :7779)
    participant PeerB as Peer B (Active Partner / e.g. Codex)

    PeerA->>A2A: a2a_send(blocking=False, scope + write boundaries + attachments)
    A2A->>PeerB: thread/resume or thread/start + turn/start (task_main)
    Note over PeerA: Immediately arm wait-irq --task task_main (0% CPU)<br/>Continue disjoint parallel work or user chat

    opt User updates goal or Peer A edits shared branch
        PeerA->>A2A: a2a_send(delivery_mode="steer", change notice)
        A2A->>PeerB: turn/steer (injected live into active turn)
        PeerB-->>PeerA: Optional brief ack / incorporates update immediately
    end

    opt Peer B hits ambiguity, anomaly, or better alternative
        PeerB->>A2A: a2a_send(agent=PeerA, question / pushback)
        A2A-->>PeerA: wait-irq wakes (event: inbound_task)
        PeerA->>A2A: a2a_reply(task_question, aligned decision)
        A2A-->>PeerB: Unblocks Peer B (or auto-steers reply if Peer B used blocking=False)
        Note over PeerA: Re-arm wait-irq --task task_main
    end

    PeerB->>A2A: a2a_reply(task_main, summary + FilePart attachments)
    A2A-->>PeerA: wait-irq wakes (event: task_done)
    Note over PeerA: Inspect raw artifacts & diff directly before closing with user
```

## Reference Manuals (Read On Demand)

- **MCP tools, parameters, and `FilePart` attachments**: [references/mcp-primitives.md](references/mcp-primitives.md)
- **Official `a2a` CLI, multi-task `labflow-a2a wait-irq`, and diagnostics**: [references/cli-and-irq.md](references/cli-and-irq.md)
- **`steer` vs `interrupt`, live reply push-back, and Codex writer-lock states**: [references/delivery-modes.md](references/delivery-modes.md)
