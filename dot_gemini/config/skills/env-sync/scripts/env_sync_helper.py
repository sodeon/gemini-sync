#!/usr/bin/env python3
"""Cross-platform helper for the `env-sync` Antigravity global skill.

Python 3 stdlib only — works identically on macOS, Linux, and Windows (Native).

Subcommands:
  snapshot        Record current versions of mise, global tools, and chezmoi HEAD.
  check-outdated  Inspect `mise outdated --json` and flag major version bumps.
  diff-versions   Diff two snapshots, classify bumps, and emit rollback commands.
  fetch-releases  Fetch official GitHub Release notes between two versions.
  scan-secrets    Scan dotfiles repo for forbidden files, tokens, or private keys.
  write-report    Save Markdown upgrade report to ~/.local/state/agy-env/.
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


TOOL_REPOS: dict[str, str] = {
    "mise": "jdx/mise",
    "chezmoi": "twpayne/chezmoi",
    "aqua:twpayne/chezmoi": "twpayne/chezmoi",
    "gh": "cli/cli",
    "aqua:cli/cli": "cli/cli",
    "node": "nodejs/node",
    "core:node": "nodejs/node",
    "openspec": "Fission-AI/OpenSpec",
    "npm:@fission-ai/openspec": "Fission-AI/OpenSpec",
}

FORBIDDEN_PATH_PATTERNS = (
    re.compile(r"(^|/)\.env(\..+)?$"),
    re.compile(r"(^|/)(dot_)?gemini/config/config\.json$"),
    re.compile(r"(^|/)(dot_)?gemini/antigravity/brain(/|$)"),
    re.compile(r"\.(pem|key|p12|pfx)$", re.IGNORECASE),
    re.compile(r"(^|/)id_(rsa|ed25519|ecdsa)$"),
)

ALLOWED_PATH_EXCEPTIONS = (
    re.compile(r"(^|/)\.env\.(example|sample|template)$"),
)

SECRET_CONTENT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("GitHub classic token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("AWS access key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("OpenAI/Anthropic-style secret key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("Private key PEM block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
]


def find_mise_bin() -> str | None:
    found = shutil.which("mise")
    if found:
        return found
    for candidate in (
        Path.home() / ".local" / "bin" / "mise",
        Path.home() / ".local" / "bin" / "mise.exe",
    ):
        if candidate.is_file():
            return str(candidate)
    return None


def run_cmd(cmd: list[str], cwd: Path | None = None, timeout: int = 20) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def parse_semver(ver: str) -> tuple[int, ...] | None:
    cleaned = ver.strip().lstrip("vV")
    match = re.match(r"^(\d+)(?:\.(\d+))?(?:\.(\d+))?", cleaned)
    if not match:
        return None
    parts = [int(p) for p in match.groups() if p is not None]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def classify_bump(before: str, after: str) -> str:
    if before == after:
        return "unchanged"
    v1 = parse_semver(before)
    v2 = parse_semver(after)
    if not v1 or not v2:
        return "changed"
    if v2[0] > v1[0]:
        return "major"
    if v2[0] < v1[0]:
        return "downgrade"
    if v2[1] > v1[1]:
        return "minor"
    if v2[2] > v1[2]:
        return "patch"
    return "changed"


def normalize_tool_name(name: str) -> str:
    if name == "aqua:twpayne/chezmoi":
        return "chezmoi"
    if name == "aqua:cli/cli":
        return "gh"
    if name == "core:node":
        return "node"
    return name


# ---------------------------------------------------------------------------
# Subcommand: snapshot
# ---------------------------------------------------------------------------
def collect_snapshot() -> dict[str, Any]:
    mise_bin = find_mise_bin()
    tools: dict[str, str] = {}

    if mise_bin:
        ver_res = run_cmd([mise_bin, "--version"])
        m = re.search(r"(\d+\.\d+\.\d+)", ver_res.stdout)
        if m:
            tools["mise"] = m.group(1)

        ls_res = run_cmd([mise_bin, "ls", "--current", "--json"])
        if ls_res.returncode == 0 and ls_res.stdout.strip():
            try:
                ls_data = json.loads(ls_res.stdout)
                if isinstance(ls_data, dict):
                    for raw_name, entries in ls_data.items():
                        if isinstance(entries, list) and entries:
                            active = next(
                                (e for e in entries if isinstance(e, dict) and e.get("active")),
                                entries[0],
                            )
                            if isinstance(active, dict) and active.get("version"):
                                tools[normalize_tool_name(raw_name)] = str(active["version"])
            except json.JSONDecodeError:
                pass

    chezmoi_dir = Path.home() / ".local" / "share" / "chezmoi"
    chezmoi_head = None
    if (chezmoi_dir / ".git").exists():
        head_res = run_cmd(["git", "rev-parse", "--short", "HEAD"], cwd=chezmoi_dir)
        if head_res.returncode == 0:
            chezmoi_head = head_res.stdout.strip()

    return {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "platform": {
            "system": platform.system(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "chezmoi_head": chezmoi_head,
        "tools": dict(sorted(tools.items())),
    }


def cmd_snapshot(args: argparse.Namespace) -> int:
    snap = collect_snapshot()
    rendered = json.dumps(snap, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        out_path = Path(args.out).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8", newline="\n")
        print(f"[snapshot] Saved to {out_path} ({len(snap['tools'])} tools)")
    else:
        sys.stdout.write(rendered)
    return 0


# ---------------------------------------------------------------------------
# Subcommand: check-outdated
# ---------------------------------------------------------------------------
def inspect_outdated_payload(payload: dict[str, Any]) -> dict[str, Any]:
    outdated: list[dict[str, Any]] = []
    major_bumps: list[dict[str, Any]] = []

    for raw_name, info in sorted(payload.items()):
        if not isinstance(info, dict):
            continue
        name = normalize_tool_name(raw_name)
        current = str(info.get("current") or "")
        latest = str(info.get("latest") or "")
        requested = str(info.get("requested") or "")
        if not current or not latest or current == latest:
            continue
        bump = classify_bump(current, latest)
        entry = {
            "tool": name,
            "requested": requested,
            "current": current,
            "latest": latest,
            "bump": bump,
            "repo": TOOL_REPOS.get(name) or TOOL_REPOS.get(raw_name),
        }
        outdated.append(entry)
        if bump == "major":
            major_bumps.append(entry)

    return {
        "outdated_count": len(outdated),
        "major_bump_count": len(major_bumps),
        "requires_confirmation": len(major_bumps) > 0,
        "major_bumps": major_bumps,
        "outdated": outdated,
    }


def cmd_check_outdated(args: argparse.Namespace) -> int:
    if args.input:
        payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    else:
        mise_bin = find_mise_bin()
        if not mise_bin:
            print(json.dumps({"error": "mise not found on PATH"}, indent=2))
            return 1
        res = run_cmd([mise_bin, "outdated", "--json"], timeout=30)
        if res.returncode != 0:
            print(
                json.dumps(
                    {"error": res.stderr.strip() or res.stdout.strip() or "mise outdated failed"},
                    indent=2,
                )
            )
            return 1
        payload = json.loads(res.stdout) if res.stdout.strip() else {}

    result = inspect_outdated_payload(payload if isinstance(payload, dict) else {})
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# Subcommand: diff-versions
# ---------------------------------------------------------------------------
def compute_version_diff(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    b_tools: dict[str, str] = before.get("tools", {})
    a_tools: dict[str, str] = after.get("tools", {})

    upgraded: list[dict[str, Any]] = []
    added: list[dict[str, str]] = []
    removed: list[dict[str, str]] = []
    unchanged: list[str] = []

    for name in sorted(set(b_tools) | set(a_tools)):
        old_v = b_tools.get(name)
        new_v = a_tools.get(name)
        if old_v is None and new_v is not None:
            added.append({"tool": name, "version": new_v})
        elif new_v is None and old_v is not None:
            removed.append({"tool": name, "version": old_v})
        elif old_v == new_v:
            unchanged.append(name)
        elif old_v is not None and new_v is not None:
            bump = classify_bump(old_v, new_v)
            rollback_cmd = (
                f"mise self-update {old_v}"
                if name == "mise"
                else f"mise use -g {name}@{old_v}"
            )
            upgraded.append(
                {
                    "tool": name,
                    "before": old_v,
                    "after": new_v,
                    "bump": bump,
                    "repo": TOOL_REPOS.get(name),
                    "rollback_command": rollback_cmd,
                }
            )

    return {
        "chezmoi_head_before": before.get("chezmoi_head"),
        "chezmoi_head_after": after.get("chezmoi_head"),
        "upgraded": upgraded,
        "added": added,
        "removed": removed,
        "unchanged": unchanged,
    }


def cmd_diff_versions(args: argparse.Namespace) -> int:
    before = json.loads(Path(args.before).read_text(encoding="utf-8"))
    after = json.loads(Path(args.after).read_text(encoding="utf-8"))
    diff = compute_version_diff(before, after)
    print(json.dumps(diff, indent=2, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# Subcommand: fetch-releases
# ---------------------------------------------------------------------------
def fetch_github_releases(repo: str, limit: int = 30) -> list[dict[str, Any]]:
    # Prefer authenticated `gh api` when available to avoid strict 60 req/hr rate limits.
    mise_bin = find_mise_bin()
    gh_cmd = [mise_bin, "exec", "--", "gh", "api", f"repos/{repo}/releases?per_page={limit}"] if mise_bin else (
        ["gh", "api", f"repos/{repo}/releases?per_page={limit}"] if shutil.which("gh") else None
    )
    if gh_cmd:
        res = run_cmd(gh_cmd, timeout=20)
        if res.returncode == 0 and res.stdout.strip():
            data = json.loads(res.stdout)
            if isinstance(data, list):
                return data

    url = f"https://api.github.com/repos/{repo}/releases?per_page={limit}"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "antigravity-env-sync",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data if isinstance(data, list) else []


def filter_releases_in_range(
    releases: list[dict[str, Any]],
    from_ver: str,
    to_ver: str,
    max_body_chars: int = 3000,
) -> list[dict[str, Any]]:
    v_from = parse_semver(from_ver)
    v_to = parse_semver(to_ver)
    matched: list[dict[str, Any]] = []

    for rel in releases:
        tag = str(rel.get("tag_name") or "")
        v_tag = parse_semver(tag)
        if not v_tag:
            continue
        if v_from and v_tag <= v_from:
            continue
        if v_to and v_tag > v_to:
            continue
        body = str(rel.get("body") or "").strip()
        if len(body) > max_body_chars:
            body = body[:max_body_chars].rstrip() + "\n... (truncated)"
        matched.append(
            {
                "tag": tag,
                "published_at": rel.get("published_at"),
                "url": rel.get("html_url"),
                "body": body,
            }
        )
    return matched


def cmd_fetch_releases(args: argparse.Namespace) -> int:
    repo = args.repo or TOOL_REPOS.get(args.tool) or TOOL_REPOS.get(normalize_tool_name(args.tool))
    if not repo:
        print(
            json.dumps(
                {
                    "tool": args.tool,
                    "repo": None,
                    "error": "No GitHub repository mapping known; use --repo owner/name or search_web.",
                    "releases": [],
                },
                indent=2,
            )
        )
        return 0

    try:
        raw_releases = fetch_github_releases(repo, limit=args.limit)
        matched = filter_releases_in_range(raw_releases, args.from_ver, args.to_ver)
        out = {
            "tool": args.tool,
            "repo": repo,
            "from": args.from_ver,
            "to": args.to_ver,
            "releases_url": f"https://github.com/{repo}/releases",
            "matched_count": len(matched),
            "releases": matched,
        }
    except (urllib.error.URLError, TimeoutError, Exception) as exc:
        out = {
            "tool": args.tool,
            "repo": repo,
            "from": args.from_ver,
            "to": args.to_ver,
            "releases_url": f"https://github.com/{repo}/releases",
            "error": f"Could not fetch GitHub releases automatically ({exc}); use search_web fallback.",
            "releases": [],
        }

    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# Subcommand: scan-secrets
# ---------------------------------------------------------------------------
def is_forbidden_path(rel_posix: str) -> bool:
    for exc in ALLOWED_PATH_EXCEPTIONS:
        if exc.search(rel_posix):
            return False
    return any(pat.search(rel_posix) for pat in FORBIDDEN_PATH_PATTERNS)


def scan_directory_for_secrets(root: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if rel == ".git" or rel.startswith(".git/"):
            continue
        if path.is_dir():
            continue
        if is_forbidden_path(rel):
            findings.append({"path": rel, "line": 0, "reason": "Forbidden secret/machine-local file path"})
            continue

        # Skip self-definition of regex patterns in env_sync_helper.py & unit tests
        if path.name in ("env_sync_helper.py", "test_env_sync_helper.py"):
            continue

        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        for lineno, line in enumerate(text.splitlines(), start=1):
            for label, pattern in SECRET_CONTENT_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        {
                            "path": rel,
                            "line": lineno,
                            "reason": f"Matched secret pattern: {label}",
                        }
                    )
    return findings


def cmd_scan_secrets(args: argparse.Namespace) -> int:
    root = args.target.expanduser().resolve()
    if not root.is_dir():
        print(f"[scan-secrets] ERROR: directory not found: {root}", file=sys.stderr)
        return 1
    findings = scan_directory_for_secrets(root)
    result = {
        "ok": len(findings) == 0,
        "target": str(root),
        "findings_count": len(findings),
        "findings": findings,
    }
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        if findings:
            print(f"[scan-secrets] FAIL: {len(findings)} potential secret/forbidden items found:")
            for item in findings:
                loc = f"{item['path']}:{item['line']}" if item["line"] else item["path"]
                print(f"  - {loc} — {item['reason']}")
        else:
            print(f"[scan-secrets] PASS: no forbidden files or secret tokens detected in {root}")
    return 0 if result["ok"] else 1


# ---------------------------------------------------------------------------
# Subcommand: write-report
# ---------------------------------------------------------------------------
def cmd_write_report(args: argparse.Namespace) -> int:
    state_dir = args.state_dir.expanduser().resolve()
    state_dir.mkdir(parents=True, exist_ok=True)
    report_date = args.date or date.today().isoformat()
    report_path = state_dir / f"update-report-{report_date}.md"

    if args.input == "-":
        content = sys.stdin.read()
    else:
        content = Path(args.input).read_text(encoding="utf-8")

    normalized = content.replace("\r\n", "\n")
    if not normalized.endswith("\n"):
        normalized += "\n"
    report_path.write_text(normalized, encoding="utf-8", newline="\n")
    print(str(report_path))
    return 0


# ---------------------------------------------------------------------------
# CLI Parser
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="env_sync_helper.py",
        description="Deterministic cross-platform helper for the env-sync Antigravity skill.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_snap = sub.add_parser("snapshot", help="Capture current tool versions and chezmoi HEAD.")
    p_snap.add_argument("--out", help="Optional output file path.")
    p_snap.set_defaults(func=cmd_snapshot)

    p_out = sub.add_parser("check-outdated", help="Inspect `mise outdated --json` for major bumps.")
    p_out.add_argument("--input", help="Optional JSON file (for testing) instead of running mise.")
    p_out.set_defaults(func=cmd_check_outdated)

    p_diff = sub.add_parser("diff-versions", help="Diff before/after snapshots and emit rollback cmds.")
    p_diff.add_argument("--before", required=True, help="Before snapshot JSON path.")
    p_diff.add_argument("--after", required=True, help="After snapshot JSON path.")
    p_diff.set_defaults(func=cmd_diff_versions)

    p_rel = sub.add_parser("fetch-releases", help="Fetch official GitHub Releases between two versions.")
    p_rel.add_argument("--tool", required=True, help="Tool name (e.g., mise, chezmoi, gh, openspec, node).")
    p_rel.add_argument("--from", dest="from_ver", required=True, help="Previous version.")
    p_rel.add_argument("--to", dest="to_ver", required=True, help="New version.")
    p_rel.add_argument("--repo", help="Optional explicit GitHub owner/repo override.")
    p_rel.add_argument("--limit", type=int, default=30, help="Max releases to inspect.")
    p_rel.set_defaults(func=cmd_fetch_releases)

    p_scan = sub.add_parser("scan-secrets", help="Scan directory for forbidden files or leaked tokens.")
    p_scan.add_argument("target", type=Path, help="Directory to scan (e.g., ~/.local/share/chezmoi).")
    p_scan.add_argument("--json", action="store_true", help="Print JSON output.")
    p_scan.set_defaults(func=cmd_scan_secrets)

    p_rep = sub.add_parser("write-report", help="Persist upgrade report Markdown to state directory.")
    p_rep.add_argument("--input", default="-", help="Input Markdown file path or '-' for stdin.")
    p_rep.add_argument(
        "--state-dir",
        type=Path,
        default=Path.home() / ".local" / "state" / "agy-env",
        help="Target directory for upgrade reports.",
    )
    p_rep.add_argument("--date", help="Report date YYYY-MM-DD (defaults to today).")
    p_rep.set_defaults(func=cmd_write_report)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
