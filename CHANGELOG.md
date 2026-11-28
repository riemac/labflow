# Changelog

## 2.3.0 - 2026-11-28

- Refactored the cross-platform **`annotation`** skill (byte-for-byte identical across `antigravity/skills/annotation/`, `codex/skills/annotation/`, and `opencode/skills/annotation/`) into a bilingual modular specification (`SKILL.md`, `SKILL_CN.md`, `references/research-latex.md`, `references/engineering-mermaid.md`):
  - Replaced legacy anti-software-engineering framing and rigid `67%–90%` mechanical line-ratio mandates with a **dual-track semantic-completeness rubric**: LaTeX (`$`/`$$`) for single-step algorithmic/modeling math and fenced Mermaid (`flowchart`, `sequenceDiagram`, `stateDiagram-v2`, `classDiagram`) inside `r"""..."""` docstrings for cross-module software-engineering orchestration, freely combinable within a single module.
  - Promoted the **three-tier annotation hierarchy** (Google-style `r"""..."""` docstrings, block/section comments, and concise high-signal trailing inline comments) into `SKILL.md`, retired custom tag taxonomies in favor of standard `TODO` / `FIXME` / `NOTE`, and mandated Chinese prose with natural English technical terms and present-tense positive definitions.
- Updated **`a2a-research-lead`** (`antigravity/skills/a2a-research-lead/{SKILL.md,SKILL_CN.md}`) and `antigravity/rules/AGENTS.md` to establish explicit prose ownership: Antigravity (directly or via native Antigravity subagents) owns all human-facing Chinese prose — Obsidian research notes, documentation, and final code annotation — even on Codex-authored modules.
- Synchronized `VERSION`, `codex/.codex-plugin/plugin.json`, and `a2a/labflow_a2a/__init__.py` to `2.3.0`.

## 2.2.0 - 2026-11-25

- Upgraded the `a2a/` workbench transport layer (`labflow-a2a`) for live streaming cross-agent collaboration while preserving strict transport neutrality:
  - Added A2A 1.0 `FilePart` local-path `attachments` support across `a2a_send`, `a2a_reply`, HTTP endpoints, and natural Codex chat-bubble rendering.
  - Added `delivery_mode` (`"steer"` default, `"queue"`, `"interrupt"`) on `a2a_send` for daemon-driven Codex turns: immediate mid-turn injection via official `turn/steer`, race-free in-daemon follow-up queueing without writer-lock self-collision, and explicit `turn/interrupt` + clean restart.
  - Added optional Codex session/turn controls (`model`, `effort`, `service_tier`, `title`, `approval_policy`, `sandbox`) using documented `codex app-server` schemas (`approvalPolicy="never"`, `sandbox="danger-full-access"` defaults for unattended daemon turns) and strict parent `(threadId, turnId)` filtering on `turn/completed` so multiplexed subagent completions never prematurely terminate the parent turn; raised default `TURN_TIMEOUT_SEC` to 7200 s.
  - Wired `a2a_reply` and Codex turn-end failure callbacks to trigger the sender's `irq.json`, and added `--task <task_id>` tracking to `labflow-a2a wait-irq` so a single zero-CPU listener wakes on both mid-task `inbound_task` messages and tracked outbound `task_done` events.
  - Documented the **Transport Neutrality & Harness Isolation** RSI principle in `a2a/AGENTS.md`.
- Added dual-platform symmetric **`a2a-collab`** skill (byte-for-byte identical in `antigravity/skills/a2a-collab/` and `codex/skills/a2a-collab/` with English `SKILL.md`, Chinese `SKILL_CN.md`, and `references/{mcp-primitives.md,cli-and-irq.md,delivery-modes.md}`) establishing event-driven streaming peer collaboration norms.
- Added Antigravity-only **`a2a-research-lead`** skill (`antigravity/skills/a2a-research-lead/{SKILL.md,SKILL_CN.md}`) decoupling lead-researcher orchestration, write-boundary governance, and human-in-the-loop artifact verification from the generic `a2a-collab` protocol.
- Added Python 3.11+ (`uv`) fallback to `codex/skills/self-update/scripts/reload_labflow_plugin.sh` (and dynamic version header in `a2a/doctor.sh`) so plugin reload and custom-worker sync work seamlessly on Ubuntu 22.04 / Python 3.10 hosts.
- Synchronized `VERSION`, `a2a/labflow_a2a/__init__.py`, `codex/.codex-plugin/plugin.json`, and `antigravity/rules/AGENTS.md` to `2.2.0`.

## 2.1.2 - 2026-11-25

- Added Python 3.11+ (`tomllib`) auto-resolution with `uv` fallback in `a2a/install.sh` and `a2a/doctor.sh` so Ubuntu 22.04 and other Python 3.10 hosts automatically resolve (or install via `uv python install 3.11`) a compatible interpreter and bind `~/.local/bin/labflow-a2a` to it, failing fast with an actionable error when neither Python >= 3.11 nor `uv` is available.
- Made `a2a/install.sh` treat empty (0-byte or whitespace-only) `mcp_config.json` files as `{}` instead of failing JSON parsing.

## 2.1.1 - 2026-11-25

- Refactored `a2a/labflow_a2a.py` (1,508 lines) into a clean, zero-dependency Python package `a2a/labflow_a2a/` (`config.py`, `sessions.py`, `codex_driver.py`, `coordinator.py`, `http_server.py`, `mcp_server.py`, `irq.py`, `cli.py`) installed to `~/.local/share/labflow-a2a/` with a portable `~/.local/bin/labflow-a2a` shim.
- Upgraded inbound Codex A2A message formatting (`format_natural_inbound_message`) to deliver natural-language prose directly in the chat bubble with a minimal single-line reply footer—giving Codex Desktop human-readable sidebar titles and dialogue bubbles while eliminating an extra `a2a_inbox` tool round-trip for normal-sized messages (preserving `a2a_inbox` overflow lookup for payloads > 12,000 chars).

## 2.1.0 - 2026-11-25

- Replaced per-chat ephemeral `a2abridge` nodes with the unified, always-on, **session-addressable A2A 1.0 workbench service (`a2a/labflow_a2a.py`)**:
  - Exposes permanent A2A 1.0 JSON-RPC and HTTP+JSON endpoints for `antigravity` (`127.0.0.1:7778`) and `codex` (`127.0.0.1:7779`) under `labflow-a2a.service` (`systemd --user` / `launchd`), remaining online across GUI restarts and compatible with official `a2a` CLI (`a2a card get`, `a2a send`, named contacts).
  - Maps A2A `contextId` 1:1 to concrete workbench conversations via read-only indexing of Codex (`~/.codex/session_index.jsonl` + `sessions/*.jsonl`) and Antigravity App (`~/.gemini/antigravity/conversation_summaries.db`), supporting lookup by UUID, conversation title substring, `latest`, or `new` (Codex).
  - Implements a deterministic hot/cold/new Codex turn state machine: wakes open GUI threads live via `codex queue`, revives closed/cold threads with full prior context via `codex app-server` `thread/resume` + `turn/start` (preventing `<turn_aborted>` disconnects), and creates sidebar-visible `Codex Desktop` (`source="vscode"`) threads on `session="new"`.
  - Adds race-free zero-CPU Linux `inotify` interrupt listener (`labflow-a2a wait-irq`) for per-tab Antigravity GUI wakeup while strictly isolating per-session inboxes and prohibiting silent `agy` CLI clones.
  - Retires legacy `a2abridge` daemon/wrappers/hooks automatically in `a2a/install.sh` and expands `a2a/doctor.sh --e2e` to 12 automated protocol, session-index, and `inotify` round-trip checks.

## 2.0.2 - 2026-11-25

- Added zero-touch live Codex Desktop GUI auto-wakeup for incoming A2A 1.0 tasks:
  - Added POSIX `sh` hook `a2a/on-inbound.sh` (installed to `~/.a2abridge/hooks/on-inbound.sh` by `a2a/install.sh` and verified by `a2a/doctor.sh`): automatically resolves the active Codex Desktop thread UUID for the peer's working directory (excluding headless `codex exec`), deduplicates by `taskId`, and invokes native `codex queue --thread <UUID>` so Codex Desktop wakes visibly in its GUI and replies via `a2a_complete_task` on single-shot `a2a_send_message(blocking=true)` calls.
  - Added non-intrusive `notify-send` desktop alerts for inbound tasks arriving at Antigravity and documented the hook contract and `LABFLOW_A2A_AUTO_WAKE=0` opt-out in `a2a/AGENTS.md` and `a2a/README.md`.

## 2.0.1 - 2026-11-25

- Fixed premature `Transport closed` disconnects of the `a2a` MCP bridge inside multi-threaded Linux hosts (notably Codex Desktop / `app-server` on Rust Tokio):
  - Added single-threaded launcher wrapper `a2a/a2abridge-mcp.sh` (installed to `~/.local/bin/a2abridge-mcp`) to prevent Linux `PR_SET_PDEATHSIG` from sending false `SIGTERM` to `a2abridge` when Tokio retires the spawning worker thread, while preserving clean stdin-EOF shutdown with zero orphan processes.
  - Updated `a2a/install.sh` to deploy `~/.local/bin/a2abridge-mcp`, upgrade existing `[mcp_servers.a2a]` entries in place (with backups), and standardize Antigravity peer naming to `antigravity`.
  - Extended `a2a/doctor.sh --e2e` to spawn test peers from exiting worker threads so `PR_SET_PDEATHSIG` resilience is verified automatically.

## 2.0.0 - 2026-11-25

- Introduced the standalone cross-harness **A2A 1.0 interoperability transport layer (`a2a/`)**, cleanly decoupled from upper-level workflow skills and reproducible across Linux and macOS hosts:
  - Added `a2a/install.sh` to idempotently install official `a2aproject/a2a-cli` (`a2a v0.5.0`) and `vbcherepanov/a2abridge` (`v4.0.3`) into `~/.local/bin/`, configure the local A2A 1.0 discovery daemon (`127.0.0.1:7777`) with a user-level `systemd --user` fix (`journal` output and `default.target`, bypassing upstream non-root `/var/log` permission failure), and surgically register the `a2a` MCP server into Antigravity App, Antigravity CLI, and Codex configs with automatic `.bak` backups and zero unintended config mutations.
  - Added `a2a/doctor.sh` (with `--e2e` live smoke test) to verify binaries, directory liveness, host MCP registrations, official `a2a card get` interoperability, and a full asynchronous `a2a_send_message -> a2a_inbox -> a2a_complete_task -> a2a_get_task` round-trip.
  - Added `a2a/AGENTS.md` and `a2a/README.md`, updated root `AGENTS.md`, `README.md`, `antigravity/AGENTS.md`, `antigravity/rules/AGENTS.md`, and `codex/AGENTS.md` to document the two-layer architecture (A2A transport vs. workflow skills) and dual live-workbench / headless collaboration modes.
  - Synchronized `VERSION` and `codex/.codex-plugin/plugin.json` to `2.0.0`.

## 1.5.0 - 2026-11-11

- Added `stage-driven-research` meta-skill to both `antigravity/` and `codex/`:
  - Designed for bootstrapping stage-driven research notebooks (Obsidian vault `Research/`) once per project.
  - Establishes a broad-based scientific state machine for milestone promotion (crossing capability gates, confirming/refuting hypotheses, major directional shifts, key negative results) applicable across robotics, vision/3D, control, and learning.
  - Implements clustered topological semantic graph (`MAP.md`) specifications using Mermaid `subgraph`, supporting parallel forks, sequential continuation, horizontal contrasts (`-.->`), multi-branch convergence, and cross-cluster transitions based on proven research graph patterns.
  - Embeds nested `AGENTS.md` rules (`Research/AGENTS.md` and `Research/stages/AGENTS.md`) with Obsidian Properties compatibility (flat YAML properties), strict anti-defensive writing constraints for Codex, and optional `agy` polish protocol.

## 1.4.0 - 2026-11-03

- Added Google Antigravity integration (`antigravity/`) as a first-class peer platform alongside `codex/`, `opencode/`, and `copilot/`:
  - Created plugin manifest (`plugin.json`) and registered in global plugin discovery (`~/.gemini/config/plugins/labflow`).
  - Added Antigravity harness operating rules (`rules/AGENTS.md`) enforcing mandatory interactive clarification via `ask_question`, three-tier evidence grounding (hard ground truth vs. public disclosures vs. speculation), and anti-AI-slop scientific rigor.
  - Implemented cross-agent `codex-research` skill (`SKILL.md` and `SKILL_CN.md`) delegating deep external investigations, fact-checking, and literature audits to OpenAI Codex via `codex exec -m gpt-6-luna -c service_tier="fast"` (with fallback to `gpt-5.6-sol`).
  - Ported and adapted core skills to Antigravity: `annotation`, `codebase-research` (adapted for Antigravity subagents), `external-research`, and `git-task-flow`.
  - Updated root `AGENTS.md` to register `antigravity/` in repository platform inventory.

## 1.3.1 - 2026-09-25

- Integrated `antigravity-writing` into the Codex plugin and the existing `paper-writing` workflow, with English instructions and a Chinese review counterpart. The skill supports independent Gemini drafts, prose polishing, LaTeX TODO expansion, concrete editorial feedback, and continued revisions through `agy` conversation IDs.
- Added the CLI help entry point and writing guidance for intent, structural freedom, adopted draft versions, and preservation of reviewed prose; retained XML sections with Markdown subheadings.

## 1.3.0 - 2026-09-21

- Migrated model provider ecosystem to a self-contained Single Source of Truth under `provider/`:
  - Created `@labflow/provider` domain module (`provider/index.mjs`) providing memory-cached lazy SOPS decryption (`SecretStore`), channel schema validation, and model-credential binding resolution.
  - Decommissioned deprecated `91token` relay provider.
  - Removed legacy symlinks from `opencode/config/` (`providers`, `secrets.sops.yaml`, `secrets.sops.example.yaml`), keeping OpenCode configurations clean and decoupled.
- Added first-class GitHub Copilot & VS Code Agents Window integration (`copilot/`):
  - Implemented `copilot/scripts/sync-providers.mjs` to synchronize provider definitions into VS Code `chatLanguageModels.json` custom endpoint groups and Copilot CLI `~/.copilot/providers.json` registry; injected model-level `requestHeaders` (`Authorization` / `x-api-key`) and stripped redundant `Bearer` prefixes to bypass VS Code SecretStorage plaintext key eviction (`502 Invalid token`).
  - Added `copilot/scripts/doctor.mjs` diagnostic suite verifying SOPS, age keys, model channels, CLI JSON array registry, and plugin manifests.
  - Added `copilot/scripts/use-provider.sh` shell helper for instant Copilot CLI BYOK environment variable injection.
  - Created Agent Plugins 1.0 manifests (`copilot/plugin.json`, `copilot/mcp.json`).
- Refactored repository into clean peer platforms (`codex/`, `opencode/`, `copilot/`, `provider/`) with nested `AGENTS.md` documentation hierarchy.
- Refocused Codex plugin under `codex/` on native primary agent document and research evidence work with native GPT models; added author-side `paper-editor`, `paper-writing`, and `scientific-figures` skills, and updated marketplace manifests.
- Added high-fidelity XML compaction contract for OpenCode (`opencode/agents/compaction.md`), providing context preservation, adaptive reasoning exposition, and 64k token API budgets.

- Added a tested native-SVG export helper for Inkscape, retaining editable text and existing output recovery while surfacing renderer diagnostics; documented actual 1.4.4 composition, group movement and LaTeX-overlay tests.
- Added topic-based figure and analysis-workspace guidance, explicit source ownership, deprecated-candidate retention and version-aware manuscript preservation.
- Recorded demonstrated conversion limits for HTML-based SVG exports and required legacy entry-point inspection before help/dry-run calls, following an observed help-triggered render side effect.

## 1.2.8 - 2026-09-08

- Corrected substantial manuscript and key-figure workflows to require author-side rendered-page inspection, independent scientific and visual/editorial reviews, and same-reviewer verification after revision.
- Strengthened the paper reviewer’s figure-purpose, learning-semantics, typography and page-composition judgments, separating scientific recommendations from visual readiness and preserving phase-specific blind inputs.
- Added evolving figure-methodology, visual-review and SVG/Inkscape references, covering reference analysis, composition alternatives, layered production and actual publication-size checks; structured the two author skills with semantic XML sections while preserving YAML discovery metadata and lightweight local edits.
- Required runtime checks of both review streams and the installed reviewer’s current skill-exclusion paths after plugin reload, rather than treating static checks or image access as a design verdict.

## 1.2.7 - 2026-09-07

- Replaced OpenCode's fixed compaction prompt with an English high-fidelity XML contract and an unloaded Chinese review companion, supporting adaptive research/engineering exposition, meaningful completed-topic history, and accurate completion boundaries.
- Restored prior summaries when replacing the native compaction request template, stopped explicitly on unavailable history, and applied a compaction-only API output budget of up to 64,000 tokens; native OpenAI OAuth keeps its service-managed limit because the subscription endpoint rejects the parameter.
- Added regression coverage for repeated compaction, session isolation, history recovery, prompt registration, and provider output-budget handling.
- Made compact headings content-driven, kept abstracts in uninterrupted prose, and supplied retained recent updates to the compactor so its state can reflect completed work while native verbatim replay remains intact.
- Allowed optional text-native diagrams as working representations for the receiving agent's continued reasoning, without mandatory diagram sections or rendering dependencies.
- Set the configured OpenAI compaction agent's text verbosity to high instead of inheriting OpenCode's low default, leaving its prompt and reasoning-effort selection unchanged.
- Added a request-only checkpoint identity notice for receiving agents, without modifying saved summaries or carrying the notice into subsequent compaction.

## 1.2.6 - 2026-09-03

- Restored Autopilot's XML semantic sections, flipped preflight, maximum-useful-parallelism guidance, candidate pruning, and lightweight Mermaid control flow without reintroducing dossiers, lifecycle scripts, mandatory process documents, or the dedicated reviewer.

## 1.2.5 - 2026-09-03

- Slimmed OpenCode Autopilot to an explicitly activated, adaptive workflow centered on one maintained Goal plus native TODO, PTY, Git, and artifact state; project documentation is now task-driven rather than mandatory workflow maintenance.
- Removed the fixed Autopilot dossier, Python lifecycle CLI, semantic-phase records, dedicated convergence reviewer, reviewer host tools, and dossier-backed Goal completion guard while retaining the Research, Coding, and Paper evidence profiles.
- Made machine-local Goal options runtime-authoritative, seeded new autonomous work from the configured long-run defaults unless a Plan explicitly overrides them, and added the local fork's configurable `maxGoalTextCharacters` limit for rich Goal context.

## 1.2.4 - 2026-09-02

- Reworked OpenCode Autopilot around one sealed, local-only human agreement per run, adaptive semantic phases projected into one persistent Goal, low-intrusion native operational state, and explicit interruption/amendment semantics.
- Added a zero-dependency nested Autopilot dossier CLI with deterministic manifests, SHA-256 authority and amendment chains, strict lifecycle transitions, bounded Goal projection, fail-closed validation, convergence review identities, and finalization gates.
- Added the hidden Sol/max `autopilot-reviewer` with one persistent reviewer identity per run, host-attested task ownership, structured verdicts, optional cumulative-budget probe sandboxing, and mandatory approval before Autopilot completion.
- Integrated Goal with notifying PTYs and completion-only Autopilot guards through machine-local runtime-selectable forks, while preserving Build/Develop/Paper ownership, disabling the redundant visible Goal primary agent, and allowing read-only exploration across explicitly scoped external directories.

## 1.2.3 - 2026-08-31

- Persisted the user-selected Goal defaults of 1000 auto-continues, 40 active hours, a 100-million context-token ceiling, and a five-second cooldown in the portable tracked plugin configuration without weakening Plan or child-session gates.
- Enabled Goal session-title status so active objectives expose compact turn, duration, and context-budget progress without restoring the former expanded command prompt.

## 1.2.2 - 2026-08-31

- Kept `/goal` on the currently selected Build, Develop, or Paper primary agent instead of forcing every invocation through Build, while retaining the explicit Plan-agent execution hold.
- Pinned `opencode-goal-plugin` 0.9.0 and made bootstrap deduplication replace stale versioned or unversioned npm specs by package identity so tracked child-session and Plan safety options actually load.

## 1.2.1 - 2026-08-31

- Made Learning Forensics distinguish lightweight causal consultation from formal activation; activated cases now begin with a comprehensive maximum-useful-parallel blind round and then adaptively narrow to one to three focused lanes, primary-led convergence, or evidence-driven re-expansion.
- Moved executable probe ownership to the primary agent by default, including resource-safe parallel PTY waves, while retaining learning workers for independent causal challenge and exceptional blindness-preserving short probes and explore workers for bounded read-heavy retrieval.
- Defined one continuing dossier identity across ordinary checkpoint, metric, hypothesis, and causal-focus drift, with new immutable case snapshots only when a later blind round needs materially updated facts.

## 1.2.0 - 2026-08-30

- Added the OpenCode-only `autopilot` ability for explicitly authorized, no-question long-horizon Research, Coding, and Paper execution with lightweight topic-local contracts, evidence-guided iteration, resource-aware candidate waves, event-driven PTY/background continuation, and bounded Git/side-effect ownership.
- Made user-started Goal workflows wait for active background subagents and remain held under both built-in Plan and `labflow-plan`, without making Goal an Autopilot dependency.
- Added an official ChatGPT Pro `gpt-image-2` backend through OpenCode's in-memory OAuth auth-loader and the Codex hosted image-generation tool, configurable Pro-first and relay-first default routes, deterministic fallback boundaries, and retained Lucoo/GMN profiles.

## 1.1.1 - 2026-08-30

- Exposed OpenCode's native GPT-5.6 Sol, Terra, and Luna Fast modes for ChatGPT OAuth while retaining their Standard entries and existing defaults.

## 1.1.0 - 2026-08-30

- Added cross-platform `learning-forensics`, a causal investigation method for supervised, unsupervised, self-supervised, generative, reinforcement-learning, and robotics failures that freezes hypothesis-free casefiles, locates the earliest broken learning link, and prioritizes discriminative probes before formal tuning.
- Added the reusable hidden `learning-worker` for up to eight independent blind lenses, resumable cross-examination, focused external evidence, disjoint audit artifacts, and explicitly bounded ten-minute probe execution while the primary agent retains scientific judgment and human-facing synthesis.
- Added local-only learning case dossiers with dynamic paper-flavor topic reports, sealed case identities, evidence indexes, hidden worker state, isolated probe scaffolds, and a standard-library `init`/`new-case`/`seal-case`/`new-probe`/`validate` helper.
- Added tracked `opencode-pty` integration and global long-process ownership rules so primary agents can launch user-approved formal jobs with exit notifications, focused log recovery, and explicit permission caveats without polling.

## 1.0.3 - 2026-08-24

- Rebuilt `labflow-develop` around an adaptive evidence-guided research loop that inspects discoverable facts first, works one to three dependent frontier questions at a time, carries decisions forward, and converts empirical uncertainty into minimal validation probes without forcing routine discussions through an interview.
- Added project-aware `docs/<session-topic>/decision-tree.md` and `record.md` checkpoints with synchronized research-state frontmatter, traceable Mermaid decision maps, semantically lossless context records, explicit supersession, and safe Develop-to-Plan recovery boundaries.
- Tuned Develop toward natural colleague-style research dialogue inspired by Feynman's explanatory clarity and Fowler's design judgment, with plain-language intuition, restrained terminology, reasoned recommendations, and less boilerplate or mixed-language phrasing.

## 1.0.2 - 2026-08-17

- Restored native ChatGPT Plus/Pro OAuth for the `openai` provider by removing the Routin Plan endpoint and managed credential injection; relay providers continue to use distinct IDs.
- Limited native OpenAI selection to the GPT-5.6 Sol, Terra, and Luna models and configured each with a 372k context/input budget and 64k output budget.

## 1.0.1 - 2026-08-12

- Added a unified read-only OpenCode `explore-worker` for bounded local and external evidence retrieval with caller-selected `fast`, `normal`, or `deep` scope profiles, `normal` by default, resumable profile changes, timely diminishing-return stops, and user-overridable Luna/xhigh model defaults; disabled the built-in `explore` and `general` workers.
- Rebuilt `neat-freak` as a compact cross-platform governance method for existing root and nested `AGENTS.md` and `README.md` files, including explicit creation and maintenance authorization, a 150-line AGENTS limit, a stable engineering-contract template, and research-oriented human README guidance.
- Tightened shared delegation guidance and the codebase, external, and deep-research routes around one coherent worker per evidence chain, direct reads for known targets, background prefetch, task reuse, and concise evidence returns before worker context growth delays the parent session.
- Made newly initialized literature-forensics dossiers ignore their entire local directory through a dossier-owned `.gitignore`, keeping all research artifacts out of the enclosing Git worktree without changing the host repository's ignore rules.

## 1.0.0 - 2026-08-07

- Moved portable OpenCode defaults, third-party plugin declarations, eight relay providers, and twenty-five model definitions into tracked YAML loaded by the labflow plugin, while reducing the machine-local global config to a generated startup bootstrap.
- Added explicit SOPS + per-device age migration, authorization, backup, idempotency, dependency checks, and doctor workflows; provider credentials now enter request-time secure fetch closures instead of resolved OpenCode config or diagnostic output.
- Added named imagegen profiles and conservative ordered routes, including Lucoo and GMN `gpt-image-2` profiles, retry classification, ambiguous-timeout controls, redacted failures, and rollback-safe staged output commits.
- Added deterministic config, migration, authentication, leakage, fallback, and plugin regression coverage, plus public-repository setup and new-device authorization documentation.

## 0.10.7 - 2026-07-27

- Added explicit `useLatestAttachedImages` support for referring to the most recent image-bearing user message across turns without weakening the strict current-message semantics of `useAttachedImages`.
- Documented current, latest-session, workspace-path, fresh-generation, and correction branches in the imagegen skill's XML/Mermaid workflow, with mutually exclusive one-shot attachment scopes.
- Removed the asymmetric build-only per-turn system marker and restored native OpenCode agent-switching semantics; explicit user reminders or fresh sessions handle residual same-session confusion.
- Strengthened Git Task Flow version closure so accepted VERSION/Changelog releases receive verified `v${VERSION}` tags, with explicit handling for legacy and skipped versions.

## 0.10.6 - 2026-07-25

- Let user-level OpenCode configuration override the bundled `literature-worker` agent definition, including provider and model selection, while retaining its portable defaults for all unspecified fields.

## 0.10.5 - 2026-07-24

- Count only unique papers with a downloaded, verified PDF read at `full` depth, including the main body, method, experiments/results, limitations/discussion, and relevant appendices; title, metadata, abstract, citation, and targeted-page evidence remains uncounted.
- Replace paper-discovery and primary-read budgets with `max_full_papers`, defaulting to `fast: 0`, `normal: 3`, and `deep: 5`; allow fast targeted key-page checks and resume the same task ID across explicit profile assignments in one evidence chain.

## 0.10.4 - 2026-07-22

- Added bounded Responses API reference-image editing for up to four local PNG/JPEG/WebP inputs, including explicit current-message OpenCode image attachments, worktree-safe input snapshots, reference lineage, and request-versus-actual size metadata.
- Extended the imagegen skill with upload editing, local-output iteration, fresh-regeneration branching, preserved iteration history, and at most two autonomous corrections for objective visual constraint failures.
- Added deterministic CLI and mock-provider plugin tests for text-only generation, multi-image edit payloads, attachment lifecycle, API boundaries, output writing, and path safety.

## 0.10.3 - 2026-07-21

- Let image-generation profiles reuse any configured OpenCode provider, with `routin-plan/gpt-5.6-sol` as the bundled Responses API default.
- Refactored `labflow-develop` into a compact nonlinear research-dialogue agent for intent framing, method critique, mathematical explanation, adaptive visualization, and zero-symbol design scaffolds.
- Added a build-only per-turn agent marker so same-session switches do not remain constrained by a previously active primary agent's mode prompt.
- Added OpenCode Desktop LaTeX delimiter guidance, highlighted `labflow-plan` in the agent UI, and tightened parallel codebase-research guidance.
- Corrected file-based plugin update guidance, aligned cross-agent handoffs with the broader Develop role, and standardized Markdown prose as one physical line per paragraph.

## 0.10.2 - 2026-07-15

- Added cross-platform Background-First Prefetch and subagent-continuity guidance: launch delegated work asynchronously when available, continue non-overlapping main-agent work, wait only at dependency barriers, reuse related workers, keep write ownership disjoint, and verify critical facts before final synthesis.

## 0.10.1 - 2026-07-13

- Added OpenCode and Codex subagent-continuity guidance: use workers primarily for read-heavy work, resume the same bounded evidence chain when useful, and keep implementation, user context, and final synthesis with the primary agent.

> Historical tag note: `0.10.1` had no independent VERSION commit; its notes landed together with `0.10.2`, so no `v0.10.1` tag exists.

## 0.10.0 - 2026-07-12

- Decoupled scholarly retrieval from the `literature-forensics` skill: the skill now consumes the independently installed `litnav` CLI and retains only a standard-library research-directory helper.
- Split literature dossiers into researcher-facing `overview.md`, curated `MAP.md`, and complete `topics/*.md` reports versus hidden `.research/` audit, PDF, bibliography, and task state.
- Added explicit `fast`, `normal`, and `deep` literature-worker profiles with research-language propagation and bounded new-paper/primary-read limits.
- Fixed plugin agent loading so YAML frontmatter configures model, variant, permissions, and prompt separately; `literature-worker` now resolves to `gmn/gpt-5.6-terra` with `xhigh` reasoning.

## 0.9.0 - 2026-07-10

- Added the OpenCode-only `literature-forensics` skill for research-question framing, prior-art verification, citation snowballing, evidence grading, novelty-boundary analysis, and durable human-first research dossiers.
- Added a local Python CLI that searches and reconciles arXiv, OpenAlex, Semantic Scholar, and Crossref metadata; maintains a concurrent SQLite evidence cache; traverses bounded citation graphs; downloads verified PDFs; exports BibTeX; and persists resumable worker state.
- Added the hidden `literature-worker` subagent for bounded topic-lane research while keeping the primary agent responsible for key-paper verification, visual evidence, synthesis, and scientific claims.
- Upgraded the bilingual `pdf-read` guidance to the pdf-reader MCP v3 evidence workflow with document maps, targeted search, page rendering, region crops, optional OCR, and visual source verification.

## 0.8.0 - 2026-07-10

- Replaced the legacy `/imagegen` command with a plugin-registered `imagegen` tool that returns structured output directly to OpenCode agents.
- Added independent, layered image-generation configuration with Images API and Responses API support, local secret overrides, environment overrides, and safe workspace-relative output paths.
- Added plugin dependency installation and legacy command cleanup to the OpenCode installer, and removed the redundant vision-only subagent now that the active model stack handles images natively.

## 0.7.0 - 2026-07-01

- Added `labflow-paper`, an OpenCode primary agent for research paper preparation, writing guidance, claim/evidence alignment, reviewer-style critique, polishing, and submission readiness.
- Registered `labflow-paper` in the OpenCode plugin and updated install messaging so the paper agent appears alongside `labflow-develop` and `labflow-plan` after restart.
- Switched OpenCode agent prompt loading to explicit startup-time file reads so plugin-registered agents receive their full prompt bodies reliably.
- Refreshed OpenCode guidance around Plan Mode, distributed prompting conflicts, tool availability, codebase research, external research routing, and annotation cleanup.
- Removed the legacy `plugins/labflow/benchmark/test_rag.md` RAG benchmark note from the active tracked surface.

## 0.6.1 - 2026-06-25

- Bundled DeepWiki as a labflow Codex MCP server for public GitHub repository code maps, source location, and implementation explanations.
- Updated Codex and OpenCode `external-research` routing to use DeepWiki before lower-level GitHub/source tooling when the task is public repository structure or source understanding.

## 0.6.0 - 2026-06-14

- Added `labflow-plan`, a read-only OpenCode primary agent that adapts Codex Plan Mode into an explore-first, question-driven workflow ending in a `<proposed_plan>` block.
- Updated OpenCode integration docs and install messaging to route structured planning through `labflow-plan`, implementation through `build`, and nonlinear R&D/scaffolding through `labflow-develop`.
- Documented the `self-update` evidence path for checking OpenCode configuration and internals via ctx7 first, then GitHub source for the installed version.

## 0.5.1 - 2026-06-14

- Tightened `codebase-research` so agents must load/read the `ccc` skill before semantic code retrieval, and synchronized the Codex/OpenCode English and Chinese skill copies around `ccc` as the active local semantic search tool.

## 0.5.0 - 2026-06-08

- Added OpenCode integration: plugin-based architecture with `labflow.ts` config hook injecting global rules, primary agent (`labflow-develop` merges idea-refine + design-scaffold), `vision` subagent, and 10 adapted ability skills.
- Split `AGENTS.md` into thin cross-platform entry + `AGENTS_Codex.md` + `AGENTS_Opencode.md`.
- Added `neat-freak` skill (end-of-session AGENTS.md/docs knowledge cleanup) for both Codex and OpenCode.
- Rewrote `pdf-read` skill with `pdf-reader` MCP as primary tool and image reading emphasis.
- Added `<tools>` CLI reference section to `stage-AGENTS.md` and `labflow-rules.md`.
- Migrated `stage-AGENTS.md` global rules (`feedback-and-discussion`, `distributed-prompting`) into OpenCode's additive `instructions` mechanism.
- Removed filler routing lines from `deep-research` and `external-research`.
- Updated `.gitignore` with labflow workspace file.

## 0.4.1 - 2026-06-02

- Reworked `codebase-research` around a provider-neutral local retrieval evidence chain: semantic/code-RAG recall, `tree`/`fd`/`rg` shell narrowing, and key-file reading.
- Added a Chinese companion `SKILL_CN.md` for `codebase-research`.
- Removed the bundled Augment/Auggie MCP server config and updated project prompts/docs to avoid treating Augment as the default local semantic search provider.
- Added IsaacLab RAG benchmark questions while ignoring generated benchmark result reports.
