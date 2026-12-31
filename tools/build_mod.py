#!/usr/bin/env python3
"""Build a local UO PK3 while preserving the player's stock mp_foy script."""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)
DEFAULT_ROOT = Path(__file__).resolve().parents[1]
STOCK_MAP_SCRIPT = "maps/mp/mp_foy.gsc"
COOP_MODULE = "maps/mp/_coduo_coop.gsc"
COOP_ENTRYPOINT = r"level thread maps\mp\_coduo_coop::main();"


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


def inject_coop_entrypoint(stock_script: str) -> str:
    """Add the CoDUO module call to the known stock mp_foy main() safely."""
    required_markers = (r"maps\\mp\\_load::main();", "layout_images()")
    missing = [marker for marker in required_markers if marker not in stock_script]
    if missing:
        raise ValueError(
            "The supplied mp_foy script does not look like the stock UO map "
            f"script; missing marker(s): {', '.join(missing)}"
        )

    if COOP_ENTRYPOINT in stock_script:
        return stock_script

    main_match = re.search(r"(?im)^[ \\t]*main\\s*\\(\\s*\\)\\s*\\{", stock_script)
    if main_match is None:
        raise ValueError(
            f"Stock {STOCK_MAP_SCRIPT} does not contain a main() entry point"
        )

    newline = "\\r\\n" if "\\r\\n" in stock_script else "\\n"
    insertion = newline + "\\t" + COOP_ENTRYPOINT
    return stock_script[: main_match.end()] + insertion + stock_script[main_match.end() :]


def load_stock_map_script(stock_pk3: Path) -> str:
    """Read the stock mp_foy script from the user's own UO PK3 archive."""
    if stock_pk3.is_symlink():
        raise ValueError(f"Stock PK3 must not be a symbolic link: {stock_pk3}")
    if not stock_pk3.is_file():
        raise ValueError(f"Stock PK3 file does not exist: {stock_pk3}")

    try:
        with zipfile.ZipFile(stock_pk3, mode="r") as archive:
            try:
                raw_script = archive.read(STOCK_MAP_SCRIPT)
            except KeyError as exc:
                raise ValueError(
                    f"{stock_pk3} does not contain {STOCK_MAP_SCRIPT}"
                ) from exc
    except zipfile.BadZipFile as exc:
        raise ValueError(f"Not a valid PK3/ZIP archive: {stock_pk3}") from exc

    try:
        return raw_script.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(
            f"{STOCK_MAP_SCRIPT} in {stock_pk3} is not valid UTF-8 text"
        ) from exc


def build_archive(source: Path, output: Path, stock_pk3: Path) -> int:
    """
    Build a deterministic local PK3 from project files plus an injected stock
    map script. The stock script is read from the user's local game archive;
    it is never stored in the repository.
    """
    files = collect_files(source)
    source_root = source.resolve(strict=True)

    source_paths = {archive_path for _, archive_path in files}
    if COOP_MODULE not in source_paths:
        raise ValueError(f"Missing required co-op module: {COOP_MODULE}")
    if STOCK_MAP_SCRIPT in source_paths:
        raise ValueError(
            f"Do not replace {STOCK_MAP_SCRIPT} from mod/: "
            "the builder patches the stock copy from --stock-pk3 instead"
        )

    stock_script = load_stock_map_script(stock_pk3)
    patched_stock_script = inject_coop_entrypoint(stock_script)

    if output.is_symlink():
        raise ValueError(f"Output path must not be a symbolic link: {output}")

    output_path = output.resolve()
    stock_path = stock_pk3.resolve()
    if output_path.is_relative_to(source_root):
        raise ValueError("Output archive must be outside the source directory")
    if output_path == stock_path:
        raise ValueError("Output archive must not overwrite the stock game PK3")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    archive_entries: dict[str, bytes] = {
        archive_path: file_path.read_bytes()
        for file_path, archive_path in files
    }
    archive_entries[STOCK_MAP_SCRIPT] = patched_stock_script.encode("utf-8")

    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{output_path.name}.",
        suffix=".tmp",
        dir=output_path.parent,
    )
    os.close(fd)
    temporary_path = Path(temporary_name)

    try:
        with zipfile.ZipFile(
            temporary_path,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
        ) as archive:
            for archive_path in sorted(archive_entries, key=str.casefold):
                info = zipfile.ZipInfo(archive_path, date_time=ZIP_EPOCH)
                info.create_system = 3
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                info.flag_bits |= 0x800
                archive.writestr(
                    info,
                    archive_entries[archive_path],
                    compress_type=zipfile.ZIP_DEFLATED,
                    compresslevel=9,
                )

        with zipfile.ZipFile(temporary_path, mode="r") as archive:
            bad_member = archive.testzip()
            if bad_member is not None:
                raise ValueError(f"PK3 CRC validation failed for: {bad_member}")

            names = set(archive.namelist())
            if STOCK_MAP_SCRIPT not in names or COOP_MODULE not in names:
                raise ValueError("PK3 validation failed: required map scripts are missing")

            packaged_map = archive.read(STOCK_MAP_SCRIPT).decode("utf-8")
            if COOP_ENTRYPOINT not in packaged_map:
                raise ValueError("PK3 validation failed: co-op entry point was not injected")

        # Replace the previous output only after the temporary PK3 validates.
        os.replace(temporary_path, output_path)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    return len(archive_entries)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Build a local CoDUO-Coop PK3. --stock-pk3 must point to the "
            "player's own UO archive containing maps/mp/mp_foy.gsc."
        )
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_ROOT / "mod",
        help="Directory containing original CoDUO-Coop module files (default: mod/).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_ROOT / "dist" / "CoDUO-Coop.pk3",
        help="Output archive path (default: dist/CoDUO-Coop.pk3).",
    )
    parser.add_argument(
        "--stock-pk3",
        type=Path,
        required=True,
        help="User-owned UO PK3 containing the original maps/mp/mp_foy.gsc.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        count = build_archive(args.source, args.output, args.stock_pk3)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Built {args.output} ({count} file(s)).")
    print(
        "This is a local-use PK3 containing a patched copy of the stock map script. "
        "Do not redistribute it."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
