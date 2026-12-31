#!/usr/bin/env python3
"""Build a deterministic PK3 archive from the project's mod directory."""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path, PurePosixPath

ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)
DEFAULT_ROOT = Path(__file__).resolve().parents[1]


def collect_files(source: Path) -> list[tuple[Path, str]]:
    """Return safe regular files as (filesystem path, archive path) pairs."""
    root = source.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Source is not a directory: {root}")

    collected: list[tuple[Path, str]] = []
    seen_casefolded: dict[str, str] = {}

    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Symbolic links are not allowed in a PK3: {path}")

        if not path.is_file():
            continue

        relative = path.relative_to(root).as_posix()
        archive_path = PurePosixPath(relative)

        if (
            archive_path.is_absolute()
            or "\\" in relative
            or ":" in relative
            or any(ord(character) < 32 for character in relative)
            or any(part in ("", ".", "..") for part in archive_path.parts)
        ):
            raise ValueError(f"Unsafe archive path: {relative}")

        folded = relative.casefold()
        previous = seen_casefolded.get(folded)
        if previous is not None:
            raise ValueError(
                f"Archive paths collide on case-insensitive filesystems: "
                f"{previous!r} and {relative!r}"
            )

        seen_casefolded[folded] = relative
        collected.append((path, relative))

    collected.sort(key=lambda item: item[1].casefold())

    if not collected:
        raise ValueError(f"No files found under source directory: {root}")

    return collected


def build_archive(source: Path, output: Path) -> int:
    """Write the PK3 archive and return the number of included files."""
    files = collect_files(source)
    source_root = source.resolve(strict=True)

    if output.is_symlink():
        raise ValueError(f"Output path must not be a symbolic link: {output}")

    output_path = output.resolve()
    if output_path.is_relative_to(source_root):
        raise ValueError("Output archive must be outside the source directory")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(
        output_path,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    ) as archive:
        for file_path, archive_path in files:
            info = zipfile.ZipInfo(archive_path, date_time=ZIP_EPOCH)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            info.flag_bits |= 0x800

            archive.writestr(
                info,
                file_path.read_bytes(),
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )

    with zipfile.ZipFile(output_path, mode="r") as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            output_path.unlink(missing_ok=True)
            raise ValueError(f"PK3 CRC validation failed for: {bad_member}")

    return len(files)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a PK3 archive from the CoDUO-Coop mod/ directory."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_ROOT / "mod",
        help="Directory whose contents will become the PK3 root (default: mod/).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_ROOT / "dist" / "CoDUO-Coop.pk3",
        help="Output archive path (default: dist/CoDUO-Coop.pk3).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        count = build_archive(args.source, args.output)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Built {args.output} ({count} file(s)).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
