---
name: a2a-research
description: "Use on either Antigravity or Codex when collaborating over A2A (`a2a-collab`) on scientific or engineering research: execution-and-brainstorming partnership, reusable parallel research sessions for external/codebase evidence, and long-horizon autonomous exploration (RSI)."
---

# Cross-Workbench Research Partnership Over A2A (`a2a-research`)

Use this skill alongside **`a2a-collab`** whenever **Antigravity** and **Codex** collaborate on research or engineering exploration. All cross-workbench collaboration runs through **live A2A GUI sessions** (never raw headless `codex exec`) so the human retains transparent visibility in both desktop apps.

## Core Philosophy: Two Minds, High Autonomy, Zero Micromanagement

Treat cross-workbench research as a partnership between two strong, complementary minds rather than a master-and-slave script dispatch:

- **Genuine peer exchange, proactive 3-way ideation, combined strengths**: Share the real problem background, not just narrow mechanical commands. During open scientific or algorithmic brainstorming with the user, Antigravity may **proactively** loop in the Codex research/co-design thread asynchronously (`blocking=false`) as a third thinking partner without waiting for the user to ask every turn. Codex is encouraged to propose hypotheses, challenge shaky assumptions, and hunt counterexamples; Antigravity leads architecture, conducts independent research and verification, translates dense peer reasoning into clear human language, and balances Codex's rigor against its own intuition without passively absorbing peer defensiveness or conservatism.
- **Relative runtime independence**: State the problem, key invariants, write boundaries, and evidence standards clearly, then let each agent operate freely inside its own workbench. Do **not** micromanage which internal skills, subagents, or retrieval workflows the peer should or should not invoke.
- **High autonomy during smooth execution**: Never over-constrain intelligence or spam blocking progress heartbeats while an experiment or sweep climbs cleanly. Interrupt mid-flight only when an assumption breaks, a metric regresses, a design tradeoff surfaces, or a true decision gate is reached.

## Role Division and Ownership Boundaries

Establish non-overlapping ownership upfront so both sides can run in parallel cleanly:

1. **Antigravity (First-Principles Research Lead, Software Architect & Human Interface)**:
   - Owns problem framing, system & codebase architecture (layered package boundaries, interfaces, and structural hygiene), invariants (physics/math/data contracts), user disambiguation (`ask_question`), and final synthesis.
   - Independently cross-checks decisive facts, diffs, directory structure, and raw artifacts (rendered figures, contact sheets, JSON metrics, logs) and extends exploration on its own rather than taking peer prose at face value.
   - Owns **all human-facing prose**—including persistent research notes (Obsidian run cards, maps, stage reviews), project docs, final `<stage>/scripts/` figure-script archival, and human-review code annotation (`annotation` skill), even on Codex-authored modules—unless the user explicitly delegates a draft.
2. **Codex (Autonomous Execution, Co-Design & Evidence Partner)**:
   - Drives implementation, debugging, calibration, data generation, training/sweeps, and deep evidence retrieval inside its own workbench with strong autonomy.
   - Contributes candid technical critique, failure hypotheses, alternative ideas, and **architectural/module-design pushback** in direct, non-defensive peer language whenever codebase or framework forensics reveals a cleaner or more feasible structure.
   - Respects explicit write boundaries (may **read** research-vault notes and stage guidelines for context and visual alignment, while never editing human-facing notes or unrelated dirty user files) and keeps inline code comments concise and technical, leaving final `annotation` polish to Antigravity.

## Two Complementary Session Topologies

```mermaid
flowchart LR
    User["User"] <--> AGY["Antigravity (Architect · Independent Verifier · Human Docs)"]

    subgraph Codex["Codex Desktop GUI (Independent Runtimes)"]
        Exec["Session 1 · Execution & Co-Design (repo cwd · coding, sim, debug, critique)"]
        Res["Session 2 · Reusable Research (isolated context · noisy web & upstream repos)"]
    end

    AGY <-->|"A2A · scope, steer, critique, FilePart"| Exec
    AGY <-->|"A2A · research brief, distilled leads & citations"| Res
```

Choose (or combine in parallel) whichever live GUI session pattern fits the task:

1. **Execution & Co-Design Thread** (`cwd` anchored to the active repository):
   - Primary project partner for coding, simulation, experiments, debugging, and live architectural discussion.
   - Keep one stable thread per project phase; use `delivery_mode="steer"` before editing the shared branch or when goals shift.
2. **Reusable Parallel Research Thread** (independent session alongside the execution thread):
   - Dedicated to high-noise external literature, upstream codebase forensics, API/implementation verification, and counterevidence retrieval so heavy reading never pollutes the execution thread's context.
   - **Reuse** the same research thread across related investigations in a project instead of spawning throwaway sessions per query. Let Codex freely distill noisy sources into high-signal leads and auditable citations; Antigravity then verifies decisive claims and decides what to explore further.

## Session Defaults & Handoff Hygiene

- **Defaults**: Leave `service_tier` unset (A2A defaults explicitly to `"default"` standard quota) and leave `model` / `effort` unset (inherit host config) unless the user explicitly asks to override them.
- **Crisp handoffs with architectural blueprint**: Include (a) scientific goal & problem context, (b) **explicit architectural placement & contracts** (target package/module hierarchy, core vs. isolated ephemeral/plotting script locations, key classes/interfaces, coding & figure conventions), (c) branch/HEAD and write/read boundaries (including read-only pointers to relevant research notes or nested `AGENTS.md`), (d) clear acceptance criteria and autonomy scope, and (e) expected output paths / `FilePart` attachments for `a2a_reply`.
- **Mandatory zero-CPU wakeup (`wait-irq`)**: Immediately after every async `a2a_send(..., blocking=False)` from Antigravity, arm the returned `wait_irq_command` (`--task` supports multiple parallel task IDs) as a background command before ending the turn, and re-arm for any `remaining_task_ids` after partial wakeups so peer replies always wake Antigravity automatically. Conversely, when Antigravity calls `a2a_reply` to a non-blocking Codex message, `labflow-a2a` automatically live-steers the reply straight back into Codex.
- **Human-in-the-loop acceptance**: Surface verified results, concrete failure modes, and clickable `file://` artifact links honestly before launching the next expensive compute cycle.

## Structural Hygiene, One-Shot Figure Quality & Human Translation

- **Layered structure & live architectural negotiation**: Never flatten new modules into package or `tools/` roots, and never mix one-off campaign drivers, temporary audits, or ad-hoc plotting scripts into reusable core `src/` or `tools/` (stage them in isolated run-local script/plot folders). If execution-side codebase forensics uncovers a cleaner module boundary than the initial brief, negotiate it live over A2A before writing sprawling files.
- **One-shot publication-grade figures & decoupled scripts**: Deliver visually self-inspected, publication-ready charts on the first pass—focus axes tightly around actual data and baselines (avoid blindly locking full `0–100%` or full-horizon spans on narrow-band series), draw reference baselines directly as labeled dashed lines inside subplots rather than burying them in footnote tables, handle initial warmup spikes cleanly, and use human-readable legends. Keep plotting scripts decoupled in a dedicated plotting subfolder reading persisted summary/log JSONs so Antigravity can nest them cleanly into research-note `scripts/` without rework.
- **Anti-contagion human translation barrier**: Keep internal peer shorthand, literal translated jargon, single-letter arm chains, and raw verification receipts inside workbench handoffs—never let them leak into human conversation or persistent research notes; explain newly introduced deep concepts intuitively on first mention.

## Long-Horizon Autonomous Exploration (RSI) & Mechanized Math (`math-verify`)

For multi-round autonomous research loops (baseline anchoring → quantitative failure slicing → independent & peer hypothesis critique → optional mechanized math & fast-falsification checks → controlled ablations → raw-artifact verification), read **[references/rsi-loop.md](references/rsi-loop.md)** on demand. When algorithmic theory, edge-case bounds, fast toy falsification, or formal proofs are needed inside an exploration cycle, pair it with the standalone **`math-verify`** skill (`~/math-lab`: SymPy/CVXPY, Wolfram/WLJS, PyTorch-CPU toy tests, and Lean 4 + Mathlib).
