"""Regression tests for the read-only Hestia cache audit."""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "hestia_gc.sh"


class HestiaAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.gc_args = self.root / "gc-args"
        self.hestia = self.root / "hestia"
        self.hestia.write_text(
            '#!/bin/sh\nprintf "%s\\n" "$@" > "$GC_ARGS"\nexit "${FAKE_EXIT:-0}"\n'
        )
        self.hestia.chmod(0o755)

    def run_audit(self, **variables):
        env = (
            os.environ
            | {
                "GITHUB_DEFAULT_BRANCH": "main",
                "GITHUB_REF": "refs/heads/main",
                "HESTIA_BIN": str(self.hestia),
                "GC_ARGS": str(self.gc_args),
                "HESTIA_GC_DRY_RUN": "false",
                "FAKE_EXIT": "0",
            }
            | variables
        )
        return subprocess.run(
            ["bash", str(SCRIPT)], check=False, env=env, text=True, capture_output=True
        )

    def test_only_runs_a_dry_run_even_if_old_override_is_false(self):
        result = self.run_audit()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.gc_args.read_text().splitlines(), ["gc", "--dry-run"])

    def test_uses_the_configured_default_branch(self):
        result = self.run_audit(
            GITHUB_DEFAULT_BRANCH="production/stable",
            GITHUB_REF="refs/heads/production/stable",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.gc_args.read_text().splitlines(), ["gc", "--dry-run"])

    def test_refuses_to_run_on_a_non_default_branch(self):
        result = self.run_audit(GITHUB_REF="refs/heads/feature")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("default branch", result.stdout)
        self.assertFalse(self.gc_args.exists())

    def test_propagates_audit_failures(self):
        result = self.run_audit(FAKE_EXIT="42")
        self.assertEqual(result.returncode, 42)
        self.assertEqual(self.gc_args.read_text().splitlines(), ["gc", "--dry-run"])


class HestiaWorkflowTests(unittest.TestCase):
    def test_action_and_binary_versions_match_in_both_workflows(self):
        versions = []
        for name in ("ci.yml", "nix-cache-audit.yml"):
            workflow = (ROOT / ".github" / "workflows" / name).read_text()
            match = re.search(
                r"uses:\s*Mic92/hestia@(\S+)\s+with:\s*version:\s*(\S+)", workflow
            )
            self.assertIsNotNone(
                match, f"Missing pinned Hestia action and version in {name}"
            )
            self.assertEqual(
                match[1], match[2], f"Hestia action and binary differ in {name}"
            )
            versions.append(match[1])
        self.assertEqual(versions[0], versions[1])

    def test_non_default_branches_are_read_only(self):
        workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
        self.assertIn(
            "read-only: ${{ github.ref != format('refs/heads/{0}', "
            "github.event.repository.default_branch) }}",
            workflow,
        )

    def test_audit_is_manual_and_read_only(self):
        workflow = (ROOT / ".github" / "workflows" / "nix-cache-audit.yml").read_text()
        triggers = workflow.split("\non:\n", 1)[1].split("\npermissions:\n", 1)[0]
        self.assertEqual(triggers.strip(), "workflow_dispatch:")
        self.assertNotIn("actions: write", workflow)
        self.assertIn("actions: read", workflow)
        self.assertIn("read-only: true", workflow)
        self.assertIn("run: bash scripts/hestia_gc.sh", workflow)
        self.assertIn(
            "if: ${{ github.ref == format('refs/heads/{0}', "
            "github.event.repository.default_branch) }}",
            workflow,
        )


if __name__ == "__main__":
    unittest.main()
