#!/usr/bin/env sh
# One-command cross-platform deploy for macOS and Linux.
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.sh | sh
#   curl -fsSL https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.sh | sh -s -- owner/project [target-dir]
#   PROJECT=owner/project curl -fsSL https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.sh | sh

set -eu

DEFAULT_OWNER="${DOTFILES_GITHUB_USER:-sodeon}"
DOTFILES_REPO="${DOTFILES_REPO:-https://github.com/sodeon/gemini-sync.git}"
PROJECT_SPEC="${1:-${PROJECT:-}}"
PROJECT_DIR="${2:-${PROJECT_DIR:-}}"

log() {
  printf '[bootstrap] %s\n' "$1"
}

resolve_project_url() {
  spec="$1"
  case "$spec" in
    http://*|https://*|ssh://*|git@*|/*)
      printf '%s\n' "$spec"
      ;;
    */*)
      clean="${spec%.git}"
      printf 'https://github.com/%s.git\n' "$clean"
      ;;
    *)
      clean="${spec%.git}"
      printf 'https://github.com/%s/%s.git\n' "$DEFAULT_OWNER" "$clean"
      ;;
  esac
}

# 1. Verify git & curl
for req in git curl; do
  if ! command -v "$req" >/dev/null 2>&1; then
    printf '[ERROR] Required tool "%s" not found. Install it first and re-run.\n' "$req" >&2
    exit 1
  fi
done

# 2. Install mise if missing
MISE_BIN=""
if command -v mise >/dev/null 2>&1; then
  MISE_BIN="$(command -v mise)"
elif [ -x "$HOME/.local/bin/mise" ]; then
  MISE_BIN="$HOME/.local/bin/mise"
else
  log "Installing mise..."
  curl -fsSL https://mise.run | sh
  MISE_BIN="$HOME/.local/bin/mise"
fi
export PATH="$HOME/.local/bin:$PATH"
log "Using mise: $("$MISE_BIN" --version | tail -n 1)"

# 3. Ensure chezmoi is available (via mise)
if ! command -v chezmoi >/dev/null 2>&1; then
  log "Installing chezmoi via mise..."
  "$MISE_BIN" use -g chezmoi
fi

# 4. Initialize or update dotfiles via chezmoi
if [ -d "$HOME/.local/share/chezmoi/.git" ]; then
  log "Updating existing chezmoi dotfiles..."
  "$MISE_BIN" exec -- chezmoi update --apply
else
  log "Applying dotfiles from ${DOTFILES_REPO}..."
  "$MISE_BIN" exec -- chezmoi init --apply "$DOTFILES_REPO"
fi

# 5. Idempotently configure shell activation for mise + shared aliases
configure_shell_rc() {
  rc_file="$1"
  shell_name="$2"
  [ -n "$rc_file" ] || return 0
  [ -f "$rc_file" ] || touch "$rc_file"

  if ! grep -q "mise activate" "$rc_file" 2>/dev/null; then
    log "Adding mise activate (${shell_name}) to ${rc_file}..."
    snippet="$(printf '\n# Mise (managed by dotfiles bootstrap)\nif [ -x "$HOME/.local/bin/mise" ]; then\n  eval "$("$HOME/.local/bin/mise" activate %s)"\nelif command -v mise >/dev/null 2>&1; then\n  eval "$(mise activate %s)"\nfi\n[ -f "$HOME/.shell_aliases.sh" ] && . "$HOME/.shell_aliases.sh"\n' "$shell_name" "$shell_name")"
    if grep -q '^return 0$' "$rc_file" 2>/dev/null; then
      tmp_rc="${rc_file}.tmp.$$"
      awk -v block="$snippet" '
        /^return 0$/ && !done { print block; done=1 }
        { print }
      ' "$rc_file" > "$tmp_rc" && mv "$tmp_rc" "$rc_file"
    else
      printf '%s\n' "$snippet" >> "$rc_file"
    fi
  else
    log "Shell activation already present in ${rc_file}."
  fi
}

case "$(basename "${SHELL:-sh}")" in
  zsh)  configure_shell_rc "$HOME/.zshrc" "zsh" ;;
  bash) configure_shell_rc "$HOME/.bashrc" "bash" ;;
  *)    log "Non-bash/zsh shell detected (${SHELL:-unknown}); activate mise manually if needed." ;;
esac

# 6. Install all global tools declared in ~/.config/mise/config.toml
log "Installing global tools from ~/.config/mise/config.toml..."
"$MISE_BIN" install

log "Installed global tool versions:"
"$MISE_BIN" ls --current

# 7. Optional project clone & initialization (accepts owner/project, project, or full URL)
if [ -n "$PROJECT_SPEC" ]; then
  PROJECT_URL="$(resolve_project_url "$PROJECT_SPEC")"
  repo_name="$(basename "$PROJECT_URL" .git)"
  if [ -z "$PROJECT_DIR" ]; then
    PROJECT_DIR="$HOME/code/${repo_name}"
  fi
  if [ -d "$PROJECT_DIR/.git" ]; then
    log "Project already exists at ${PROJECT_DIR}; pulling latest..."
    git -C "$PROJECT_DIR" pull --ff-only || log "WARN: git pull skipped (check local changes)."
  else
    log "Cloning ${PROJECT_URL} into ${PROJECT_DIR}..."
    mkdir -p "$(dirname "$PROJECT_DIR")"
    git clone "$PROJECT_URL" "$PROJECT_DIR"
  fi
  if [ -f "$PROJECT_DIR/mise.toml" ] || [ -f "$PROJECT_DIR/.mise.toml" ]; then
    log "Installing project tools via mise..."
    (cd "$PROJECT_DIR" && "$MISE_BIN" trust -q . 2>/dev/null || true; "$MISE_BIN" install)
  fi
  if [ -f "$PROJECT_DIR/.env.example" ] && [ ! -f "$PROJECT_DIR/.env" ]; then
    log "NOTE: ${PROJECT_DIR}/.env.example found — create ${PROJECT_DIR}/.env with your secrets."
  fi
  if [ -d "$PROJECT_DIR/openspec" ] || [ -d "$PROJECT_DIR/docs/specs" ]; then
    log "Cross-machine spec management detected in ${PROJECT_DIR} — ready for Antigravity!"
  else
    log "Tip: run 'mise run spec-init' inside ${PROJECT_DIR} to enable cross-machine spec management."
  fi
fi

log "Deploy complete! Open a new terminal (or source your shell rc) and launch Antigravity."
