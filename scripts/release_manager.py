#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")

JSON_VERSION_FILES = [
    ROOT / "package.json",
    ROOT / "apps" / "admin-web" / "package.json",
    ROOT / "packages" / "api-client" / "package.json",
    ROOT / "packages" / "ui-kit" / "package.json",
]

PYPROJECT_FILES = [
    ROOT / "apps" / "control-api" / "pyproject.toml",
    ROOT / "apps" / "node-agent" / "pyproject.toml",
]

LOCAL_PACKAGE_KEYS = {"@xg-one/api-client", "@xg-one/ui-kit"}


def validate_version(version: str) -> None:
    if not VERSION_PATTERN.match(version):
        raise SystemExit(f"Invalid version '{version}'. Use semver like 0.2.0 or 1.0.0-rc.1.")


def run_command(command: list[str], cwd: Path = ROOT) -> None:
    print(f"[release] $ {' '.join(command)}")
    subprocess.run(command, cwd=str(cwd), check=True)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.write_text(f"{json.dumps(payload, indent=2)}\n", encoding="utf-8")


def bump_json_versions(version: str) -> list[Path]:
    changed: list[Path] = []
    for path in JSON_VERSION_FILES:
        payload = load_json(path)
        if payload.get("version") != version:
            payload["version"] = version
            changed.append(path)

        dependencies = payload.get("dependencies")
        if isinstance(dependencies, dict):
            for key in LOCAL_PACKAGE_KEYS:
                if key in dependencies and dependencies[key] != version:
                    dependencies[key] = version
                    if path not in changed:
                        changed.append(path)

        write_json(path, payload)
    return changed


def bump_pyproject_versions(version: str) -> list[Path]:
    changed: list[Path] = []
    for path in PYPROJECT_FILES:
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines(keepends=True)
        in_project = False
        replaced = False

        for index, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                in_project = stripped == "[project]"
                continue
            if in_project and stripped.startswith("version = "):
                lines[index] = re.sub(r'version\s*=\s*".*?"', f'version = "{version}"', line)
                replaced = True
                break

        if not replaced:
            raise SystemExit(f"Could not find [project] version entry in {path}")

        new_text = "".join(lines)
        if new_text != text:
            path.write_text(new_text, encoding="utf-8")
            changed.append(path)
    return changed


def ensure_changelog() -> Path:
    changelog = ROOT / "CHANGELOG.md"
    if changelog.exists():
        return changelog

    changelog.write_text(
        "\n".join(
            [
                "# Changelog",
                "",
                "All notable changes to this project will be documented in this file.",
                "",
                "## [Unreleased]",
                "",
                "## [0.1.0] - 2026-02-05",
                "### Added",
                "- Initial XG-One MVP (control API, node agent, admin web, docker compose).",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return changelog


def prepend_release_heading(version: str) -> None:
    changelog = ensure_changelog()
    text = changelog.read_text(encoding="utf-8")
    heading = f"## [{version}] - {date.today().isoformat()}"
    if heading in text:
        return

    unreleased = "## [Unreleased]"
    if unreleased not in text:
        text = f"{text.rstrip()}\n\n{unreleased}\n\n"

    replacement = "\n".join(
        [
            unreleased,
            "",
            heading,
            "### Added",
            "- TODO: summarize release additions.",
            "",
            "### Changed",
            "- TODO: summarize behavior changes.",
            "",
            "### Fixed",
            "- TODO: summarize bug fixes.",
        ]
    )
    text = text.replace(unreleased, replacement, 1)
    changelog.write_text(f"{text.rstrip()}\n", encoding="utf-8")


def create_release_notes(version: str, force: bool = False) -> Path:
    releases_dir = ROOT / "docs" / "releases"
    releases_dir.mkdir(parents=True, exist_ok=True)
    notes_path = releases_dir / f"v{version}.md"

    if notes_path.exists() and not force:
        return notes_path

    notes_path.write_text(
        "\n".join(
            [
                f"# XG-One v{version} Release Notes",
                "",
                f"Release date: {date.today().isoformat()}",
                "",
                "## Highlights",
                "- TODO",
                "",
                "## Backend",
                "- TODO",
                "",
                "## Frontend",
                "- TODO",
                "",
                "## Deployment/Operations",
                "- TODO",
                "",
                "## Upgrade notes",
                "- TODO",
                "",
                "## Validation evidence",
                "- `npm run check:license`",
                "- `npm run check:compose`",
                "- `pytest -q` (`apps/control-api`)",
                "- `pytest -q` (`apps/node-agent`)",
                "- `npm run lint:web`",
                "- `npm run test:web`",
                "- `npm run build:web`",
                "- `npm run test:e2e`",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return notes_path


def command_check(_: argparse.Namespace) -> int:
    run_command(["npm", "run", "check:license"])
    run_command(["npm", "run", "check:compose"])
    run_command(["pytest", "-q"], cwd=ROOT / "apps" / "control-api")
    run_command(["pytest", "-q"], cwd=ROOT / "apps" / "node-agent")
    run_command(["npm", "run", "lint:web"])
    run_command(["npm", "run", "test:web"])
    run_command(["npm", "run", "build:web"])
    run_command(["npm", "run", "test:e2e"])
    print("[release] release checks completed.")
    return 0


def command_bump(args: argparse.Namespace) -> int:
    validate_version(args.version)
    changed = bump_json_versions(args.version) + bump_pyproject_versions(args.version)
    prepend_release_heading(args.version)
    print(f"[release] bumped version to {args.version}")
    if changed:
        for path in changed:
            print(f"[release] updated {path.relative_to(ROOT)}")
    return 0


def command_notes(args: argparse.Namespace) -> int:
    validate_version(args.version)
    path = create_release_notes(args.version, force=args.force)
    print(f"[release] release notes ready: {path.relative_to(ROOT)}")
    return 0


def command_prepare(args: argparse.Namespace) -> int:
    validate_version(args.version)
    command_bump(args)
    create_release_notes(args.version, force=args.force)
    print(f"[release] prepared release artifacts for {args.version}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="XG-One release helper")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check_parser = subparsers.add_parser("check", help="Run release validation checks.")
    check_parser.set_defaults(func=command_check)

    bump_parser = subparsers.add_parser("bump", help="Bump version across workspaces and pyprojects.")
    bump_parser.add_argument("--version", required=True, help="Target version, e.g. 0.2.0")
    bump_parser.set_defaults(func=command_bump)

    notes_parser = subparsers.add_parser("notes", help="Create release notes template.")
    notes_parser.add_argument("--version", required=True, help="Release version")
    notes_parser.add_argument("--force", action="store_true", help="Overwrite existing release notes file.")
    notes_parser.set_defaults(func=command_notes)

    prepare_parser = subparsers.add_parser("prepare", help="Bump version and create release notes.")
    prepare_parser.add_argument("--version", required=True, help="Release version")
    prepare_parser.add_argument("--force", action="store_true", help="Overwrite existing release notes file.")
    prepare_parser.set_defaults(func=command_prepare)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print(f"[release] command failed with exit code {exc.returncode}", file=sys.stderr)
        raise SystemExit(exc.returncode) from exc
