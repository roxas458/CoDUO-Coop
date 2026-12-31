# Mod Structure

## Source tree

    mod/
    └── maps/
        └── mp/
            └── _coduo_coop.gsc

    tools/
    ├── build_mod.py
    └── inspect_campaign.py

    tests/
    ├── test_build_mod.py
    ├── test_campaign_inspector.py
    └── test_gsc_contract.py

The repository deliberately does not contain a replacement
maps/mp/mp_foy.gsc. United Offensive's mp_foy map already has a stock map
script with map setup, effects, vehicle threads, layout functions, and other
gameplay logic. Replacing it with a small co-op entry point would break the
original map.

## Local stock-map patching

The build tool reads the user's own UO PK3 archive supplied through
--stock-pk3. It expects that archive to contain:

    maps/mp/mp_foy.gsc

Before patching, the tool checks for the stock map's main() function and
known map-specific markers. It then inserts this single call at the beginning
of the existing main():

    level thread maps\mp\_coduo_coop::main();

The tool packages the patched stock map script and our separate module into
the output PK3. The original source remains in the user's archive and is not
written into the repository. The output is a personal test artifact containing
copyrighted stock script material; do not redistribute it. Each tester must
build their own local archive from their own game installation.

## Current 0.2.0 module

mod/maps/mp/_coduo_coop.gsc is loaded from the preserved stock mp_foy.gsc.
It waits for the stock gametype's saved connect/disconnect callback pointers,
fails closed if they do not appear within ten seconds, and wraps only those
two callbacks. Stock team selection, weapon menus, damage, death, and spawn
handlers are not replaced.

The 0.2.0 gameplay foundation adds:

- A server-side roster with a monotonically increasing ID per connection.
- An individual profile on each player entity, with lifecycle state, health,
  team, position, current weapon, inventory slots, reserve ammo, and clip ammo.
- A lifecycle observer for connected, begun, spawned, alive, dead, and
  spectator; disconnect removes the entity from the roster.
- A versioned foy_rally objective with hidden, active, completed, failed,
  and paused states.
- A two-distinct-player interaction on the existing mp_foy flag1 trigger.
- A one-shot sequenced event observer on mp_foy's existing belltower_damage trigger.
- Private late-join replay of the current objective version and latest event.

The flag1 prototype requires stock Domination (g_gametype dom) to initialise
the map's flag capture triggers. This is a test harness for the objective
system, not a requirement for the eventual co-op campaign.

The weapon snapshots use UO player slot methods for primary, primaryb, pistol,
grenade, smokegrenade, satchel, and binocular. These are read-only snapshots:
the engine continues to own each player's actual weapon and ammo state.
Retail availability of every getter and slot must be checked.

The map observers start only after the gametype's default callbacks are found.
The original stock belltower thread remains responsible for its radius damage;
CoDUO adds a second observer for the shared event. Multiple listeners on the
same trigger notify must be confirmed in the retail runtime.

See docs/COOP_GAMEPLAY_0.2.md for the state model, objective flow, known
limits, and manual test checklist.

## Campaign source inventory

`tools/inspect_campaign.py` recursively scans local `.pk3` and `.iwd`
archives and reports metadata for `maps/**/*.gsc` entries. It identifies
archive locations, likely function definitions, namespaced script references,
entity targetnames, and event names. It merges duplicate map-script paths
across archives.

The inspector does not extract GSC files to disk and never writes script
bodies or game assets into its report. Its classifications and regex-derived
references are research hints only, not proof of campaign or multiplayer
compatibility. See `docs/CAMPAIGN_FEASIBILITY_0.3.md` and
`docs/MISSION_AUDIT_TEMPLATE.md`.

## Build and tests

Requirements: Python 3.10 or newer, standard library only.

    python tools/build_mod.py --stock-pk3 "C:\Path\To\UO\uo\pak5.pk3"
    python tools/inspect_campaign.py --game-root "C:\Path\To\United Offensive"
    python -m unittest discover -s tests -v

The example PK3 path is illustrative. Supply the actual archive that contains
the stock maps/mp/mp_foy.gsc; the packager verifies that member exists.

The generated archive is written to dist/CoDUO-Coop.pk3. The output is
created as a temporary file, CRC-checked, and only then atomically replaces
the previous output. Generated archives are ignored by Git and must not be
committed.

## Isolated in-game test

- Build the local PK3 from the user's own UO archive.
- Put the generated PK3 in a separate UO mod directory and select it through
  the game's fs_game setting.
- Start mp_foy with stock Domination (g_gametype dom) for the flag trigger test.
- Verify original map setup, callback installation, player profiles, and
  individual weapon/ammo state.
- Verify the flag objective with two clients, a late join, and a disconnect.
- Damage the belltower and verify both the original map response and CoDUO event.
- Repeat with three/four clients and stock clients.

Exact retail launch arguments, PK3 load order, script compilation, and server
behaviour must be confirmed on the target installation before compatibility
is claimed.

## Packaging boundary

Do not commit original game maps, models, textures, sounds, video, executables,
copied retail scripts, or game archives. The local builder may package a
user-supplied stock script into a local test PK3, but that output is not
redistributable. Add only original project scripts and assets that the project
is authorised to distribute.
