---
name: env-sync
description: >-
  Use this skill when the user wants to publish/push their cross-machine dev environment
  (chezmoi + mise + OpenSpec + Antigravity skills) to GitHub (github.com/sodeon/gemini-sync),
  deploy it onto another macOS/Linux/Windows computer, or update the environment and produce
  a Compatibility Breaks & New Features report with rollback commands.
---

# Environment Sync, Deploy & Upgrade Advisor (`env-sync`)

This skill orchestrates the **Route B (`chezmoi` + `mise` + `OpenSpec` + `gh`)** cross-machine environment stored at `https://github.com/sodeon/gemini-sync` (Public repo, HTTPS).

Deterministic operations (version snapshots, major-bump detection, GitHub release fetching, public-repo secret scanning, and report persistence) are handled by the bundled zero-dependency Python 3 helper:
[scripts/env_sync_helper.py](./scripts/env_sync_helper.py)

Let `<HELPER>` denote the absolute path to `scripts/env_sync_helper.py` next to this `SKILL.md`.

---

## Mode 1: Publish Environment to GitHub (`publish` / `push`)

Use when the user asks to push or publish their environment / dotfiles / skills to GitHub.

1. **Refresh managed files**:
   - Run `mise exec -- chezmoi re-add` to pull updates from `$HOME` into `~/.local/share/chezmoi`.
2. **Mandatory Public-Repo Secret Scan (HARD GATE)**:
   - Run `python3 <HELPER> scan-secrets ~/.local/share/chezmoi` (or `python <HELPER> ...` on Windows).
   - **If exit code != 0, STOP IMMEDIATELY.** Report the flagged file path and line number (never print raw secret values) and fix before proceeding.
3. **Review Diff Before Public Push**:
   - Run `mise exec -- chezmoi git -- status --short` and `mise exec -- chezmoi git -- diff`.
   - Summarize every file being added/changed and confirm with the user before pushing to the Public repo.
4. **Verify GitHub Auth & Push**:
   - Check `mise exec -- gh auth status`. If not authenticated, instruct the user to run `gh auth login`.
   - If `origin` remote does not exist yet:
     - Commit in `~/.local/share/chezmoi` and create the public repo via:
       `mise exec -- gh repo create sodeon/gemini-sync --public --source ~/.local/share/chezmoi --remote origin --push`
   - If `origin` already exists:
     - `mise exec -- chezmoi git -- add -A`
     - `mise exec -- chezmoi git -- commit -m "<concise summary>"`
     - `mise exec -- chezmoi git -- push`

---

## Mode 2: Deploy on Another Machine (`deploy`)

When the user asks how to deploy on another computer (or wants the single-command bootstrap):

- **macOS / Linux (Global environment only)**:
  ```bash
  curl -fsSL https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.sh | sh
  ```
- **macOS / Linux (Global environment + clone & init a project)**:
  ```bash
  curl -fsSL https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.sh | sh -s -- owner/project
  ```
- **Windows Native PowerShell (Global environment only)**:
  ```powershell
  irm https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.ps1 | iex
  ```
- **Windows Native PowerShell (Global environment + clone & init a project)**:
  ```powershell
  $env:PROJECT="owner/project"; irm https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.ps1 | iex
  ```

---

## Mode 3: Enable Cross-Machine Spec Management in Any Project (`spec-init`)

Use when the user asks to enable cross-machine spec/workflow management in a new or existing project (tool-agnostic — the backing spec engine is configured centrally in `~/.config/mise/config.toml`):

```bash
mise run spec-init
```

- Runs inside the current project directory (`dir = "{{ cwd }}"`), setting up project-scoped Antigravity skills and spec folders without coupling the user workflow to any specific backend CLI name.

---

## Mode 4: Update Environment with Compatibility Breaks & New Features Report (`update`)

Use when the user asks to update/upgrade the environment and explain compatibility breaks and new features.

### Step 1: Capture Pre-Update Snapshot
```bash
python3 <HELPER> snapshot --out /tmp/agy-env-before.json
```

### Step 2: Check Outdated Tools & Major-Bump Gate
```bash
python3 <HELPER> check-outdated
```
- Inspect `major_bumps` in the JSON output.
- **If `major_bumps` is non-empty**:
  1. For each major-bumped tool, fetch its official release notes:
     `python3 <HELPER> fetch-releases --tool <tool> --from <current> --to <latest>`
     (If offline or GitHub API is rate-limited, use `search_web` to verify official release notes.)
  2. Present the **Breaking Changes** to the user and **wait for explicit confirmation** before running the upgrade.

### Step 3: Execute Safe Upgrades
1. Sync dotfiles & global skills: `mise exec -- chezmoi update`
2. Upgrade `mise` and global tools (respecting pinned major ranges in `~/.config/mise/config.toml`; upgrading `latest` tools):
   - `mise self-update -y` (if installed via standalone binary; ignore cleanly if managed by brew/winget)
   - `mise upgrade`
3. **Project-level check (optional)**:
   - If the active workspace has cross-machine spec management enabled (`openspec/`), **ask the user first** before running `mise run spec-update`.

### Step 4: Capture Post-Update Snapshot & Compute Exact Diff
```bash
python3 <HELPER> snapshot --out /tmp/agy-env-after.json
python3 <HELPER> diff-versions --before /tmp/agy-env-before.json --after /tmp/agy-env-after.json
```

### Step 5: Fetch Official Release Notes & Generate Tailored Report
1. For every tool listed under `upgraded` in `diff-versions`, run:
   ```bash
   python3 <HELPER> fetch-releases --tool <tool> --from <before> --to <after>
   ```
   (Fall back to `search_web` if GitHub API is unavailable or truncated.)
2. Cross-check all breaking changes and deprecations against the user's **actual local configs**:
   - `~/.config/mise/config.toml`
   - `~/.gitconfig`
   - `~/.gemini/config/skills/`
   - Active project's `openspec/config.yaml` and `mise.toml` (if any)
3. Synthesize a concise Markdown report with these exact 4 sections:
   - **1. Version Diff Table** (`Tool | Before | After | Bump`)
   - **2. ⚠️ Compatibility Breaks & Deprecations** (explicitly state whether each affects current local configs; or state "None detected in official release notes")
   - **3. ✨ New Features Worth Using** (actionable highlights only — skip noise)
   - **4. 🔧 Rollback Commands** (copy exact `mise use -g <tool>@<before>` commands from `diff-versions`)
4. **Persist & Display**:
   - Save the report via:
     `python3 <HELPER> write-report --input <report-file>`
     (writes to `~/.local/state/agy-env/update-report-YYYY-MM-DD.md`).
   - Display the report concisely in chat with a clickable link to the saved report file.
