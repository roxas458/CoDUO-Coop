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
        pattern = r"(?m)^[ \t]*" + re.escape(name) + r"\s*\([^)]*\)\s*\{"
        match = re.search(pattern, self.script)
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

    def test_module_is_020_and_keeps_stock_map_separate(self):
        self.assertIn("CoDUO-Coop 0.2.0: gameplay systems loading", self.script)
        self.assertNotIn("mp_foy_fx::main();", self.script)
        self.assertNotIn("maps/mp/mp_foy.gsc", self.script)

    def test_installs_only_stock_connect_and_disconnect_wrappers(self):
        body = self.function_body("CoDUO_InstallCallbacks")
        self.assertIn("level.callbackPlayerConnect = ::CoDUO_PlayerConnect;", body)
        self.assertIn("level.callbackPlayerDisconnect = ::CoDUO_PlayerDisconnect;", body)
        self.assertNotIn("level.callbackPlayerDamage =", body)
        self.assertNotIn("level.callbackPlayerKilled =", body)

    def test_callback_installer_is_bounded_and_fails_closed(self):
        body = self.function_body("CoDUO_InstallCallbacks")
        self.assertIn("for (i = 0; i < 200; i++)", body)
        self.assertIn("wait 0.05;", body)
        self.assertIn("level.coop_install_failed = 1;", body)
        self.assertLess(body.index("level.coop_install_failed = 1;"),
                        body.index("level.callbackPlayerConnect = ::CoDUO_PlayerConnect;"))

    def test_original_stock_callbacks_are_preserved(self):
        installer = self.function_body("CoDUO_InstallCallbacks")
        connect = self.function_body("CoDUO_PlayerConnect")
        disconnect = self.function_body("CoDUO_PlayerDisconnect")
        self.assertIn("level.coop_default_player_connect = level.default_CallbackPlayerConnect;", installer)
        self.assertIn("level.coop_default_player_disconnect = level.default_CallbackPlayerDisconnect;", installer)
        self.assertEqual(connect.count("[[level.coop_default_player_connect]]();"), 1)
        self.assertEqual(disconnect.count("[[level.coop_default_player_disconnect]]();"), 1)

    def test_roster_has_monotonic_session_ids_and_individual_profiles(self):
        body = self.function_body("CoDUO_PlayerConnect")
        self.assertIn("level.coop_next_player_id = level.coop_next_player_id + 1;", body)
        self.assertIn("self.coop_player_id = level.coop_next_player_id;", body)
        self.assertIn("self.coop_profile = spawnStruct();", body)
        self.assertIn("level.coop_players[level.coop_players.size] = self;", body)
        self.assertIn("self.coop_profile.inventory = spawnStruct();", body)

    def test_player_lifecycle_tracks_all_required_states(self):
        body = self.function_body("CoDUO_PlayerLifecycle")
        for state in ("connected", "begun", "spawned", "alive", "dead", "spectator"):
            self.assertIn(f'"{state}"', body)
        self.assertIn('self.sessionstate == "playing"', body)
        self.assertIn('self.sessionstate == "dead"', body)
        self.assertNotIn('waittill("begin")', self.script)

    def test_player_snapshots_include_health_position_and_weapon(self):
        body = self.function_body("CoDUO_CapturePlayerState")
        self.assertIn("self.coop_profile.health = self.health;", body)
        self.assertIn("self.coop_profile.origin = self.origin;", body)
        self.assertIn("self.coop_profile.current_weapon = self getcurrentweapon();", body)

    def test_inventory_and_ammo_are_individual_weapon_slot_snapshots(self):
        body = self.function_body("CoDUO_CapturePlayerState")
        for slot in ("primary", "primaryb", "pistol", "grenade", "smokegrenade", "satchel", "binocular"):
            self.assertIn(f'"{slot}"', body)
        self.assertIn("self getWeaponSlotWeapon(slot)", body)
        self.assertIn("self getWeaponSlotAmmo(slot)", body)
        self.assertIn("self getWeaponSlotClipAmmo(slot)", body)

    def test_death_and_respawn_transitions_emit_events(self):
        body = self.function_body("CoDUO_SetPlayerLifeState")
        self.assertIn('new_state == "dead"', body)
        self.assertIn('new_state == "alive" && old_state == "dead"', body)
        self.assertIn("CoDUO_BroadcastEvent(", body)

    def test_late_join_replay_is_private_and_versioned(self):
        body = self.function_body("CoDUO_AnnounceCurrentState")
        self.assertIn("self iprintlnbold(", body)
        self.assertIn("objective.version", body)
        self.assertIn("level.coop_event_sequence", body)
        self.assertNotIn("\n    iprintlnbold(", body)

    def test_objective_has_id_states_and_two_player_threshold(self):
        installer = self.function_body("CoDUO_InstallCallbacks")
        setter = self.function_body("CoDUO_SetObjectiveState")
        for field in ("id", "title", "state", "version", "required_interactions", "interaction_count"):
            self.assertIn(f'foy_rally"].{field}', installer)
        for state in ("hidden", "active", "completed", "failed", "paused"):
            self.assertIn(f'"{state}"', setter)

    def test_objective_transitions_increment_version(self):
        body = self.function_body("CoDUO_SetObjectiveState")
        self.assertIn("level.coop_objective_version = level.coop_objective_version + 1;", body)
        self.assertIn("objective.version = level.coop_objective_version;", body)
        self.assertIn("if (objective.state == new_state)", body)

    def test_event_sequence_is_monotonic_and_broadcast(self):
        body = self.function_body("CoDUO_BroadcastEvent")
        self.assertIn("level.coop_event_sequence = level.coop_event_sequence + 1;", body)
        self.assertIn("level.coop_last_event_id = event_id;", body)
        self.assertIn("iprintlnbold(", body)

    def test_one_shot_events_are_deduplicated(self):
        body = self.function_body("CoDUO_FireOnce")
        self.assertIn("level.coop_fired_events[event_id]", body)
        self.assertIn("CoDUO_BroadcastEvent(event_id, message);", body)

    def test_map_observers_use_stock_foy_entities(self):
        body = self.function_body("CoDUO_InstallMapInteractions")
        self.assertIn('getent("flag1", "targetname")', body)
        self.assertIn('getent("belltower_damage", "targetname")', body)
        self.assertIn("CoDUO_RallyPointTrigger()", body)
        self.assertIn("CoDUO_BelltowerEvent()", body)

    def test_rally_trigger_requires_two_distinct_living_players(self):
        body = self.function_body("CoDUO_RallyPointTrigger")
        self.assertIn('self waittill("trigger", player);', body)
        self.assertIn("isPlayer(player)", body)
        self.assertIn("player.coop_registered", body)
        self.assertIn("player.coop_rally_touched", body)
        self.assertIn("player.health <= 0", body)
        self.assertIn("objective.interaction_count = objective.interaction_count + 1;", body)

    def test_rally_interactions_stop_after_completion(self):
        body = self.function_body("CoDUO_RallyPointTrigger")
        self.assertIn('if (objective.state == "completed")', body)
        self.assertLess(body.index('if (objective.state == "completed")'),
                        body.index("objective.interaction_count = objective.interaction_count + 1;"))

    def test_rally_completion_fires_one_shared_event(self):
        body = self.function_body("CoDUO_UpdateSquadObjective")
        self.assertIn('CoDUO_SetObjectiveState(\n                "foy_rally",\n                "completed"', body)
        self.assertIn('CoDUO_FireOnce(\n                "foy_rally_secured"', body)

    def test_belltower_trigger_emits_one_shot_event(self):
        body = self.function_body("CoDUO_BelltowerEvent")
        self.assertIn('self waittill("trigger");', body)
        self.assertIn('"foy_belltower_damaged"', body)
        self.assertIn("CoDUO_FireOnce(", body)

    def test_disconnect_removes_roster_entry_and_unfinished_credit(self):
        body = self.function_body("CoDUO_PlayerDisconnect")
        self.assertIn("new_players = [];", body)
        self.assertIn("level.coop_players = new_players;", body)
        self.assertIn("objective.interaction_count = objective.interaction_count - 1;", body)
        self.assertIn("CoDUO_UpdateSquadObjective();", body)

    def test_map_observers_start_after_callback_installation(self):
        body = self.function_body("CoDUO_InstallCallbacks")
        self.assertLess(body.index("level.coop_callbacks_installed = 1;"),
                        body.index("level thread CoDUO_InstallMapInteractions();"))

    def test_script_braces_are_balanced(self):
        depth = 0
        for character in self.script:
            if character == "{":
                depth += 1
            elif character == "}":
                depth -= 1
                self.assertGreaterEqual(depth, 0)
        self.assertEqual(depth, 0)


if __name__ == "__main__":
    unittest.main()
