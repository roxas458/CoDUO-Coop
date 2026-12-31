from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "tools"))

from build_mod import (  # noqa: E402
    COOP_ENTRYPOINT,
    STOCK_MAP_SCRIPT,
    build_archive,
    collect_files,
    inject_coop_entrypoint,
)


class BuildModTests(unittest.TestCase):
    STOCK_SCRIPT = r"""main()
{
    level thread maps\mp\mp_foy_fx::main();
    maps\mp\_load::main();
}

layout_images()
{
    game["layoutimage"] = "mp_foy";
}
"""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.source = self.root / "mod"
        self.source.mkdir()
        (self.source / "maps" / "mp").mkdir(parents=True)
        self.module_path = self.source / "maps" / "mp" / "_coduo_coop.gsc"
        self.module_path.write_text(
            'main()\\n{\\n    iprintlnbold("CoDUO loaded");\\n}\\n',
            encoding="utf-8",
        )
        self.stock_pk3 = self.root / "uo" / "pak5.pk3"
        self.stock_pk3.parent.mkdir(parents=True)
        with zipfile.ZipFile(self.stock_pk3, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(STOCK_MAP_SCRIPT, self.STOCK_SCRIPT)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_builds_valid_archive_and_preserves_stock_map_logic(self) -> None:
        output = self.root / "dist" / "CoDUO-Coop.pk3"

        count = build_archive(self.source, output, self.stock_pk3)

        self.assertEqual(count, 2)
        self.assertTrue(output.is_file())
        with zipfile.ZipFile(output, "r") as archive:
            self.assertEqual(
                archive.namelist(),
                ["maps/mp/_coduo_coop.gsc", "maps/mp/mp_foy.gsc"],
            )
            self.assertIsNone(archive.testzip())
            patched = archive.read(STOCK_MAP_SCRIPT).decode("utf-8")
            self.assertIn(COOP_ENTRYPOINT, patched)
            self.assertIn(r"maps\mp\mp_foy_fx::main();", patched)
            self.assertIn(r"maps\mp\_load::main();", patched)
            self.assertIn("layout_images()", patched)
            self.assertEqual(
                archive.getinfo(STOCK_MAP_SCRIPT).date_time,
                (1980, 1, 1, 0, 0, 0),
            )

    def test_entrypoint_injection_is_idempotent(self) -> None:
        once = inject_coop_entrypoint(self.STOCK_SCRIPT)
        twice = inject_coop_entrypoint(once)

        self.assertEqual(once, twice)
        self.assertEqual(twice.count(COOP_ENTRYPOINT), 1)

    def test_rejects_stock_archive_without_original_map_script(self) -> None:
        bad_stock = self.root / "bad_stock.pk3"
        with zipfile.ZipFile(bad_stock, "w") as archive:
            archive.writestr("maps/mp/other_map.gsc", "main() {}")

        with self.assertRaisesRegex(ValueError, "does not contain"):
            build_archive(self.source, self.root / "out.pk3", bad_stock)

    def test_rejects_stock_map_without_main_function(self) -> None:
        bad_stock = self.root / "bad_main.pk3"
        with zipfile.ZipFile(bad_stock, "w") as archive:
            archive.writestr(
                STOCK_MAP_SCRIPT,
                'not_a_map_script() {}\\nmaps\\\\mp\\\\_load::main();\\nlayout_images() {}',
            )

        with self.assertRaisesRegex(ValueError, "does not contain a main"):
            build_archive(self.source, self.root / "out.pk3", bad_stock)

    def test_rejects_non_stock_mp_foy_script(self) -> None:
        bad_stock = self.root / "not_stock.pk3"
        with zipfile.ZipFile(bad_stock, "w") as archive:
            archive.writestr(STOCK_MAP_SCRIPT, "main() {}")

        with self.assertRaisesRegex(ValueError, "does not look like the stock UO map"):
            build_archive(self.source, self.root / "out.pk3", bad_stock)

    def test_rejects_project_override_of_stock_map_script(self) -> None:
        replacement = self.source / "maps" / "mp" / "mp_foy.gsc"
        replacement.write_text("main() {}", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "Do not replace"):
            build_archive(self.source, self.root / "out.pk3", self.stock_pk3)

    def test_rejects_empty_source(self) -> None:
        empty = self.root / "empty"
        empty.mkdir()
        with self.assertRaisesRegex(ValueError, "No files found"):
            collect_files(empty)

    def test_rejects_output_inside_source(self) -> None:
        with self.assertRaisesRegex(ValueError, "outside the source directory"):
            build_archive(
                self.source,
                self.source / "nested" / "package.pk3",
                self.stock_pk3,
            )

    def test_rejects_symbolic_links(self) -> None:
        target = self.root / "outside.gsc"
        target.write_text("main() {}", encoding="utf-8")
        link = self.source / "linked.gsc"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links are unavailable on this platform")

        with self.assertRaisesRegex(ValueError, "Symbolic links are not allowed"):
            collect_files(self.source)

    def test_failed_build_does_not_replace_existing_output(self) -> None:
        output = self.root / "dist" / "CoDUO-Coop.pk3"
        output.parent.mkdir()
        output.write_bytes(b"previous-valid-output")

        bad_stock = self.root / "bad_stock.pk3"
        with zipfile.ZipFile(bad_stock, "w") as archive:
            archive.writestr("maps/mp/not_foy.gsc", "main() {}")

        with self.assertRaises(ValueError):
            build_archive(self.source, output, bad_stock)

        self.assertEqual(output.read_bytes(), b"previous-valid-output")


if __name__ == "__main__":
    unittest.main()
