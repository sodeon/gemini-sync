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

# Cross-machine dev environment shortcuts (tool-agnostic)
alias env-doctor='mise doctor'
alias spec-init='mise run spec-init'
alias spec-update='mise run spec-update'
