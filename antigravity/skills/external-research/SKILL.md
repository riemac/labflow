---
name: external-research
description: External research orchestration skill. Use for third-party libraries/APIs, official docs, public GitHub repository code understanding, upstream source, version migrations, papers/PDFs, GitHub releases/issues/PRs, and high-noise/low-signal deep research. Default to ctx7 CLI / find-docs for docs and APIs; default to DeepWiki MCP for public GitHub repository structure/source explanations; use gh CLI only when GitHub-native evidence is needed; delegate substantial independent retrieval to native subagents. Do not use for local codebase architecture or symbol research.
---

# External Research

This skill is lightweight orchestration only.

## Default Route

- Library/API/official-doc/config/migration: use `find-docs` skill / ctx7 CLI. Do not jump to `gh` just because the target library is hosted on GitHub.
- Public GitHub repository codemaps, source location, and cross-file implementation explanations: use DeepWiki MCP (`read_wiki_structure`, `read_wiki_contents`, `ask_question`) before `ctx7`. DeepWiki is good for quickly locating relevant source and understanding implementation shape, but it does not replace full source reads, exact line evidence, official docs, or issue/PR/release evidence; add local source, GitHub raw, `gh`, or official docs for those cases. Do not use DeepWiki for private repositories; use local source or an authorized data source instead.
- Only use `gh` CLI when the question itself needs GitHub evidence: release/tag dates, issues/PRs/discussions, upstream source implementation, commit diffs, repo metadata, or npm/release status checks.
- Papers, technical reports, PDF specs, remote PDFs: use Antigravity's native `read_file` on local PDFs (or `pdftotext` for fast targeted text extraction/grep); verify figures and tables visually when decisive.
- ctx7 does not cover it, the official site is not on GitHub, or cross-source material is needed: then use web search/browser.

Decision order: first ask "Is this a docs/API usage question?" If yes, use ctx7 first. Then ask "Is this public GitHub repository structure/source understanding?" If yes, use DeepWiki first. Then ask "Does the answer depend on GitHub facts or auditable source evidence?" If yes, add `gh` / raw source. Do not expand the tool surface just for formal completeness.

## Delegate

For substantial independent external evidence lanes, use a native `research` subagent (for web/docs exploration) or collaborate with a reusable parallel Codex research session over A2A (`a2a-research`) when filtering high-noise external material, cross-source literature, or upstream repositories—while keeping independent verification and synthesis on Antigravity. For local codebase architecture or symbols, use `codebase-research`.

Spawn subagents asynchronously with `invoke_subagent`, continue non-overlapping work, collect native completion messages, and wait only at a dependency barrier. Reuse the same worker for the same evidence chain using `send_message`. Keep retrieval read-only unless an exact disjoint support artifact is assigned; the primary agent owns synthesis and verifies decisive sources.

Typical signals:

- A single ctx7 / DeepWiki / web / gh query is unlikely to answer directly.
- Many search results exist, but very little decisive evidence.
- Multiple issues, PRs, discussions, release notes, or long docs must be scanned to find the key fact.
- Research directions are independent enough to split across subagents.
- The main agent still needs to implement or design afterward and should not carry retrieval noise.

## Keep It Small

- Keep only implementation-relevant facts: decisive source, URL/repo path, version/date, and key uncertainty.
- Leave broad retrieval, trial-and-error, and dead ends in the subagent context.
- Do not dump raw documents.
- Do not force every tool just for "completeness."
