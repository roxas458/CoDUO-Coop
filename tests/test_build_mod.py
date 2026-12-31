from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "tools"))

from build_mod import build_archive, collect_files  # noqa: E402


class BuildModTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.source = self.root / "mod"
        self.source.mkdir()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_builds_valid_archive_with_relative_paths(self) -> None:
        nested = self.source / "maps" / "mp"
        nested.mkdir(parents=True)
        script = 'main()\n{\n    iprintlnbold("loaded");\n}\n'
        (nested / "mp_foy.gsc").write_text(script, encoding="utf-8")
        output = self.root / "dist" / "CoDUO-Coop.pk3"

        count = build_archive(self.source, output)

        self.assertEqual(count, 1)
        self.assertTrue(output.is_file())
        with zipfile.ZipFile(output, "r") as archive:
            self.assertEqual(archive.namelist(), ["maps/mp/mp_foy.gsc"])
            self.assertIsNone(archive.testzip())
            self.assertEqual(
                archive.read("maps/mp/mp_foy.gsc").decode("utf-8"), script
            )
            info = archive.getinfo("maps/mp/mp_foy.gsc")
            self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))

    def test_project_map_script_is_included_in_pk3(self) -> None:
        output = self.root / "CoDUO-Coop-project.pk3"

        count = build_archive(PROJECT_ROOT / "mod", output)

        self.assertEqual(count, 1)
        with zipfile.ZipFile(output, "r") as archive:
            self.assertIn("maps/mp/mp_foy.gsc", archive.namelist())
            script = archive.read("maps/mp/mp_foy.gsc").decode("utf-8")
            self.assertIn("CoDUO_PlayerConnect", script)
            self.assertIn("CoDUO_PlayerDisconnect", script)

    def test_archive_entries_are_sorted(self) -> None:
        (self.source / "z_last.txt").write_text("last", encoding="utf-8")
        (self.source / "a_first.txt").write_text("first", encoding="utf-8")
        output = self.root / "package.pk3"

        build_archive(self.source, output)

        with zipfile.ZipFile(output, "r") as archive:
            self.assertEqual(archive.namelist(), ["a_first.txt", "z_last.txt"])

    def test_rejects_empty_source(self) -> None:
        with self.assertRaisesRegex(ValueError, "No files found"):
            collect_files(self.source)

    def test_rejects_output_inside_source(self) -> None:
        (self.source / "script.gsc").write_text("main() {}", encoding="utf-8")
        output = self.source / "nested" / "package.pk3"

        with self.assertRaisesRegex(ValueError, "outside the source directory"):
            build_archive(self.source, output)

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


if __name__ == "__main__":
    unittest.main()
