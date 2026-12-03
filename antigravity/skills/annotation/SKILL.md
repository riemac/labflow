---
name: annotation
description: "Dual-track code and config annotation standard for human code review. Combines LaTeX mathematical specifications for algorithmic/modeling code with Mermaid diagrams and explicit contracts for software-engineering/orchestration code, using Google-style docstrings plus block and trailing inline comments so a reader with zero prior context can audit intent, math, flow, and invariants."
---

# Code & Config Annotation Standard (`annotation`)

Write annotations for a reader who **audits code line by line to stay in control** and refuses black-box programming. A reader opening the file for the first time should grasp within seconds **what the module is, what it does, how it works, and why it is designed this way**, without hunting across five other files.

## Core Principles

1. **Output language is plain natural Chinese with standard technical terms**: Write all docstrings and comments in clear, concise, idiomatic **Chinese**, keeping standard English technical terms, identifiers, physical units, and framework class names verbatim (for example, `decimation`, `step_dt`, `rad`, `ManagerBasedRLEnv`). Never mechanically translate variable names or peer-agent handoff jargon into stiff Chinese (for example, write `并行环境` / `环境实例` rather than `槽位`, `留出测试集` rather than `确认键`, `锁定` rather than `封印`).
2. **Dual-track fusion (freely combinable in one file)**:
   - **Algorithmic / Modeling / Physics / ML track → LaTeX**: Use standard Markdown `$...$` (inline) and `$$...$$` (display) for single-step equations, geometric/coordinate transforms, reward/loss terms, probability models, tensor shapes, and physical constraints. Load `references/research-latex.md` when annotating math-heavy or scientific code.
   - **Software Engineering / Framework / Pipeline / Config track → Mermaid + Contracts**: Use fenced ```` ```mermaid ```` blocks inside `r"""..."""` docstrings (`flowchart`, `sequenceDiagram`, `stateDiagram-v2`, `classDiagram`) for cross-module topology, step/reset call ordering, lifecycles, and config inheritance, paired with explicit data/runtime contracts. Load `references/engineering-mermaid.md` when annotating orchestration, config, CLI, or pipeline code.
   - **Mixed modules**: Research-engineering files (for example, RL actions, commands, grasp harvesting, simulation wrappers) naturally combine both — let LaTeX govern single-step math and Mermaid govern cross-module or multi-step control flow.
3. **Semantic completeness over mechanical density ratios**: Never pad code to hit an arbitrary comment-line percentage, and never leave sparse uncommented logic. Instead, guarantee that every non-trivial file explicitly surfaces three classes of hidden knowledge (**Three Anti-Black-Box Questions**):
   - **Upstream / downstream contracts**: Who writes this state, who reads it, required call order, coordinate frame, tensor shape, and units.
   - **Theory vs engineering approximation delta**: Where the implementation deviates from the textbook/paper formula or ideal model, and why (numerical stability, framework hook semantics, efficiency, hardware safety).
   - **Implicit invariants and boundaries**: Non-obvious preconditions, deadbands, clipping ranges, reset masks, or solver-specific quirks.
4. **Present-tense positive definitions only**: State what the current stable design is directly. Never leave historical diff narration ("we used to call this X, now changed to Y"), defensive negation framing ("no longer split into X, instead Y"), review debates, or agent self-justification traces inside stable source code.
5. **Standard tags only**: Use ordinary industry tags (`TODO`, `FIXME`, `NOTE`) sparingly when genuinely warranted, and remove them once resolved. Do not invent custom tag taxonomies.

## Three-Tier Annotation Hierarchy

Use all three layers deliberately — each carries a distinct job and should never duplicate another layer verbatim:

### 1. Docstrings — Google Style with Raw Strings (`r"""..."""`)

Adopt **Google docstring style** (matching modern Python, PyTorch, and Isaac Lab) and default to raw strings `r"""..."""` so LaTeX backslashes (`\mathbf`, `\tau`, `\beta`) never collide with Python escape sequences.

- **Module-level docstring (30-second top-down tour)**: Place at the top of every substantive file to establish the reader's mental model before scrolling — cover module responsibility, core formula or one compact Mermaid diagram (5–12 nodes), and upstream/downstream boundaries.
- **Class & function docstrings**: State purpose and non-obvious design intent, followed by Google sections (`Args:`, `Returns:`, `Raises:`, `Note:`) with tensor shapes, coordinate frames, and units where relevant. Omit trivial one-line helpers only if truly self-explanatory private glue; never omit public APIs.
- **Attribute docstrings**: Acceptable below key fields on `@configclass` / `@dataclass` schemas when a single trailing comment would be too cramped.

### 2. Block / Section Comments (行间注释 — Above Logical Blocks)

Place above non-trivial logical blocks (typically multi-line stages or branches). Use clean numbered stage headers (`# 1. ...`, `# 2. ...`) in long functions to provide visual navigation.

- Explain **why this stage exists**, **which equation term or Mermaid node it implements**, **ordering preconditions**, and **design tradeoffs**.
- Never write a block comment that merely paraphrases the next line of Python syntax.

### 3. Trailing Inline Comments (行右注释 — Right of Key Statements)

Place to the right of critical assignments, tensor shape/dtype transformations, physical unit conversions, equation sub-terms, hyperparameter anchors, and non-obvious state updates.

- Keep them **short, high-signal, and zero-vertical-bloat** — specify shape (`[N, 16]`), unit (`[rad]`, `[N]`, `[m]`), coordinate frame (`world`, `palm`), or compact LaTeX sub-term (`$\mathbf{q}_{\text{tgt}}$`).
- **Strictly forbidden**: Literal code-to-Chinese translations such as `count = 0  # 将 count 初始化为 0` or `return out  # 返回输出`.

## Visual Syntax Guardrails

- **LaTeX**: Always `$...$` (inline) and `$$...$$` (display). Never use Sphinx `:math:` or `.. math::`. Always use `r"""..."""` when a docstring contains LaTeX backslashes.
- **Mermaid**: Always embed inside `r"""..."""` docstrings (module, class, or function) using standard Markdown ```` ```mermaid ... ``` ```` fences — never clutter executable code bodies with ASCII or multi-line `#` diagrams. Keep each diagram compact (roughly 5–12 nodes), pick at most one high-value diagram per file or orchestrator class, and use short plain-text node labels (avoid nesting complex LaTeX inside Mermaid labels). Never force a diagram onto a simple utility function.

## Multi-Language Adaptation

Apply the same dual-track philosophy and three-tier split across languages:

| Language / Format | Docstring / Header | Block & Trailing Inline | Notes |
| --- | --- | --- | --- |
| Python (`.py`) | Google-style `r"""..."""` | `#` section + trailing `#` | Primary target; supports LaTeX + fenced Mermaid |
| C++ / TS / JS / Rust | `/** ... */` or `///` | `//` section + trailing `//` | Keep JSDoc/Doxygen tags minimal; same contract focus |
| YAML / TOML / Shell | Top `#` header block | `#` section + trailing `#` | Document units, anchors, side effects, and env assumptions |
| JSON (`.json`) | Comments invalid | Document schema in companion dataclass/Pydantic model or README | Never break strict JSON syntax |

## Zero-Context Quality Checklist

Verify every edited or authored file against these checks before handoff:

- [ ] **Zero-context top-down readability**: Opening the file immediately tells a new reader what it is, how it connects to neighbors, and what invariants it enforces.
- [ ] **Right visual aid for the job**: Math/geometry/reward/metric code has clean `$`/`$$` LaTeX (no `:math:`); orchestration/config/pipeline/state-machine code has a concise Mermaid diagram in its docstring where flow is non-trivial.
- [ ] **Clean three-tier separation**: Docstrings give contracts & global models, block comments give stage motivation & tradeoffs, trailing comments give concise shapes/units/math terms — with zero literal-paraphrase bloat.
- [ ] **Hidden assumptions exposed**: Upstream/downstream state writers/readers, theory-vs-approximation deltas, coordinate frames, units, and calling order constraints are explicit.
- [ ] **Clean stable prose**: Chinese prose with natural English terms; no historical migration diaries or agent excuses; only standard `TODO` / `FIXME` / `NOTE` where genuinely needed.
- [ ] **Zero unintended code change**: When performing an annotation-only pass, executable logic and AST behavior remain strictly identical.
