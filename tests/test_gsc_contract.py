from __future__ import annotations

import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAP_SCRIPT = PROJECT_ROOT / "mod" / "maps" / "mp" / "mp_foy.gsc"


class CoOpScriptContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.script = MAP_SCRIPT.read_text(encoding="utf-8")

    def test_installs_only_connect_and_disconnect_wrappers(self) -> None:
        self.assertIn(
            "level.callbackPlayerConnect = ::CoDUO_PlayerConnect;",
            self.script,
        )
        self.assertIn(
            "level.callbackPlayerDisconnect = ::CoDUO_PlayerDisconnect;",
            self.script,
        )
        self.assertNotIn("level.callbackPlayerDamage =", self.script)
        self.assertNotIn("level.callbackPlayerKilled =", self.script)

    def test_preserves_stock_gametype_callbacks(self) -> None:
        self.assertIn(
            "level.coop_default_player_connect = level.default_CallbackPlayerConnect;",
            self.script,
        )
        self.assertIn(
            "level.coop_default_player_disconnect = level.default_CallbackPlayerDisconnect;",
            self.script,
        )
        self.assertIn("[[level.coop_default_player_connect]]();", self.script)
        self.assertIn("[[level.coop_default_player_disconnect]]();", self.script)

    def test_registers_player_in_connect_callback(self) -> None:
        self.assertIn("CoDUO_PlayerConnect()", self.script)
        self.assertIn("self.coop_registered = 1;", self.script)
        self.assertIn(
            "level.coop_player_count = level.coop_player_count + 1;",
            self.script,
        )
        self.assertIn("CoDUO_UpdateSquadObjective();", self.script)
        self.assertNotIn('self waittill("begin");', self.script)

    def test_replays_current_objective_for_late_joining_player(self) -> None:
        self.assertIn("self thread CoDUO_AnnounceCurrentObjective();", self.script)
        self.assertIn("wait 1.0;", self.script)
        self.assertIn(
            "Co-op objective state: Rally the Squad complete",
            self.script,
        )

    def test_disconnect_removes_only_registered_players(self) -> None:
        self.assertIn(
            "if (isdefined(self.coop_registered) && self.coop_registered)",
            self.script,
        )
        self.assertIn("self.coop_registered = 0;", self.script)
        self.assertIn(
            "level.coop_player_count = level.coop_player_count - 1;",
            self.script,
        )

    def test_shared_objective_requires_two_players_and_can_reset(self) -> None:
        self.assertIn("level.coop_required_players = 2;", self.script)
        self.assertIn(
            "level.coop_player_count >= level.coop_required_players",
            self.script,
        )
        self.assertIn("level.coop_objective_state = 1;", self.script)
        self.assertIn("level.coop_objective_state = 0;", self.script)
        self.assertIn(
            "Co-op objective complete: Rally the Squad",
            self.script,
        )
        self.assertIn(
            "Co-op objective paused: two players are required",
            self.script,
        )

    def test_callback_installer_waits_for_stock_defaults(self) -> None:
        self.assertIn(
            "isdefined(level.default_CallbackPlayerConnect)",
            self.script,
        )
        self.assertIn(
            "isdefined(level.default_CallbackPlayerDisconnect)",
            self.script,
        )


if __name__ == "__main__":
    unittest.main()
