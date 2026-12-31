from __future__ import annotations

import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from unittest.mock import patch
from pathlib import Path

from tools.inspect_campaign import (
    analyze_script,
    discover_archives,
    inspect_archives,
    main,
    normalize_member_name,
    render_markdown,
)


class CampaignInspectorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def make_archive(self, relative: str, entries: dict[str, str]) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, content in entries.items():
                archive.writestr(name, content)
        return path

    def test_normalizes_windows_members_and_rejects_traversal(self) -> None:
        self.assertEqual(normalize_member_name(r"maps\sp\m01.gsc"), "maps/sp/m01.gsc")
        self.assertIsNone(normalize_member_name("maps/../secret.gsc"))
        self.assertIsNone(normalize_member_name("/maps/sp/absolute.gsc"))
        self.assertIsNone(normalize_member_name("textures/foo.gsc"))

    def test_analyzes_function_and_dependency_metadata(self) -> None:
        source = r'''main()
{
    maps\sp\_load::main();
    item = getent("radio_alpha", "targetname");
    if (item)
    {
        self waittill("trigger", player);
    }
    level notify("mission_started");
}

mission_complete()
{
}
'''
        result = analyze_script(source)
        self.assertEqual(result["functions"], ["main", "mission_complete"])
        self.assertNotIn("if", result["functions"])
        self.assertEqual(result["script_references"], ["maps/sp/_load::main"])
        self.assertEqual(result["targetnames"], ["radio_alpha"])
        self.assertEqual(result["events"], ["mission_started", "trigger"])

    def test_discovers_pk3_and_iwd_recursively(self) -> None:
        pk3 = self.make_archive("uo/pak00.pk3", {})
        iwd = self.make_archive("main/assets.IWD", {})
        (self.root / "readme.txt").write_text("not an archive", encoding="utf-8")
        found = discover_archives(self.root)
        self.assertEqual(found, [iwd, pk3])

    def test_inventory_merges_duplicate_script_paths_without_source(self) -> None:
        first = self.make_archive(
            "uo/pak00.pk3",
            {"maps/sp/m01.gsc": 'main()\n{\n maps\\sp\\_load::main();\n getent("door_a", "targetname");\n}'}
        )
        second = self.make_archive(
            "uo/pak01.pk3",
            {"maps/sp/m01.gsc": 'spawn_enemies()\n{\n self waittill("death");\n}'}
        )
        report = inspect_archives(self.root, [first, second])
        self.assertEqual(report["script_count"], 1)
        script = report["scripts"][0]
        self.assertEqual(script["archives"], ["uo/pak00.pk3", "uo/pak01.pk3"])
        self.assertEqual(script["functions"], ["main", "spawn_enemies"])
        self.assertEqual(script["targetnames"], ["door_a"])
        self.assertEqual(script["events"], ["death"])
        self.assertFalse(report["contains_source_code"])
        self.assertEqual(report["game_root"], self.root.name)
        self.assertNotIn(str(self.root), json.dumps(report))
        serialized = json.dumps(report)
        self.assertNotIn("spawn_enemies()", serialized)
        self.assertNotIn("getent(\"door_a\"", serialized)

    def test_classifies_multiplayer_and_single_player_candidates(self) -> None:
        archive = self.make_archive(
            "uo/pak.pk3",
            {
                "maps/sp/m01.gsc": "main() {}",
                "maps/mp/mp_foy.gsc": "main() {}",
                "maps/_load.gsc": "main() {}",
            },
        )
        report = inspect_archives(self.root, [archive])
        by_path = {script["path"]: script["category"] for script in report["scripts"]}
        self.assertEqual(by_path["maps/sp/m01.gsc"], "single-player-candidate")
        self.assertEqual(by_path["maps/mp/mp_foy.gsc"], "multiplayer")
        self.assertEqual(by_path["maps/_load.gsc"], "map-support-or-unknown")

    def test_corrupt_archive_is_reported_without_aborting_inventory(self) -> None:
        good = self.make_archive("uo/good.pk3", {"maps/sp/m01.gsc": "main() {}"})
        bad = self.root / "uo" / "bad.pk3"
        bad.write_bytes(b"not a zip")
        report = inspect_archives(self.root, [good, bad])
        self.assertEqual(report["script_count"], 1)
        self.assertEqual(len(report["archive_errors"]), 1)
        self.assertIn("bad.pk3", report["archive_errors"][0])

    def test_markdown_report_explains_metadata_only_limit(self) -> None:
        archive = self.make_archive("uo/pak.pk3", {"maps/sp/m01.gsc": "main() {}"})
        report = inspect_archives(self.root, [archive])
        markdown = render_markdown(report)
        self.assertIn("metadata only", markdown)
        self.assertIn("maps/sp/m01.gsc", markdown)
        self.assertIn("not proof that the multiplayer executable can load them", markdown)

    def test_cli_writes_markdown_report_without_source_text(self) -> None:
        self.make_archive("uo/pak.pk3", {"maps/sp/m01.gsc": 'main() { iprintln("secret source text"); }'})
        output = self.root / "out" / "inventory.md"
        args = ["inspect_campaign.py", "--game-root", str(self.root), "--output", str(output)]
        stdout = io.StringIO()
        with patch("sys.argv", args), redirect_stdout(stdout):
            self.assertEqual(main(), 0)
        rendered = output.read_text(encoding="utf-8")
        self.assertIn("maps/sp/m01.gsc", rendered)
        self.assertNotIn("secret source text", rendered)
        self.assertIn("No GSC source code", stdout.getvalue())

    def test_cli_supports_json_report(self) -> None:
        self.make_archive("uo/pak.pk3", {"maps/sp/m01.gsc": "main() {}"})
        output = self.root / "inventory.json"
        args = ["inspect_campaign.py", "--game-root", str(self.root), "--output", str(output), "--format", "json"]
        with patch("sys.argv", args), redirect_stdout(io.StringIO()):
            self.assertEqual(main(), 0)
        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(report["script_count"], 1)
        self.assertFalse(report["contains_source_code"])


if __name__ == "__main__":
    unittest.main()
