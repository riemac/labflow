# Antigravity Integration (`labflow/antigravity/`)

This file is for agents editing **the Antigravity plugin and host-rule integration inside `labflow`**. It is repository development guidance, distinct from downstream project behavior rules in `rules/AGENTS.md`.

## Surfaces And Ownership

- `plugin.json`: Antigravity plugin manifest (`name: "labflow"`). Mounted live via `~/.gemini/config/plugins/labflow -> <labflow>/antigravity`.
- `rules/AGENTS.md`: Always-on **plugin rule** loaded automatically whenever the `labflow` plugin is enabled. Must remain plain Markdown (no YAML frontmatter) and stay well below Antigravity's `24,000`-byte per-file rule cap.
- `skills/`: Antigravity-facing skills (`a2a-collab`, `a2a-research`, `annotation`, `codebase-research`, `external-research`, `git-task-flow`, `math-verify`, `neat-freak`, `stage-driven-research`). Keep shared cross-platform skills semantically mirrored with `../codex/skills/`.
- `global/`: Host-level Antigravity configuration tracked in Git and linked into `~/.gemini/config/` by `install.sh`:
  - `global/AGENTS.md` → `~/.gemini/config/AGENTS.md` (machine-wide non-plugin defaults such as local CLI tools).
  - `global/rules/*.md` (excluding `README.md`) → `~/.gemini/config/rules/*.md` (optional YAML-frontmatter modular rules using `trigger: model_decision` or `globs` when conditional activation is preferable to always-on plugin bloat).
- `install.sh`: Idempotent installer that links the `labflow` plugin and any active files in `global/` into `~/.gemini/config/`.

## Key Contracts & Guardrails

- **Never conflate plugin dev docs with plugin rules**: Antigravity loads plugin rules strictly from `rules/`, so keep this file focused on maintaining `labflow/antigravity/` and keep downstream research/engineering operating guidelines in `rules/AGENTS.md`.
- **Keep `rules/AGENTS.md` crisp and high-signal**: Move procedural multi-step workflows into `skills/<name>/SKILL.md` and path/topic-conditional constraints into `global/rules/*.md` rather than inflating `rules/AGENTS.md`.
- **Cross-platform parity**: Whenever updating `annotation`, `a2a-research`, `a2a-collab`, `neat-freak`, or other shared skills, sync the companion files under `../codex/skills/` and run Codex skill validation + plugin reload.

## Validation & Install

```bash
bash -n antigravity/install.sh
python3 -m json.tool antigravity/plugin.json >/dev/null
wc -c antigravity/rules/AGENTS.md   # Must remain < 24000 bytes
./antigravity/install.sh
```
