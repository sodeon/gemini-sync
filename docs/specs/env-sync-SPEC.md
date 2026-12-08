---
spec_version: 3
topic: "env-sync"
status: "ready"
updated_at: "2026-12-08"
---

# SPEC: Cross-Machine Antigravity Environment Sync, Deploy & Upgrade Advisor (`env-sync`)

> **How to edit & re-run**: Change any `Answer:` below (optionally set `Status: edited`), save this file, and tell Antigravity:
> `請依這份 SPEC.md 的修改重跑 grill-to-spec，只重問受影響的下游決策。`

## 1. Context & Goal
- **Problem Statement**: Provide a unified Antigravity global skill + cross-platform bootstrap/update workflow backed by `chezmoi` + `mise` + `OpenSpec` + `gh` so the developer can publish environment configs to GitHub, deploy onto any new macOS / Linux / Windows (Native) computer in one command (optionally bootstrapping a project repo), and upgrade the environment with an automated Compatibility Breaks & New Features report.
- **Verified Codebase Facts**:
  - Host machine runs Linux (`zsh`), `mise` `2026.12.5`, `chezmoi` `v2.74.2`, `node` `v22.23.5`, `openspec` `2.3.0`.
  - Global `mise` config resides at `~/.config/mise/config.toml` across macOS, Linux, and Windows Native (`%USERPROFILE%\.config\mise\config.toml`).
  - Global Antigravity skills reside at `~/.gemini/config/skills/` (currently includes `grill-to-spec`).
  - `chezmoi` source repo is initialized at `~/.local/share/chezmoi`, git global identity is `sodeon`, and no `~/.ssh/*.pub` key exists on this host.
- **Explicit Non-Goals**:
  - Do NOT sync `~/.gemini/config/config.json`, `~/.gemini/antigravity/brain/**`, `.env`, private keys, or raw tokens.
  - Do NOT replace `chezmoi`, `mise`, or `OpenSpec` with custom reimplementations.

---

## 2. Editable Decision Ledger

### D-01: Integration Surface & Execution Model
- **Status**: `locked`
- **Depends On**: `none`
- **Question**: What form should the integrated push / deploy / update workflow take?
- **Answer**: Antigravity Global Skill (`env-sync` in `~/.gemini/config/skills/env-sync/`) backed by a zero-dependency Python 3 helper script for deterministic operations (version snapshots, major-bump detection, secret scanning, report persistence), while the Agent orchestrates steps and summarizes official release notes.
- **Alternatives Rejected**: Global `mise` tasks only; standalone external CLI repository.
- **Rationale**: Combines deterministic safety checks with Agent-powered synthesis of official changelogs against the user's actual configs.

### D-02: GitHub Repository Visibility & Authentication
- **Status**: `locked`
- **Depends On**: `D-01`
- **Question**: Should the dotfiles repository be Public or Private, and how should authentication work?
- **Answer**: Public repository (`https://github.com/sodeon/gemini-sync`) using HTTPS authentication via `gh` CLI (installed globally via `mise`).
- **Alternatives Rejected**: Private repo + HTTPS; Private repo + per-machine SSH keys; manual PAT without `gh`.
- **Rationale**: Allows zero-auth one-command deploy on brand-new machines while `gh auth login` simplifies HTTPS pushes across macOS, Linux, and Windows. Requires strict pre-push secret/PII scanning.

### D-03: New-Machine Deploy Automation Scope
- **Status**: `locked`
- **Depends On**: `D-02`
- **Question**: How much should the single deploy command automate on a fresh computer?
- **Answer**: Full-auto global setup + optional project initialization: install `mise` and `chezmoi` if missing, run `chezmoi init --apply https://github.com/sodeon/gemini-sync.git`, idempotently enable shell `mise activate`, run `mise install`, run environment health check, and if an optional project Git URL is passed, clone it and run project-level `mise install` + `.env.example` / `openspec` check.
- **Alternatives Rejected**: Global-only without project clone; conservative mode skipping shell activation.
- **Rationale**: Minimizes onboarding friction on any OS down to one command for both global tools and first project startup.

### D-04: Environment Update Scope & Upgrade Policy
- **Status**: `locked`
- **Depends On**: `D-01, D-02`
- **Question**: What should the update command upgrade and how aggressively?
- **Answer**: Snapshot current versions → `chezmoi update` → `mise self-update` & `mise upgrade` (respecting pinned major ranges in `config.toml`, upgrading `latest` tools like `openspec`, `chezmoi`, `gh`) → if currently inside a project containing `openspec/`, ask before running `openspec update`.
- **Alternatives Rejected**: Global-only ignoring project `openspec/`; aggressive `--bump` across all major versions automatically.
- **Rationale**: Gets fresh features for CLI tools safely without silently breaking pinned runtime major versions (e.g., Node 22).

### D-05: Compatibility Breaks & New Features Report & Major-Bump Gate
- **Status**: `locked`
- **Depends On**: `D-04`
- **Question**: How should compatibility breaks and new features be reported and persisted?
- **Answer**: Post-update structured report displayed in chat AND persisted to `~/.local/state/agy-env/update-report-YYYY-MM-DD.md` (with before/after version table, compatibility breaks/deprecations checked against local configs, notable new features, and exact one-line rollback commands). Additionally, if a major version bump (e.g., `2.x → 3.x`) is detected before upgrading, fetch breaking changes and ask user confirmation first.
- **Alternatives Rejected**: Chat-only without saved log; unconditional two-step confirmation even for patch bumps.
- **Rationale**: Zero friction on routine minor/patch updates, automatic safety brake on major upgrades, and durable audit history.

### D-06: GitHub Repository Coordinates & Tooling
- **Status**: `locked`
- **Depends On**: `D-02`
- **Question**: Which GitHub repo coordinates and CLI tool should be used?
- **Answer**: `github.com/sodeon/gemini-sync`, with `gh = "latest"` added to `~/.config/mise/config.toml`.
- **Alternatives Rejected**: Default `dotfiles` name; manual repo creation without `gh`.
- **Rationale**: Explicit repo name (`gemini-sync`) passed via full HTTPS URL in `bootstrap.sh` / `bootstrap.ps1`.

### D-07: Public Repo Sync Boundary & Sanitization
- **Status**: `locked`
- **Depends On**: `D-02`
- **Question**: Which files should be synced in the public dotfiles repository?
- **Answer**: Sync `~/.config/mise/config.toml`, custom global Antigravity skills (`grill-to-spec`, `env-sync`), sanitized cross-platform `.gitconfig`, curated cross-platform shared shell aliases, and root `bootstrap.sh` / `bootstrap.ps1` (excluded from `$HOME` via `.chezmoiignore`). Strictly exclude `.gemini/config/config.json`, `brain/**`, `.env`, keys, personal paths, and credentials; run mandatory pre-push secret/PII scan + full diff review before every push.
- **Alternatives Rejected**: Minimal allowlist without `.gitconfig` or shared aliases.
- **Rationale**: Shares ergonomic Git settings and portable aliases safely across machines after explicit sanitization.

---

## 3. Synthesized Specification

### Functional Requirements
- [ ] Add `gh = "latest"` to `~/.config/mise/config.toml` and sync into `chezmoi`.
- [ ] Provide sanitized `dot_gitconfig` and curated portable shell aliases (`dot_shell_aliases.sh`) inside `~/.local/share/chezmoi/`, with zero personal tokens, local-only paths, or credentials.
- [ ] Implement global Antigravity skill `~/.gemini/config/skills/env-sync/SKILL.md` covering `publish` (push to GitHub), `deploy` (instructions/bootstrap), and `update` (snapshot → major-bump gate → upgrade → official changelog fetch → Compatibility Breaks & New Features report + persistence).
- [ ] Implement `~/.gemini/config/skills/env-sync/scripts/env_sync_helper.py` (Python 3 stdlib only, macOS/Linux/Windows Native) with subcommands: `snapshot`, `diff-versions`, `fetch-releases`, `scan-secrets`, `write-report`.
- [ ] Provide cross-platform root deploy scripts in `github.com/sodeon/dotfiles`:
  - `bootstrap.sh` (macOS / Linux): installs `mise` + `chezmoi`, runs `chezmoi init --apply sodeon`, idempotently adds `mise activate` to user's shell rc (before any `return 0`), runs `mise install`, optionally clones `<project-git-url>` and runs project `mise install`.
  - `bootstrap.ps1` (Windows Native PowerShell): installs `mise` + `chezmoi` via `winget`, runs `chezmoi init --apply sodeon`, idempotently adds `mise activate pwsh` to `$PROFILE`, runs `mise install`, optionally clones `<project-git-url>` and runs project `mise install`.
- [ ] Keep `bootstrap.sh`, `bootstrap.ps1`, `docs/`, `README.md`, `.gitattributes`, `.gemini/config/config.json`, `.gemini/antigravity/brain/**`, and secrets in `.chezmoiignore`.

### Edge Cases & Failure Modes
- `zsh` rc file containing `return 0` before EOF → insert `mise activate` safely before `return 0` or avoid duplicate injection.
- Public repo accidental secret staging → `scan-secrets` fails with non-zero exit code on `.env`, private keys, GitHub/Google/AWS tokens, or `config.json`.
- GitHub API rate limit when fetching release notes → gracefully degrade with fallback links / `gh api` (authenticated when `gh` is logged in) or Agent `search_web` lookup so upgrade reporting never crashes.
- Major version bump detected during `update` → pause before upgrading that tool, fetch release notes, and require explicit user approval.

---

## 4. Verification & Acceptance Criteria
- [ ] `mise exec -- gh --version` succeeds and `~/.config/mise/config.toml` includes `gh`.
- [ ] Automated Python unit tests verify `env_sync_helper.py` (`snapshot`, `diff-versions` including major-bump detection, `scan-secrets` blocking tokens & `.env`, and `write-report` generating valid Markdown in a temp state dir).
- [ ] `sh -n ~/.local/share/chezmoi/bootstrap.sh` passes syntax check.
- [ ] `env_sync_helper.py scan-secrets ~/.local/share/chezmoi` returns PASS (zero secrets/PII in public dotfiles repo).
- [ ] `chezmoi managed` lists expected portable files and excludes `bootstrap.sh`, `bootstrap.ps1`, `docs/`, `config.json`, and `brain/`.

---

## 5. Revision Log
- **v1 (2026-12-08)**: Initial specification locked via `/grill-me` (D-01..D-07).
- **v2 (2026-12-08)**: Renamed GitHub repository from `sodeon/dotfiles` to `sodeon/gemini-sync` and updated bootstrap scripts to pass the full repository URL to `chezmoi init --apply`.
- **v3 (2026-12-08)**: Abstracted project spec initialization behind tool-agnostic global mise tasks (`mise run spec-init` / `mise run spec-update`) and simplified bootstrap project arguments to `owner/project` shorthand (plus `$env:PROJECT` on Windows PowerShell).

---

## Snapshot (Machine Diff Anchor — Do Not Edit)

| ID | Locked Answer |
| :--- | :--- |
| `D-01` | Antigravity Global Skill (`env-sync` in `~/.gemini/config/skills/env-sync/`) backed by a zero-dependency Python 3 helper script for deterministic operations (version snapshots, major-bump detection, secret scanning, report persistence), while the Agent orchestrates steps and summarizes official release notes. |
| `D-02` | Public repository (`https://github.com/sodeon/gemini-sync`) using HTTPS authentication via `gh` CLI (installed globally via `mise`). |
| `D-03` | Full-auto global setup + optional project initialization: install `mise` and `chezmoi` if missing, run `chezmoi init --apply https://github.com/sodeon/gemini-sync.git`, idempotently enable shell `mise activate`, run `mise install`, run environment health check, and if an optional project Git URL is passed, clone it and run project-level `mise install` + `.env.example` / `openspec` check. |
| `D-04` | Snapshot current versions → `chezmoi update` → `mise self-update` & `mise upgrade` (respecting pinned major ranges in `config.toml`, upgrading `latest` tools like `openspec`, `chezmoi`, `gh`) → if currently inside a project containing `openspec/`, ask before running `openspec update`. |
| `D-05` | Post-update structured report displayed in chat AND persisted to `~/.local/state/agy-env/update-report-YYYY-MM-DD.md` (with before/after version table, compatibility breaks/deprecations checked against local configs, notable new features, and exact one-line rollback commands). Additionally, if a major version bump (e.g., `2.x → 3.x`) is detected before upgrading, fetch breaking changes and ask user confirmation first. |
| `D-06` | `github.com/sodeon/gemini-sync`, with `gh = "latest"` added to `~/.config/mise/config.toml`. |
| `D-07` | Sync `~/.config/mise/config.toml`, custom global Antigravity skills (`grill-to-spec`, `env-sync`), sanitized cross-platform `.gitconfig`, curated cross-platform shared shell aliases, and root `bootstrap.sh` / `bootstrap.ps1` (excluded from `$HOME` via `.chezmoiignore`). Strictly exclude `.gemini/config/config.json`, `brain/**`, `.env`, keys, personal paths, and credentials; run mandatory pre-push secret/PII scan + full diff review before every push. |
