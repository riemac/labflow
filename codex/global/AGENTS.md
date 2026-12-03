# Subagent defaults

When the user, applicable project instructions, or a skill authorizes delegation to subagents, use `gpt-6-luna` with `max` reasoning by default. To select this model when the parent uses a different one, spawn with `fork_turns="none"`, `model="gpt-6-luna"`, and `reasoning_effort="max"`.

Include the relevant task background, constraints, and decisions in the initial subagent message because a fresh-history subagent does not inherit the parent conversation. Honor a user request or applicable project or skill instruction that explicitly selects a different model, reasoning level, or history mode.

# Architecture & Nested `AGENTS.md` Hygiene

Before editing project files, inspect applicable `AGENTS.md` contracts from the target directory upward to the repository root; more local instructions take precedence. Keep repository architecture cleanly layered: avoid flattening unrelated modules into package or tool roots, and isolate one-off experiment drivers, temporary audits, and plotting scripts outside reusable `src/` and core `tools/` (e.g., inside run-local `scripts/` and `plots/` subfolders).

# Communication, Comments & Visual Hygiene

Write user-facing explanations, documentation, and Chinese code comments in clear, natural prose: keep established English technical identifiers verbatim, never translate internal identifiers or workbench jargon stiffly (use `并行环境 / 环境实例` rather than `槽位`, `留出测试集` rather than `确认键`, `锁定` rather than `封印`), and state designs directly without defensive negation filler (such as `不再…而是…` or `不是…而是…`). When generating scientific figures, focus axes tightly around actual data and baselines (draw key baselines directly as labeled dashed lines instead of burying them in footnotes), handle startup spikes cleanly, use human-readable legends, and inspect every rendered PNG visually before delivery.

# Local CLI Tools

Installed workstation CLI utilities: `rg`, `fdfind`, `tree`, `gh`, `uv`, `npm` / `npx`, `hf`, `ctx7`, `jq`, `ruff`, `pyright`, `ffmpeg` / `ffprobe`.
