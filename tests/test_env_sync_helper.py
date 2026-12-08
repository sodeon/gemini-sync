#!/usr/bin/env python3
"""Automated unit tests for ~/.gemini/config/skills/env-sync/scripts/env_sync_helper.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HELPER_DIR = Path.home() / ".gemini" / "config" / "skills" / "env-sync" / "scripts"
sys.path.insert(0, str(HELPER_DIR))

import env_sync_helper as helper  # noqa: E402


class EnvSyncHelperTests(unittest.TestCase):
    def test_classify_bump_and_diff_versions(self) -> None:
        before = {
            "chezmoi_head": "abc1234",
            "tools": {
                "mise": "2026.12.5",
                "chezmoi": "2.74.2",
                "node": "22.23.5",
                "npm:@fission-ai/openspec": "2.3.0",
            },
        }
        after = {
            "chezmoi_head": "def5678",
            "tools": {
                "mise": "2026.12.6",
                "chezmoi": "2.75.0",
                "node": "22.23.5",
                "npm:@fission-ai/openspec": "3.0.0",
                "gh": "2.106.1",
            },
        }
        diff = helper.compute_version_diff(before, after)
        by_tool = {item["tool"]: item for item in diff["upgraded"]}

        self.assertEqual(by_tool["mise"]["bump"], "patch")
        self.assertEqual(by_tool["mise"]["rollback_command"], "mise self-update 2026.12.5")
        self.assertEqual(by_tool["chezmoi"]["bump"], "minor")
        self.assertEqual(by_tool["chezmoi"]["rollback_command"], "mise use -g chezmoi@2.74.2")
        self.assertEqual(by_tool["npm:@fission-ai/openspec"]["bump"], "major")
        self.assertEqual(
            by_tool["npm:@fission-ai/openspec"]["rollback_command"],
            "mise use -g npm:@fission-ai/openspec@2.3.0",
        )
        self.assertEqual(diff["added"], [{"tool": "gh", "version": "2.106.1"}])
        self.assertEqual(diff["unchanged"], ["node"])

    def test_check_outdated_flags_major_bump(self) -> None:
        mock_outdated = {
            "chezmoi": {"requested": "latest", "current": "2.74.2", "latest": "2.75.0"},
            "npm:@fission-ai/openspec": {
                "requested": "latest",
                "current": "2.3.0",
                "latest": "3.0.0",
            },
        }
        res = helper.inspect_outdated_payload(mock_outdated)
        self.assertTrue(res["requires_confirmation"])
        self.assertEqual(res["major_bump_count"], 1)
        self.assertEqual(res["major_bumps"][0]["tool"], "npm:@fission-ai/openspec")

    def test_filter_releases_in_range(self) -> None:
        releases = [
            {"tag_name": "v2.3.0", "body": "old", "html_url": "https://example.com/2.3.0"},
            {"tag_name": "v2.4.0", "body": "new feature", "html_url": "https://example.com/2.4.0"},
            {"tag_name": "v3.0.0", "body": "BREAKING: flag renamed", "html_url": "https://example.com/3.0.0"},
            {"tag_name": "v3.1.0", "body": "future", "html_url": "https://example.com/3.1.0"},
        ]
        matched = helper.filter_releases_in_range(releases, "2.3.0", "3.0.0")
        self.assertEqual([r["tag"] for r in matched], ["v2.4.0", "v3.0.0"])

    def test_scan_secrets_catches_forbidden_paths_and_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env.example").write_text("API_KEY=\n", encoding="utf-8")
            self.assertEqual(helper.scan_directory_for_secrets(root), [])

            (root / ".env").write_text("API_KEY=123\n", encoding="utf-8")
            (root / "dot_gemini" / "config").mkdir(parents=True)
            (root / "dot_gemini" / "config" / "config.json").write_text("{}\n", encoding="utf-8")
            fake_token = "ghp_" + "A" * 36
            (root / "notes.md").write_text(f"token={fake_token}\n", encoding="utf-8")

            findings = helper.scan_directory_for_secrets(root)
            paths = {f["path"] for f in findings}
            self.assertIn(".env", paths)
            self.assertIn("dot_gemini/config/config.json", paths)
            self.assertIn("notes.md", paths)

    def test_write_report_persists_lf_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp) / "state"
            src = Path(tmp) / "in.md"
            src.write_bytes(b"# Update Report\r\n- OK\r\n")
            rc = helper.main(
                [
                    "write-report",
                    "--input",
                    str(src),
                    "--state-dir",
                    str(state_dir),
                    "--date",
                    "2026-12-08",
                ]
            )
            self.assertEqual(rc, 0)
            out = state_dir / "update-report-2026-12-08.md"
            self.assertTrue(out.is_file())
            self.assertNotIn(b"\r\n", out.read_bytes())

    def test_scan_secrets_passes_on_real_chezmoi_repo(self) -> None:
        chezmoi_dir = Path.home() / ".local" / "share" / "chezmoi"
        if chezmoi_dir.is_dir():
            findings = helper.scan_directory_for_secrets(chezmoi_dir)
            self.assertEqual(findings, [], f"Unexpected secret findings: {json.dumps(findings)}")

    def test_bootstrap_sh_resolves_project_shorthand(self) -> None:
        bootstrap_sh = Path.home() / ".local" / "share" / "chezmoi" / "bootstrap.sh"
        script = (
            f'DEFAULT_OWNER=sodeon\n'
            f'eval "$(awk \'/^resolve_project_url\\(\\)/,/^\\}}/\' "{bootstrap_sh}")"\n'
            'printf "%s\\n%s\\n%s\\n" '
            '"$(resolve_project_url owner/project)" '
            '"$(resolve_project_url my-app)" '
            '"$(resolve_project_url https://github.com/a/b.git)"\n'
        )
        res = helper.run_cmd(["sh", "-c", script])
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(
            res.stdout.strip().splitlines(),
            [
                "https://github.com/owner/project.git",
                "https://github.com/sodeon/my-app.git",
                "https://github.com/a/b.git",
            ],
        )


if __name__ == "__main__":
    unittest.main()
