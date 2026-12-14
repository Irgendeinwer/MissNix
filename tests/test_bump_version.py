from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from bump_version import bump, resolve_target  # noqa: E402


class VersionResolutionTests(unittest.TestCase):
    def test_semver_component_bumps(self) -> None:
        self.assertEqual(resolve_target("1.3.0", "patch"), "1.3.1")
        self.assertEqual(resolve_target("1.3.0", "minor"), "1.4.0")
        self.assertEqual(resolve_target("1.3.0", "major"), "2.0.0")
        self.assertEqual(resolve_target("1.3.0", "1.3.7"), "1.3.7")

    def test_invalid_or_unchanged_target_is_rejected(self) -> None:
        for requested in ("1.3", "v1.3.1", "1.03.1", "same"):
            with self.subTest(requested=requested), self.assertRaises(ValueError):
                resolve_target("1.3.0", requested)
        with self.assertRaises(ValueError):
            resolve_target("1.3.0", "1.3.0")
        with self.assertRaisesRegex(ValueError, "downgrade"):
            resolve_target("1.3.0", "1.2.9")
        self.assertEqual(resolve_target("1.3.1-rc.1", "1.3.1"), "1.3.1")


class VersionFileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "crates/missnix-core").mkdir(parents=True)
        (self.root / "Cargo.toml").write_text(
            '[workspace]\nmembers = [".", "crates/missnix-core"]\n\n'
            '[workspace.package]\nversion = "1.3.0"\nedition = "2024"\n'
        )
        (self.root / "crates/missnix-core/Cargo.toml").write_text(
            '[package]\nname = "missnix-core"\nversion.workspace = true\n'
        )
        (self.root / "Cargo.lock").write_text(
            'version = 4\n\n'
            '[[package]]\nname = "missnix"\nversion = "1.3.0"\n\n'
            '[[package]]\nname = "missnix-core"\nversion = "1.3.0"\n\n'
            '[[package]]\nname = "serde"\nversion = "1.0.0"\n'
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_bumps_workspace_and_only_its_lock_entries(self) -> None:
        old, new = bump(self.root, "patch")
        self.assertEqual((old, new), ("1.3.0", "1.3.1"))
        cargo = (self.root / "Cargo.toml").read_text()
        lock = (self.root / "Cargo.lock").read_text()
        self.assertIn('version = "1.3.1"', cargo)
        self.assertEqual(lock.count('version = "1.3.1"'), 2)
        self.assertIn('name = "serde"\nversion = "1.0.0"', lock)

    def test_dry_run_does_not_write_files(self) -> None:
        before = {
            path.name: path.read_text()
            for path in (self.root / "Cargo.toml", self.root / "Cargo.lock")
        }
        bump(self.root, "1.3.1", dry_run=True)
        self.assertEqual(before["Cargo.toml"], (self.root / "Cargo.toml").read_text())
        self.assertEqual(before["Cargo.lock"], (self.root / "Cargo.lock").read_text())

    def test_refuses_a_lockfile_out_of_sync_with_manifest(self) -> None:
        lock = self.root / "Cargo.lock"
        lock.write_text(lock.read_text().replace('version = "1.3.0"', 'version = "1.2.9"', 1))
        with self.assertRaisesRegex(ValueError, "Cargo.lock workspace entries"):
            bump(self.root, "patch")
        self.assertIn('version = "1.3.0"', (self.root / "Cargo.toml").read_text())


if __name__ == "__main__":
    unittest.main()
