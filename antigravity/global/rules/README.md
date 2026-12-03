# Modular Global Rules (`~/.gemini/config/rules/`)

Place optional YAML-frontmatter modular rule files (`*.md`, excluding this `README.md`) here when a rule should trigger conditionally instead of living always-on inside `../../rules/AGENTS.md`.

Example frontmatter:

```markdown
---
trigger: model_decision
description: "Short trigger condition describing when this rule applies."
globs:
  - "**/*.py"
---
- Concrete constraint here.
```

Run `../../install.sh` after adding or removing modular rule files to refresh symlinks under `~/.gemini/config/rules/`.
