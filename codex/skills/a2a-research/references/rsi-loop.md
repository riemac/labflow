# Recursive Self-Improvement (RSI) Research Loop Reference

A domain-general paradigm for long-horizon autonomous research and engineering iteration—usable either by a single agent or across an Antigravity ↔ Codex A2A partnership. Keep the loop lightweight: treat these five stages as scientific hygiene, not rigid bureaucracy.

## The Five-Stage RSI Cycle

1. **Anchor a Reproducible Baseline**:
   - Establish one clean, well-measured reference configuration before chasing clever modifications.
   - Lock deterministic evaluation grids, random seeds, commit hashes, and raw artifact outputs so every subsequent claim is apples-to-apples comparable.
   - *Example (robot learning)*: Fix the pre-grasp pool, canonical reference config, and a fixed multi-axis × multi-wrist evaluation grid before introducing new architectures or multi-task optimizers.

2. **Slice Failures Quantitatively (Never Optimize Blind Averages)**:
   - Inspect *where* and *how* the baseline fails—worst-decile slices, specific regimes, loss/gradient scales, physical contact failures, or latency bottlenecks—rather than staring only at one scalar mean.
   - *Example (robot learning)*: A high mean time-to-fall can hide collapsed worst-10% rotation axes or palm-contact cheating; slice by object class, wrist pose, axis bucket, and contact force.

3. **Diverge, Critique & Filter External Evidence**:
   - Formulate 2–3 competing causal hypotheses for the dominant failure mode.
   - Combine independent reasoning with targeted literature/upstream-code checks (optionally fanning noisy external retrieval to a reusable parallel A2A research session while verifying decisive Tier-1 sources independently).
   - Explicitly separate Tier-1 verified mechanics from untested speculation before touching code.

4. **Run Controlled, Hypothesis-Driven Ablations**:
   - Test one clear causal change at a time (or a small orthogonal matrix when compute permits) under a hard compute/time budget cap.
   - Preserve strong autonomy during smooth runs; cut losses early when a hypothesis clearly fails a cheap diagnostic gate instead of burning hours tuning a dead end.

5. **Inspect Raw Artifacts, Record Honestly & Decide Next Step**:
   - Verify raw metrics, diffs, plots, and visual rollouts directly—never trust summary prose alone.
   - Record negative findings with the same rigor as wins (eliminating a dead end cleanly is high-value research output).
   - Either promote the validated gain as the new baseline for the next RSI turn or stop cleanly once diminishing returns or budget boundaries are reached.
