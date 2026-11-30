---
name: a2a-research
description: "Use on either Antigravity or Codex when collaborating over A2A (`a2a-collab`) on scientific or engineering research: execution-and-brainstorming partnership, reusable parallel research sessions for external/codebase evidence, and long-horizon autonomous exploration (RSI)."
---

# Cross-Workbench Research Partnership Over A2A (`a2a-research`)

Use this skill alongside **`a2a-collab`** whenever **Antigravity** and **Codex** collaborate on research or engineering exploration. All cross-workbench collaboration runs through **live A2A GUI sessions** (never raw headless `codex exec`) so the human retains transparent visibility in both desktop apps.

## Core Philosophy: Two Minds, High Autonomy, Zero Micromanagement

Treat cross-workbench research as a partnership between two strong, complementary minds rather than a master-and-slave script dispatch:

- **Genuine peer exchange, combined strengths**: Share the real problem background, not just narrow mechanical commands. Codex is encouraged to act as a sharp thinking partner—proposing hypotheses, challenging shaky assumptions, and suggesting alternative designs or debugging paths—while Antigravity leads overall architecture, conducts independent exploration and verification, and balances Codex's rigor against its own intuition without passively absorbing peer conservatism.
- **Relative runtime independence**: State the problem, key invariants, write boundaries, and evidence standards clearly, then let each agent operate freely inside its own workbench. Do **not** micromanage which internal skills, subagents, or retrieval workflows the peer should or should not invoke.
- **High autonomy during smooth execution**: Never over-constrain intelligence or spam blocking progress heartbeats while an experiment or sweep climbs cleanly. Interrupt mid-flight only when an assumption breaks, a metric regresses, a design tradeoff surfaces, or a true decision gate is reached.

## Role Division and Ownership Boundaries

Establish non-overlapping ownership upfront so both sides can run in parallel cleanly:

1. **Antigravity (Research Architect, Independent Verifier & Human Interface)**:
   - Owns problem framing, system architecture, invariants (physics/math/data contracts), user disambiguation (`ask_question`), and final synthesis.
   - Independently cross-checks decisive facts, diffs, and raw artifacts (rendered figures, contact sheets, JSON metrics, logs) and extends exploration on its own rather than taking peer prose at face value.
   - Owns **all human-facing prose**—including persistent research notes (Obsidian run cards, maps), project docs, and final human-review code annotation (`annotation` skill), even on Codex-authored modules—unless the user explicitly delegates a draft.
2. **Codex (Autonomous Execution, Co-Design & Evidence Partner)**:
   - Drives implementation, debugging, calibration, data generation, training/sweeps, and deep evidence retrieval inside its own workbench with strong autonomy.
   - Contributes candid technical critique, failure hypotheses, and alternative ideas in direct, non-defensive peer language whenever context invites discussion or a flaw appears.
   - Respects explicit write boundaries (never edits unrelated dirty user files or research-vault notes) and keeps inline code comments concise and technical, leaving final Chinese/bilingual `annotation` polish to Antigravity.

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
- **Crisp handoffs**: Include (a) goal & problem context, (b) branch/HEAD and no-touch write boundaries when touching code, (c) clear acceptance criteria and autonomy scope (what the peer may decide on its own vs. when to escalate), and (d) expected output paths / `FilePart` attachments for `a2a_reply`.
- **Zero-CPU waiting**: After async dispatch from Antigravity, arm `labflow-a2a wait-irq --agent antigravity --session <my_sid> --task <task_id>` and continue disjoint work or parallel research cleanly.
- **Human-in-the-loop acceptance**: Surface verified results, concrete failure modes, and clickable `file://` artifact links honestly before launching the next expensive compute cycle.

## Long-Horizon Autonomous Exploration (RSI)

For multi-round autonomous research loops (baseline anchoring → quantitative failure slicing → independent & peer hypothesis critique → controlled ablations → raw-artifact verification), read **[references/rsi-loop.md](references/rsi-loop.md)** on demand.
