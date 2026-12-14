#!/usr/bin/env python3
"""Bump the MissNix workspace version and its two Cargo.lock records.

Run from the repository root with `python3 scripts/bump_version.py patch`,
`minor`, `major`, or an explicit SemVer value.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import tomllib
from pathlib import Path

SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
LOCK_PACKAGES = {"missnix", "missnix-core"}


def valid_root(path: Path) -> bool:
    return (path / "Cargo.toml").is_file() and (
        path / "crates/missnix-core/Cargo.toml"
    ).is_file()


def find_root(explicit: str | None = None) -> Path:
    if explicit:
        candidate = Path(explicit).expanduser().resolve()
        if valid_root(candidate):
            return candidate
        raise ValueError(f"not a MissNix repository root: {candidate}")

    env_root = os.environ.get("MISSNIX_ROOT")
    candidates = [Path(env_root).expanduser()] if env_root else []
    candidates.extend((Path.cwd(), Path(__file__).resolve().parents[1]))
    for candidate in candidates:
        candidate = candidate.resolve()
        if valid_root(candidate):
            return candidate
    raise ValueError("run this command from a MissNix repository root")


def resolve_target(current: str, requested: str) -> str:
    match = SEMVER.fullmatch(current)
    if not match:
        raise ValueError(f"current workspace version is not supported SemVer: {current}")
    major, minor, patch = map(int, match.groups())

    if requested in {"major", "minor", "patch"}:
        if requested == "major":
            target = f"{major + 1}.0.0"
        elif requested == "minor":
            target = f"{major}.{minor + 1}.0"
        else:
            target = f"{major}.{minor}.{patch + 1}"
    elif SEMVER.fullmatch(requested):
        target = requested
    else:
        raise ValueError(
            f"expected major, minor, patch, or a SemVer version (got {requested!r})"
        )

    target_match = SEMVER.fullmatch(target)
    assert target_match is not None
    current_core = tuple(map(int, match.groups()))
    target_core = tuple(map(int, target_match.groups()))
    if target_core < current_core:
        raise ValueError(f"refusing to downgrade {current} to {target}")
    if target_core == current_core:
        # Allow moving from a prerelease to its final version, but not sideways
        # between prereleases or back from a final release.
        if "-" not in current or "-" in target:
            raise ValueError(f"target {target} does not advance {current}")
    return target


def manifest_version(root: Path, text: str) -> str:
    data = tomllib.loads(text)
    version = data.get("workspace", {}).get("package", {}).get("version")
    if not isinstance(version, str):
        raise ValueError("Cargo.toml must define [workspace.package].version")
    core = tomllib.loads((root / "crates/missnix-core/Cargo.toml").read_text())
    if core.get("package", {}).get("version") != {"workspace": True}:
        raise ValueError("missnix-core must inherit [workspace.package].version")
    return version


def set_workspace_version(text: str, old: str, new: str) -> str:
    lines = text.splitlines(keepends=True)
    section_start = next(
        (i for i, line in enumerate(lines) if line.strip() == "[workspace.package]"),
        None,
    )
    if section_start is None:
        raise ValueError("Cargo.toml is missing [workspace.package]")
    section_end = next(
        (i for i in range(section_start + 1, len(lines)) if lines[i].lstrip().startswith("[")),
        len(lines),
    )
    pattern = re.compile(r'^(\s*version\s*=\s*)"([^"]+)"(\s*(?:#.*)?\n?)$')
    found = []
    for i in range(section_start + 1, section_end):
        match = pattern.match(lines[i])
        if match:
            found.append((i, match))
    if len(found) != 1:
        raise ValueError("expected exactly one version entry in [workspace.package]")
    index, match = found[0]
    if match.group(2) != old:
        raise ValueError(
            f"Cargo.toml version changed while preparing bump: expected {old}, found {match.group(2)}"
        )
    lines[index] = f'{match.group(1)}"{new}"{match.group(3)}'
    return "".join(lines)


def set_lock_versions(text: str, old: str, new: str) -> str:
    data = tomllib.loads(text)
    found = {
        package["name"]: package["version"]
        for package in data.get("package", [])
        if package.get("name") in LOCK_PACKAGES
    }
    if found != {name: old for name in LOCK_PACKAGES}:
        raise ValueError(
            "Cargo.lock workspace entries do not match Cargo.toml: "
            f"expected both packages at {old}, found {found}"
        )

    lines = text.splitlines(keepends=True)
    updated: set[str] = set()
    package_header = re.compile(r'^\[\[package\]\]\s*$')
    name_pattern = re.compile(r'^name\s*=\s*"([^"]+)"\s*$')
    version_pattern = re.compile(r'^(\s*version\s*=\s*)"([^"]+)"(\s*(?:#.*)?\n?)$')

    i = 0
    while i < len(lines):
        if not package_header.match(lines[i].rstrip("\r\n")):
            i += 1
            continue
        end = i + 1
        while end < len(lines) and not package_header.match(lines[end].rstrip("\r\n")):
            end += 1
        name = next(
            (m.group(1) for line in lines[i + 1 : end] if (m := name_pattern.match(line.strip()))),
            None,
        )
        if name in LOCK_PACKAGES:
            version_line = next(
                (j for j in range(i + 1, end) if version_pattern.match(lines[j])),
                None,
            )
            if version_line is None:
                raise ValueError(f"Cargo.lock has no version field for {name}")
            match = version_pattern.match(lines[version_line])
            assert match is not None
            if match.group(2) != old:
                raise ValueError(f"Cargo.lock {name} version is not {old}")
            lines[version_line] = f'{match.group(1)}"{new}"{match.group(3)}'
            updated.add(name)
        i = end

    if updated != LOCK_PACKAGES:
        raise ValueError(f"expected to update {sorted(LOCK_PACKAGES)}, found {sorted(updated)}")
    return "".join(lines)


def bump(root: Path, requested: str, dry_run: bool = False) -> tuple[str, str]:
    cargo_toml = root / "Cargo.toml"
    cargo_lock = root / "Cargo.lock"
    manifest_text = cargo_toml.read_text()
    lock_text = cargo_lock.read_text()
    current = manifest_version(root, manifest_text)
    target = resolve_target(current, requested)
    updated_manifest = set_workspace_version(manifest_text, current, target)
    updated_lock = set_lock_versions(lock_text, current, target)

    if not dry_run:
        cargo_toml.write_text(updated_manifest)
        cargo_lock.write_text(updated_lock)
    return current, target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "version",
        help="major, minor, patch, or an explicit SemVer value",
    )
    parser.add_argument("--dry-run", action="store_true", help="show the bump without writing files")
    parser.add_argument("--root", help="repository root (defaults to the current checkout)")
    args = parser.parse_args()

    try:
        root = find_root(args.root)
        current, target = bump(root, args.version, args.dry_run)
    except (OSError, ValueError, tomllib.TOMLDecodeError) as exc:
        print(f"bump-version: error: {exc}", file=sys.stderr)
        return 2

    action = "Would update" if args.dry_run else "Updated"
    print(f"{action} MissNix {current} → {target}")
    print("  Cargo.toml workspace version")
    print("  Cargo.lock entries: missnix, missnix-core")
    if not args.dry_run:
        print("Next: cargo check --workspace --locked, then run the project checks before release.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
