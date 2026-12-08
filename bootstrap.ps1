<#
.SYNOPSIS
  One-command cross-machine deploy for Windows (Native PowerShell).

.EXAMPLE
  irm https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.ps1 | iex

.EXAMPLE
  $env:PROJECT="owner/project"; irm https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.ps1 | iex

.EXAMPLE
  & ([scriptblock]::Create((irm https://raw.githubusercontent.com/sodeon/gemini-sync/master/bootstrap.ps1))) -Project "owner/project"
#>
param(
  [string]$Project = "",
  [string]$ProjectDir = "",
  [string]$RepoUrl = "https://github.com/sodeon/gemini-sync.git",
  [string]$DefaultOwner = "sodeon"
)

$ErrorActionPreference = "Stop"

if (-not $Project -and $env:PROJECT) {
  $Project = $env:PROJECT
}
if (-not $ProjectDir -and $env:PROJECT_DIR) {
  $ProjectDir = $env:PROJECT_DIR
}

function Write-Step($msg) {
  Write-Host "[bootstrap] $msg" -ForegroundColor Cyan
}

function Resolve-ProjectUrl([string]$spec, [string]$owner) {
  if ($spec -match '^(https?://|ssh://|git@)') {
    return $spec
  }
  $clean = $spec -replace '\.git$', ''
  if ($clean -match '/') {
    return "https://github.com/$clean.git"
  }
  return "https://github.com/$owner/$clean.git"
}

function Refresh-Path {
  $machinePath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
  $userPath = [System.Environment]::GetEnvironmentVariable("Path", "User")
  $env:Path = "$userPath;$machinePath"
}

function Ensure-WingetPackage($cmdName, $wingetId) {
  if (-not (Get-Command $cmdName -ErrorAction SilentlyContinue)) {
    Write-Step "Installing $cmdName ($wingetId) via winget..."
    winget install --id $wingetId --exact --accept-package-agreements --accept-source-agreements
    Refresh-Path
  }
}

# 1. Ensure git, mise, and chezmoi
Ensure-WingetPackage "git" "Git.Git"
Ensure-WingetPackage "mise" "jdx.mise"
Ensure-WingetPackage "chezmoi" "twpayne.chezmoi"

# 2. Initialize or update dotfiles via chezmoi
$chezmoiRepo = Join-Path $HOME ".local\share\chezmoi\.git"
if (Test-Path $chezmoiRepo) {
  Write-Step "Updating existing chezmoi dotfiles..."
  chezmoi update --apply
} else {
  Write-Step "Applying dotfiles from $RepoUrl..."
  chezmoi init --apply $RepoUrl
}

# 3. Idempotently configure PowerShell profile for mise
if (-not (Test-Path $PROFILE)) {
  New-Item -ItemType File -Path $PROFILE -Force | Out-Null
}
$profileText = Get-Content -Path $PROFILE -Raw -ErrorAction SilentlyContinue
if (-not $profileText -or ($profileText -notmatch "mise activate pwsh")) {
  Write-Step "Adding mise activation to $PROFILE..."
  Add-Content -Path $PROFILE -Value "`n# Mise (managed by dotfiles bootstrap)`nmise activate pwsh | Out-String | Invoke-Expression"
} else {
  Write-Step "PowerShell profile already activates mise."
}

# 4. Install global tools declared in ~/.config/mise/config.toml
Write-Step "Installing global tools via mise..."
mise install
Write-Step "Installed global tool versions:"
mise ls --current

# 5. Optional project clone & initialization (accepts owner/project, project, or full URL)
if ($Project) {
  $ProjectUrl = Resolve-ProjectUrl $Project $DefaultOwner
  $repoName = ([System.IO.Path]::GetFileName($ProjectUrl)) -replace '\.git$', ''
  if (-not $ProjectDir) {
    $ProjectDir = Join-Path $HOME "code\$repoName"
  }
  if (Test-Path (Join-Path $ProjectDir ".git")) {
    Write-Step "Project already exists at $ProjectDir; pulling latest..."
    git -C $ProjectDir pull --ff-only
  } else {
    Write-Step "Cloning $ProjectUrl into $ProjectDir..."
    $parent = Split-Path -Parent $ProjectDir
    if ($parent) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    git clone $ProjectUrl $ProjectDir
  }
  if ((Test-Path (Join-Path $ProjectDir "mise.toml")) -or (Test-Path (Join-Path $ProjectDir ".mise.toml"))) {
    Write-Step "Installing project tools via mise..."
    Push-Location $ProjectDir
    try {
      mise trust -q . 2>$null
      mise install
    } finally {
      Pop-Location
    }
  }
  if ((Test-Path (Join-Path $ProjectDir ".env.example")) -and (-not (Test-Path (Join-Path $ProjectDir ".env")))) {
    Write-Host "[NOTE] .env.example found — create $ProjectDir\.env with your secrets." -ForegroundColor Yellow
  }
  if ((Test-Path (Join-Path $ProjectDir "openspec")) -or (Test-Path (Join-Path $ProjectDir "docs\specs"))) {
    Write-Step "Cross-machine spec management detected in $ProjectDir — ready for Antigravity!"
  } else {
    Write-Step "Tip: run 'mise run spec-init' inside $ProjectDir to enable cross-machine spec management."
  }
}

Write-Step "Deploy complete! Open a new PowerShell window and launch Antigravity."
