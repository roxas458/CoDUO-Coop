#!/usr/bin/env python3
"""Inspect local UO PK3/IWD archives and report campaign-script metadata only.

The tool never extracts or writes retail GSC source. It reports names and
references needed to plan a campaign conversion, keeping the user's game data
on their own machine.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import Any

MAX_GSC_BYTES = 8 * 1024 * 1024
ARCHIVE_SUFFIXES = {".pk3", ".iwd"}
CONTROL_KEYWORDS = {"if", "else", "for", "foreach", "while", "switch", "do"}

FUNCTION_RE = re.compile(
    r"(?m)^[ \t]*([A-Za-z_]\w*)[ \t]*\([^;{}\r\n]*\)[ \t]*(?:\r?\n[ \t]*)?\{"
)
SCRIPT_REFERENCE_RE = re.compile(
    r"(?i)\b([A-Za-z0-9_./\\-]+)::([A-Za-z_]\w*)\s*\("
)
ENTITY_LOOKUP_RE = re.compile(
    r"(?i)\bgetent(?:array)?\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]targetname['\"]"
)
EVENT_RE = re.compile(
    r"(?i)\b(?:waittill|notify|endon)\s*\(\s*['\"]([^'\"]+)['\"]"
)


def discover_archives(game_root: Path) -> list[Path]:
    root = game_root.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Game root is not a directory: {root}")
    return sorted(
        (path for path in root.rglob("*") if path.is_file() and path.suffix.casefold() in ARCHIVE_SUFFIXES),
        key=lambda path: path.relative_to(root).as_posix().casefold(),
    )


def normalize_member_name(name: str) -> str | None:
    normalized = name.replace("\\", "/")
    if normalized.startswith("/"):
        return None
    path = PurePosixPath(normalized)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        return None
    if len(path.parts) < 2 or path.parts[0].casefold() != "maps":
        return None
    if path.suffix.casefold() != ".gsc":
        return None
    return path.as_posix().casefold()


def classify_script(path: str) -> str:
    if path.startswith("maps/mp/"):
        return "multiplayer"
    if path.startswith("maps/sp/"):
        return "single-player-candidate"
    return "map-support-or-unknown"


def analyze_script(source: str) -> dict[str, list[str]]:
    functions = {
        name for name in FUNCTION_RE.findall(source)
        if name.casefold() not in CONTROL_KEYWORDS
    }
    return {
        "functions": sorted(functions, key=str.casefold),
        "script_references": sorted(
            {f"{namespace.replace(chr(92), '/').lower()}::{function}" for namespace, function in SCRIPT_REFERENCE_RE.findall(source)},
            key=str.casefold,
        ),
        "targetnames": sorted(set(ENTITY_LOOKUP_RE.findall(source)), key=str.casefold),
        "events": sorted(set(EVENT_RE.findall(source)), key=str.casefold),
    }


def inspect_archives(game_root: Path, archives: list[Path]) -> dict[str, Any]:
    root = game_root.expanduser().resolve(strict=True)
    scripts: dict[str, dict[str, Any]] = {}
    archive_errors: list[str] = []

    for archive_path in archives:
        try:
            relative_archive = archive_path.resolve().relative_to(root).as_posix()
        except ValueError:
            relative_archive = archive_path.name
        try:
            with zipfile.ZipFile(archive_path, "r") as archive:
                for member in archive.infolist():
                    script_path = normalize_member_name(member.filename)
                    if script_path is None:
                        continue
                    if member.file_size > MAX_GSC_BYTES:
                        archive_errors.append(
                            f"{relative_archive}: skipped oversized script {script_path} ({member.file_size} bytes)"
                        )
                        continue
                    try:
                        raw = archive.read(member)
                    except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
                        archive_errors.append(f"{relative_archive}: could not read {script_path}: {exc}")
                        continue
                    source = raw.decode("utf-8-sig", errors="replace")
                    metadata = analyze_script(source)
                    entry = scripts.setdefault(
                        script_path,
                        {
                            "path": script_path,
                            "category": classify_script(script_path),
                            "archives": [],
                            "functions": set(),
                            "script_references": set(),
                            "targetnames": set(),
                            "events": set(),
                        },
                    )
                    if relative_archive not in entry["archives"]:
                        entry["archives"].append(relative_archive)
                    for key in ("functions", "script_references", "targetnames", "events"):
                        entry[key].update(metadata[key])
        except (OSError, zipfile.BadZipFile, zipfile.LargeZipFile) as exc:
            archive_errors.append(f"{relative_archive}: {exc}")

    finalized_scripts: list[dict[str, Any]] = []
    for path in sorted(scripts, key=str.casefold):
        entry = scripts[path]
        finalized_scripts.append(
            {
                **entry,
                "archives": sorted(entry["archives"], key=str.casefold),
                "functions": sorted(entry["functions"], key=str.casefold),
                "script_references": sorted(entry["script_references"], key=str.casefold),
                "targetnames": sorted(entry["targetnames"], key=str.casefold),
                "events": sorted(entry["events"], key=str.casefold),
            }
        )

    categories: dict[str, int] = defaultdict(int)
    for entry in finalized_scripts:
        categories[entry["category"]] += 1

    return {
        "format_version": 1,
        "game_root": root.name,
        "archives_scanned": [
            path.resolve().relative_to(root).as_posix() if path.resolve().is_relative_to(root) else path.name
            for path in archives
        ],
        "archive_errors": sorted(archive_errors, key=str.casefold),
        "script_count": len(finalized_scripts),
        "category_counts": dict(sorted(categories.items())),
        "scripts": finalized_scripts,
        "contains_source_code": False,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Local United Offensive Script Inventory",
        "",
        "> Generated locally from the selected PK3/IWD archives. This report contains metadata only; it does not include GSC source code or game assets.",
        "",
        f"- Installation folder: `{report['game_root']}`",
        f"- Archives scanned: **{len(report['archives_scanned'])}**",
        f"- Unique map GSC scripts: **{report['script_count']}**",
        f"- Archive/read warnings: **{len(report['archive_errors'])}**",
        "",
        "## Archive list",
        "",
    ]
    lines.extend(f"- `{archive}`" for archive in report["archives_scanned"])
    lines.extend(["", "## Script inventory", ""])
    if not report["scripts"]:
        lines.append("No `maps/**/*.gsc` scripts were found in the selected archives.")
    for script in report["scripts"]:
        lines.extend(
            [
                f"### `{script['path']}`",
                "",
                f"- Classification: `{script['category']}`",
                f"- Found in: {', '.join(f'`{name}`' for name in script['archives'])}",
                f"- Functions ({len(script['functions'])}): {', '.join(f'`{name}`' for name in script['functions']) or 'none detected'}",
                f"- Script references ({len(script['script_references'])}): {', '.join(f'`{name}`' for name in script['script_references']) or 'none detected'}",
                f"- Entity targetnames ({len(script['targetnames'])}): {', '.join(f'`{name}`' for name in script['targetnames']) or 'none detected'}",
                f"- Events ({len(script['events'])}): {', '.join(f'`{name}`' for name in script['events']) or 'none detected'}",
                "",
            ]
        )
    if report["archive_errors"]:
        lines.extend(["## Warnings", ""])
        lines.extend(f"- {warning}" for warning in report["archive_errors"])
        lines.append("")
    lines.extend(
        [
            "## Interpretation limits",
            "",
            "- `single-player-candidate` is a path-based hint for scripts under `maps/sp/`; it is not proof that the multiplayer executable can load them.",
            "- Function and entity lists are heuristic identifiers extracted from text. They are not a decompilation, dependency-complete call graph, or proof of runtime compatibility.",
            "- The report intentionally omits script bodies, assets, BSP data, and executable content.",
            "- Use this inventory to select a small mission segment for manual feasibility research; do not mark a mission converted based on this report alone.",
            "",
        ]
    )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Inventory map-script metadata from a local United Offensive installation without extracting source files."
    )
    parser.add_argument("--game-root", type=Path, required=True, help="Root of the user's UO installation.")
    parser.add_argument("--output", type=Path, default=Path("CoDUO-campaign-inventory.md"), help="Report output path.")
    parser.add_argument("--format", choices=("markdown", "json"), help="Report format (defaults to JSON for .json output, Markdown otherwise).")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        root = args.game_root.expanduser().resolve(strict=True)
        archives = discover_archives(root)
        if not archives:
            raise ValueError(f"No PK3/IWD archives found under: {root}")
        report = inspect_archives(root, archives)
        output_format = args.format or ("json" if args.output.suffix.casefold() == ".json" else "markdown")
        rendered = json.dumps(report, indent=2, ensure_ascii=False) if output_format == "json" else render_markdown(report)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Scanned {len(archives)} archive(s); found {report['script_count']} unique map script(s).")
    print(f"Report: {args.output.resolve()}")
    print("No GSC source code or game assets were written to the report.")
    if report["archive_errors"]:
        print(f"Warnings: {len(report['archive_errors'])} (see report)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
