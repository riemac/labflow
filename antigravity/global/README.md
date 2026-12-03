# Host Global & Modular Rules (`labflow/antigravity/global/`)

This directory stores host-level Antigravity rules tracked in Git and symlinked into `~/.gemini/config/` via `../install.sh`:

- `AGENTS.md` → `~/.gemini/config/AGENTS.md`: Standalone host-wide preferences (no frontmatter, always active even if individual plugins are toggled off).
- `rules/*.md` (excluding `README.md`) → `~/.gemini/config/rules/*.md`: Modular global rules with YAML frontmatter (`trigger: model_decision` or `globs`) for conditional constraints that should not stay always-on in `../rules/AGENTS.md`.
