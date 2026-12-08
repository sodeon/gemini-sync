# Personal Cross-Machine Dev Environment (`github.com/sodeon/gemini-sync`)

Cross-platform **Route B (`chezmoi` + `mise` + `OpenSpec` + `gh`)** environment for **macOS**, **Linux**, and **Windows (Native)**, paired with Antigravity global skills (`env-sync`, `grill-to-spec`).

Specification & editable decisions: [docs/specs/env-sync-SPEC.md](./docs/specs/env-sync-SPEC.md)

---

## 1. Deploy on a Brand-New Computer (Single Command)

### macOS / Linux
```bash
# Global environment only:
curl -fsSL https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.sh | sh

# Global environment + clone & initialize a project (accepts owner/project, project, or full URL):
curl -fsSL https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.sh | sh -s -- owner/project
```

### Windows (Native PowerShell)
```powershell
# Global environment only:
irm https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.ps1 | iex

# Global environment + clone & initialize a project (accepts owner/project, project, or full URL):
$env:PROJECT="owner/project"; irm https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.ps1 | iex
```

---

## 2. Everyday Operations (via Antigravity `env-sync` Skill)

Once deployed, open Antigravity on any machine and invoke naturally:

- **Publish updates to GitHub**: 「用 `env-sync` 推送我的環境設定到 GitHub」
  *(Runs `chezmoi re-add` → mandatory secret/PII scan → diff review → commit & push via `gh`)*
- **Update environment with Compatibility Breaks & New Features report**: 「用 `env-sync` 更新環境並列出 compatibility breaks 與 new features」
  *(Snapshots before versions → major-bump pre-check gate → `chezmoi update` + `mise upgrade` → fetches official release notes for upgraded tools → prints & saves report to `~/.local/state/agy-env/update-report-YYYY-MM-DD.md` with exact rollback commands)*
- **Enable cross-machine spec management in ANY project (tool-agnostic)**:
  ```bash
  mise run spec-init
  ```
  *(To refresh project spec templates later: `mise run spec-update`. To swap the underlying spec tool in the future, change 1 line in `~/.config/mise/config.toml`.)*
- **Start an interactive interview before planning**: 「用 `grill-to-spec` 訪談需求」

---

## 3. What Is Synced (Public-Safe)
- `~/.config/mise/config.toml` (`chezmoi`, `gh`, `node@22`, `npm:@fission-ai/openspec`)
- `~/.gemini/config/skills/grill-to-spec/` & `~/.gemini/config/skills/env-sync/`
- `~/.gitconfig` (sanitized cross-platform template; put private overrides in `~/.gitconfig.local`)
- `~/.shell_aliases.sh` (curated cross-platform bash/zsh aliases)

> **Never synced** (guarded by `.chezmoiignore` + `scan-secrets`): `~/.gemini/config/config.json`, `~/.gemini/antigravity/brain/**`, `.env`, private keys, credentials.
