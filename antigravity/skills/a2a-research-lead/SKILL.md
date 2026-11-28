---
name: a2a-research-lead
description: "Use in Antigravity when orchestrating a live Codex Desktop partner via A2A (`a2a-collab`) on multi-step scientific or engineering research projects. Defines the lead-researcher vs execution-partner division of labor, workspace/documentation ownership, live steering discipline, artifact-backed code/visual review, and human-in-the-loop acceptance gates. Complements `a2a-collab` (transport/streaming protocol) and contrasts with `codex-research` (headless one-shot `codex exec` literature/fact research)."
---

# Research-Lead Orchestration Over A2A (`a2a-research-lead`)

Use this skill alongside **`a2a-collab`** when Antigravity serves as **lead researcher and architect** coordinating a live **Codex** partner session on an iterative research project.

## Choosing the Right Cross-Agent Channel

- **Live workbench collaboration (`a2a-collab` + this skill)**: Use when work spans multi-step coding, experiments, debugging, iterative sweeps, or shared-repo execution where the user also wants visibility into the Codex Desktop thread and live streaming alignment between both agents.
- **Headless external research (`codex-research`)**: Use for bounded literature forensics, unfamiliar model checks, or citation verification that should run headlessly via `codex exec` without cluttering GUI history.

## Role Division and Ownership Boundaries

Establish clear, non-overlapping ownership on the first handoff so parallel work never drifts or collides:

1. **Antigravity (Lead Researcher & Architect)**:
   - Owns problem framing, architectural design, key invariants (physics/math/data contracts), and user disambiguation (`ask_question`).
   - Reviews every non-trivial code diff produced by Codex against architectural boundaries before accepting it.
   - Owns **all human-facing prose** exclusively — including persistent research records (Obsidian `Research/` run cards, stage maps, node promotion proposals), project documentation, and **final human-review code annotation (`annotation` skill)**, regardless of whether Antigravity or Codex authored the underlying code. Antigravity may execute annotation passes directly or delegate across its own native Antigravity subagents for speed and consistency, never delegating human-facing prose or note authoring to Codex unless the user explicitly asks.
   - Performs direct inspection of visual, physical, or numerical artifacts (reading rendered images, contact sheets, JSON audits, and diffs) and gates milestone acceptance with the user (Human-in-the-Loop).
2. **Codex (Autonomous Execution & Verification Partner)**:
   - Executes bounded, well-specified implementation, calibration, data generation, training/benchmarking, and diagnostic tasks in a dedicated project thread (`cwd` anchored to the target repository). Codex also has strong interactive/computer-use operational intelligence when visual pose tuning (for example, per-object canonical grasps) or GUI-assisted calibration is needed.
   - Follows explicit write boundaries: touches only in-scope modules, never edits unrelated dirty user files or research-vault docs, and reports exact diffs if a blocking bug requires a minimal source fix.
   - Keeps inline code comments minimal and strictly technical/contract-focused during implementation rather than authoring heavy Chinese walkthrough commentary or research notes; Antigravity performs the final `annotation` polish pass before user review.
   - Flags ambiguities, unexpected workspace changes, or failing sanity checks mid-flight via `a2a_send` instead of silently improvising ad-hoc workarounds.

## Session Setup & Briefing Checklist

1. **Bind cleanly to the project**: Create or resume a dedicated Codex session with `cwd` set to the active repository root and a descriptive `title`. Leave `service_tier` unset (A2A defaults explicitly to `"default"` standard speed without silently inheriting a host's `fast`/`priority` GUI config) unless the user explicitly asks to switch to `service_tier="fast"` to accelerate progress; pass explicit `model` or `effort` overrides only when task difficulty or user preference warrants it.
2. **Write crisp, bounded briefs**: State (a) branch & HEAD commit, (b) strict no-touch paths, (c) exact objectives & acceptance checks, (d) expected output paths and `attachments` to return in `a2a_reply`, and (e) an explicit reminder to ask via `a2a_send` if any assumption breaks.
3. **Arm `wait-irq` immediately** after async dispatch (`labflow-a2a wait-irq --agent antigravity --session <my_sid> --task <task_id>`) so you stay responsive to both the user and mid-flight questions from Codex at 0% CPU.

## Streaming Coordination During Execution

- **Notify before touching the shared workspace**: If the user asks you to refactor, commit, or adjust files on the shared branch while Codex is active, send a concise `a2a_send(..., delivery_mode="steer", blocking=False)` explaining the commit/change and whether Codex should adopt it or keep its current snapshot.
- **Answer mid-flight escalations promptly**: When `wait-irq` wakes with an `inbound_task` from Codex, resolve the question (consulting the user via `ask_question` if it involves a genuine design tradeoff), reply via `a2a_reply`, and immediately re-arm `wait-irq` for the primary task.
- **Avoid black-box delegation**: Never accept a peer's summary prose at face value when raw artifacts exist. Verify key numbers from JSON/logs, check `git diff`, and visually inspect plots, contact sheets, or video frames yourself before reporting to the user.

## Closure & Human-in-the-Loop Gate

Before declaring a milestone complete or promoting a research graph node:

1. Inspect returned `FilePart` artifacts and verify reproducibility metadata (commit hash, seed, dataset/asset checksums).
2. Surface both achievements and concrete failure modes/limitations honestly to the user with clickable `file://` links.
3. Ask the user to inspect visual/physical outputs and confirm next-step direction before launching the next expensive compute cycle.
