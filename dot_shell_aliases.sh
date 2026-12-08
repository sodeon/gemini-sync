# Portable cross-platform shell aliases (bash / zsh on macOS & Linux)
# Sanitized for public dotfiles repository — keep machine-local aliases in ~/.bash_aliases.local

# Core shortcuts
alias g='git'
alias lr='ls -rtla'
alias t='touch'
alias v='vim'
alias d='diff'
alias d.='vimdiff'
alias jo='jobs'
alias rgf='rg --fixed-strings'

# Output helpers
body() {
  IFS= read -r header
  printf '%s\n' "$header"
  "$@"
}
alias escape-space='sed '\''s/ /\\ /g'\'''

# Cross-machine dev environment shortcuts (Route B: mise + chezmoi + OpenSpec)
alias env-doctor='mise doctor'
alias ospec='openspec'
