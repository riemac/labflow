# Recursive Self-Improvement (RSI) & Autoresearch Loop Reference

A domain-general paradigm for long-horizon autonomous research and engineering iteration—usable either by a single agent or across an Antigravity ↔ Codex A2A partnership. Practical effectiveness leads: whether a breakthrough is a clean 10-line drop-in tweak or a practical algorithm backed by deep, multi-branch mathematical theory, let verifiable evidence decide.

## Core Mandate: Dual-Track Nonlinear RSI (Verify + Invent)

True **Autoresearch / RSI** is **not** a passive linear runner that stops once pre-discussed hypotheses are checked. Every autonomous research campaign carries **two coupled mandates**:

1. **Rigorous Verification of Discussed Conjectures**: Systematically isolate, test, and compare every hypothesis already discussed with the human so open questions are settled with Tier-1 evidence.
2. **Autonomous Discovery & Invention (What Makes It RSI)**: Do **not** restrict the search space to pre-discussed ideas. Whenever diagnostics, failure slices, literature leads, counterexamples, or unexpected experimental outcomes reveal a new mechanism or bottleneck, autonomously **research → analyze → reason → perform mathematical analysis (optionally via `math-verify`: SymPy/CVXPY, Wolfram/WLJS, or Lean 4 + Mathlib) → design brand-new candidate algorithms → implement in code → verify empirically**.

```mermaid
flowchart TD
    Base["Anchor Reproducible Baseline"] --> Slice["Quantitative Failure Slicing"]
    Slice --> Diverge["Diverge: Discussed Hypotheses + Autonomous New Ideas"]
    Diverge --> Research["Independent & Parallel A2A Research / Counterexamples"]
    Research --> Math["Optional Mechanized Math & Fast Toy Falsification (math-verify)"]
    Math -->|"Falsified / Edge Trap"| Diverge
    Math -->|"Passes Cheap Gate"| Code["Implement & Run Controlled Ablation"]
    Code -->|"Unexpected Instability"| Math
    Code --> Verify["Inspect Raw Artifacts (Metrics, Diffs, Visuals)"]
    Verify -->|"Needs Fresh Literature / Theory"| Research
    Verify -->|"New Anomaly / Deeper Bottleneck"| Slice
    Verify -->|"Breakthrough Verified"| Base
```

Treat this loop as **nonlinear**: a surprise result during artifact inspection can jump straight back to literature forensics, a fresh mathematical derivation, a lightweight toy counterexample, or a brand-new code prototype.

## The Six Working Pillars

1. **Anchor a Reproducible Baseline**:
   - Establish one clean, well-measured reference configuration before chasing clever modifications.
   - Lock deterministic evaluation grids, random seeds, commit hashes, and raw artifact outputs so every subsequent claim is apples-to-apples comparable.

2. **Slice Failures Quantitatively (Never Optimize Blind Averages)**:
   - Inspect *where* and *how* the baseline fails rather than staring only at one scalar mean—for example, worst-tail slices, hard edge cases, regime-specific regressions, distribution shifts, numerical instability, or latency/memory bottlenecks.

3. **Diverge Beyond the Brief (Verify + Autonomous Invention)**:
   - Cover both (a) pre-discussed user hypotheses requiring rigorous confirmation and (b) genuinely novel hypotheses synthesized from live failure slices, independent literature/upstream-code research, and parallel A2A peer debate.
   - Verify decisive Tier-1 sources independently rather than deferring passively to peer conservatism or defensiveness; explicitly separate verified mechanics from untested speculation.

4. **Pre-Compute Falsification & Mechanized Math (`math-verify`, Optional on Demand)**:
   - Match rigor to the question—do not force heavy formalism onto trivial checks, and do not skip rigor when a mechanism has subtle multi-branch math or hidden numerical traps:
     - **Symbolic & numerical counterexample checks (`SymPy / CVXPY / Wolfram Engine`)**: verify derivations, algebraic identities, optimality conditions, asymptotic limits, or boundary pathologies (e.g., degenerate limits, non-convex traps, variance blow-up, or numerical ill-conditioning).
     - **Lightweight Toy Falsification (`~/math-lab/toy/`)**: build a cheap, controllable synthetic problem (seconds to a few minutes on CPU) to stress-test candidate mechanisms under targeted failure regimes (e.g., noise, distribution/scale shift, non-stationarity, or adversarial edge cases) before committing heavy compute.
     - **Cheap diagnostic probes on existing artifacts**: measure whether a hypothesized bottleneck actually occurs on current checkpoints, datasets, or execution traces (e.g., gradient conflict, calibration drift, representation collapse, or profiler hotspots) before building heavy machinery.
     - **Formal kernel verification (`Lean 4 + Mathlib` in `~/math-lab/MathLab/`)**: when complex multi-branch derivations, invariants, or paper bounds must be hallucination-free and auditable without human line-by-line review fatigue, formalize the core theorem with zero `sorry` and explicit assumptions (see the `math-verify` skill).

5. **Implement & Run Controlled, Decoupled Ablations (Three-Beat Structural Rhythm)**:
   - Translate winning ideas into clean, tested code and isolate causal variables cleanly (for example, separating environment/curriculum changes from optimization/architecture changes) within the agreed compute/time scope.
   - Guard codebase architecture across phases using a **three-beat structural rhythm**: (1) set an explicit upfront architectural blueprint & ephemeral script isolation zone before launching a phase; (2) perform a 1-minute directory-tree check at each phase boundary to catch flattening or misplacement early; and (3) at campaign closure, create a Git archival tag, refactor/group retained modules cleanly, prune rejected pilots and one-off campaign scripts, and sync affected nested `AGENTS.md` contracts.
   - Preserve strong autonomy during smooth runs; cut losses early when a cheap gate falsifies the core assumption instead of burning hours tuning a dead end.

6. **Inspect Raw Artifacts, Record Honestly & Loop Nonlinearly**:
   - Verify raw metrics, diffs, plots (checking axis focus, plotted baselines, and visual clarity), and visual rollouts directly—never trust summary prose alone.
   - Record negative findings, counterexamples, and confounders with the same rigor as breakthroughs (cleanly ruling out a dead end is first-class research output), translating dense machine telemetry into clear human-first research prose.
   - Feed every confirmed discovery—positive or negative—directly back into the next RSI cycle, promoting verified wins into the new baseline or stopping cleanly once diminishing returns or budget limits are reached.
