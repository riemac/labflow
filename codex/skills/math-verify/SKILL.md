---
name: math-verify
description: "Use when mathematical derivations, algorithmic theory, optimality/convexity analysis, probability/information-theory bounds, lightweight synthetic toy falsification, or formal theorem verification are needed during research or RSI. Routes across the local four-engine math stack: SymPy/SciPy/CVXPY, Wolfram Engine / WLJS Notebook, lightweight CPU toy tests, and Lean 4 + Mathlib in ~/math-lab."
---

# Mechanized Mathematical Derivation & Formal Verification (`math-verify`)

Use this skill whenever a research hypothesis, algorithmic update rule, generalization bound, or theoretical claim benefits from mechanized calculation, fast counterexample hunting, or kernel-verified formal proof. Engineering practicality leads: both simple drop-in mechanisms and practical algorithms backed by intricate, multi-branch theory belong here. The goal of mathematical engineering is to eliminate silent algebraic slips, expose edge-case traps early, and produce auditable theoretical evidence suitable for theses and conference papers.

## Shared Local Workspace (`~/math-lab`)

Keep all heavy Mathlib build caches (`.lake/`) and standalone theory artifacts inside the dedicated workspace `/home/riemac/math-lab` rather than inside downstream project repositories:

- `MathLab/`: Lean 4 (`v4.36.0`) + Mathlib (`v4.36.0`) formal theorem modules (`export PATH="$HOME/.elan/bin:$PATH" && cd /home/riemac/math-lab && lake build <Module>`).
- `symbolic/`: Python symbolic algebra & convex optimization scripts (`/home/riemac/math-lab/.venv/bin/python`, containing `sympy`, `scipy`, `cvxpy` + `clarabel`/`scs`, `numpy`, `matplotlib`, `torch` CPU).
- `toy/`: Lightweight synthetic falsification scripts (PyTorch CPU / NumPy) and diagnostic phase plots.
- `notebooks/`: WolframScript (`.wls`, executed via `wolframscript -file ...`) and interactive WLJS Notebook (`.wln`, viewed in `wljs-notebook`) files connected to local Wolfram Engine (`15.0`).

## Four-Engine Tool Routing

Choose the lightest tool that resolves the question rigorously, and escalate—or loop back—whenever deeper structure, edge traps, or formal certainty are needed:

```mermaid
flowchart TD
    Hyp["Conjecture / Mechanism / Bound"] --> Sym["SymPy + SciPy + CVXPY (Symbolic Algebra, Optimization, Counterexamples)"]
    Sym -->|"Heavy Integrals / Visual Sliders"| Wol["Wolfram Engine + WLJS Notebook"]
    Wol -->|"Cross-Check Numerics"| Sym
    Sym -->|"Passes Algebraic Gate"| Toy["Lightweight Toy Falsification (Controlled Stress Regimes & Edge Cases)"]
    Wol -->|"Asymptotic / Visual Check"| Toy
    Toy -->|"Falsified / Edge Trap Found"| Hyp
    Toy -->|"Practical Empirical Mechanism Ready"| Sim["Downstream Code & Controlled Ablation"]
    Toy -->|"Needs Zero-Hallucination Theorem"| Lean["Lean 4 + Mathlib Kernel (Zero sorry + Assumption Audit)"]
    Lean -->|"Missing Hypothesis / Gap Exposed"| Hyp
    Lean -->|"Kernel Verified"| Sim
```

| Need | Primary Engine | When to Use |
| --- | --- | --- |
| Symbolic algebra, calculus/linear algebra, optimality checks, small convex programs | **SymPy + SciPy + CVXPY** (`~/math-lab/.venv`) | First stop for checking derivations, matrix identities, optimization conditions (e.g., KKT/QP), and randomized numerical counterexamples. |
| Heavy closed-form integrals, asymptotics, complicated simplifications, interactive visual plots | **Wolfram Engine (`wolframscript`) + WLJS Notebook** | When SymPy stalls on non-trivial integrals/limits, or when the user wants interactive Mathematica-grade typesetting and parameter sliders in WLJS. |
| Low-cost empirical falsification of dynamic stability, failure regimes, or phase diagrams | **Lightweight Toy Testbed** (`~/math-lab/toy/`) | Before committing heavy compute: benchmark candidate variants on a cheap, controllable synthetic problem (e.g., noise, distribution/scale shift, ill-conditioning, or hard edge cases) in seconds to a few minutes. |
| Deterministic, zero-hallucination theorem verification & assumption auditing | **Lean 4 + Mathlib** (`~/math-lab/MathLab/`) | Once a proposition survives symbolic & counterexample checks and matters for core invariants, convergence/error bounds, or paper claims: verify with `lake build` and zero `sorry`. |

## Anti-Pitfall Guardrails

1. **Counterexample before formalization**: Never spend hours wrestling with Mathlib APIs on an untested conjecture. Always probe plausible failure boundaries first (e.g., degenerate/singular limits, sign flips, high-variance estimators, ill-conditioning, or extreme outliers) via symbolic/numerical scripts or a lightweight toy test.
2. **Audit hypotheses, not just the proof script**: A Lean 4 theorem with zero `sorry` guarantees logical validity *given its stated hypotheses*. Explicitly state every assumption (e.g., convexity, smoothness, support coverage, bounded approximation error, measurability) and flag any gap between the theorem's assumptions and the real system or target domain.
3. **Zero `sorry` / zero hidden axioms**: A Lean proof counts as kernel-verified only when `lake build` exits `0` with zero `sorry` warnings and `#print axioms <theorem>` uses only standard axioms (`propext`, `Classical.choice`, `Quot.sound`).
4. **Cross-check numerical values**: Whenever deriving a closed-form analytic expression in SymPy or Wolfram, evaluate it numerically at concrete test points against direct quadrature or Monte Carlo sampling before trusting downstream algebra.
5. **Reuse Mathlib modules cleanly**: Search existing Mathlib modules inside `/home/riemac/math-lab/.lake/packages/mathlib/Mathlib/` (e.g., `Analysis`, `LinearAlgebra`, `Probability`, `InformationTheory`, `Topology`) before reproving standard lemmas from scratch.

## Handoff to Human & Paper Evidence

When presenting verified theoretical results to the user:

- Explain newly introduced symbols in plain language with a concrete numerical anchor before or alongside display equations.
- Report the exact verification tier honestly: `symbolic-checked` (SymPy/Wolfram), `toy-falsified / toy-supported` (lightweight synthetic testbed with exact seed & regime), or `lean4-kernel-verified` (file path, theorem name, `lake build` status, and explicit assumption list).
- When visual intuition helps (e.g., sensitivity curves, Pareto tradeoffs, phase diagrams, or error bounds), export a clean `.wls`/`.wln` notebook for WLJS or a crisp diagnostic PNG from `~/math-lab/toy/`.
