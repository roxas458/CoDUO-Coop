from __future__ import annotations

import re
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULE_SCRIPT = PROJECT_ROOT / "mod" / "maps" / "mp" / "_coduo_coop.gsc"


class CoOpScriptContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.script = MODULE_SCRIPT.read_text(encoding="utf-8")

    def function_body(self, name: str) -> str:
        match = re.search(
            rf"(?m)^[ \\t]*{re.escape(name)}\\s*\\(\\s*\\)\\s*\\{{",
            self.script,
        )
        if match is None:
            self.fail(f"Function {name} was not found")

        opening = self.script.index("{", match.start())
        depth = 0
        for index in range(opening, len(self.script)):
            if self.script[index] == "{":
                depth += 1
            elif self.script[index] == "}":
                depth -= 1
                if depth == 0:
                    return self.script[opening + 1:index]
        self.fail(f"Function {name} has no matching closing brace")

    def test_module_has_own_entrypoint_and_no_stock_map_replacement(self) -> None:
        self.assertIn("CoDUO-Coop 0.1.1: compatibility module loaded", self.script)
        self.assertNotIn("maps\\\\mp\\\\mp_foy_fx::main();", self.script)

    def test_installs_only_connect_and_disconnect_wrappers(self) -> None:
        installer = self.function_body("CoDUO_InstallCallbacks")
        self.assertIn(
            "level.callbackPlayerConnect = ::CoDUO_PlayerConnect;",
            installer,
        )
        self.assertIn(
            "level.callbackPlayerDisconnect = ::CoDUO_PlayerDisconnect;",
            installer,
        )
        self.assertNotIn("level.callbackPlayerDamage =", installer)
        self.assertNotIn("level.callbackPlayerKilled =", installer)

    def test_callback_installer_has_a_bounded_wait_and_fails_closed(self) -> None:
        installer = self.function_body("CoDUO_InstallCallbacks")
        self.assertIn("for (i = 0; i < 200; i++)", installer)
        self.assertIn("wait 0.05;", installer)
        self.assertIn("level.coop_install_failed = 1;", installer)
        self.assertLess(
            installer.index("level.coop_install_failed = 1;"),
            installer.index("level.callbackPlayerConnect = ::CoDUO_PlayerConnect;"),
        )

    def test_preserves_stock_gametype_callbacks(self) -> None:
        installer = self.function_body("CoDUO_InstallCallbacks")
        connect = self.function_body("CoDUO_PlayerConnect")
        disconnect = self.function_body("CoDUO_PlayerDisconnect")
        self.assertIn(
            "level.coop_default_player_connect = level.default_CallbackPlayerConnect;",
            installer,
        )
        self.assertIn(
            "level.coop_default_player_disconnect = level.default_CallbackPlayerDisconnect;",
            installer,
        )
        self.assertEqual(connect.count("[[level.coop_default_player_connect]]();"), 1)
        self.assertEqual(
            disconnect.count("[[level.coop_default_player_disconnect]]();"), 1
        )

    def test_connect_registration_is_idempotent_and_preserves_begin_wait(self) -> None:
        connect = self.function_body("CoDUO_PlayerConnect")
        self.assertIn(
            "if (!isdefined(self.coop_registered) || !self.coop_registered)",
            connect,
        )
        self.assertIn("self.coop_registered = 1;", connect)
        self.assertIn(
            "level.coop_player_count = level.coop_player_count + 1;",
            connect,
        )
        self.assertNotIn('waittill("begin")', self.script)
        self.assertLess(
            connect.index("CoDUO_UpdateSquadObjective();"),
            connect.index("[[level.coop_default_player_connect]]();"),
        )

    def test_late_join_message_is_targeted_to_the_joining_player(self) -> None:
        announce = self.function_body("CoDUO_AnnounceCurrentObjective")
        self.assertIn("self iprintlnbold(", announce)
        self.assertNotIn("\\n    iprintlnbold(", announce)
        self.assertIn('self endon("disconnect");', announce)

    def test_disconnect_is_idempotent_and_prevents_underflow(self) -> None:
        disconnect = self.function_body("CoDUO_PlayerDisconnect")
        self.assertIn(
            "if (isdefined(self.coop_registered) && self.coop_registered)",
            disconnect,
        )
        self.assertIn("self.coop_registered = 0;", disconnect)
        self.assertIn("if (level.coop_player_count > 0)", disconnect)
        self.assertIn(
            "else\\n            level.coop_player_count = 0;",
            disconnect,
        )
        self.assertLess(
            disconnect.index("CoDUO_UpdateSquadObjective();"),
            disconnect.index("[[level.coop_default_player_disconnect]]();"),
        )

    def test_shared_objective_is_server_owned_and_supports_two_to_four_target(self) -> None:
        installer = self.function_body("CoDUO_InstallCallbacks")
        update = self.function_body("CoDUO_UpdateSquadObjective")
        self.assertIn("level.coop_required_players = 2;", installer)
        self.assertIn("level.coop_target_max_players = 4;", installer)
        self.assertIn(
            "level.coop_player_count >= level.coop_required_players",
            update,
        )
        self.assertIn("level.coop_objective_state = 1;", update)
        self.assertIn("level.coop_objective_state = 0;", update)
        self.assertIn("Co-op objective complete: Rally the Squad", update)
        self.assertIn("Co-op objective paused: two players are required", update)
        self.assertNotIn("squad roster updated", update)

    def test_map_initialization_resets_level_local_state(self) -> None:
        installer = self.function_body("CoDUO_InstallCallbacks")
        self.assertIn("level.coop_player_count = 0;", installer)
        self.assertIn("level.coop_objective_state = 0;", installer)


if __name__ == "__main__":
    unittest.main()
