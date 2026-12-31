# Mod Structure

## Source tree

```text
mod/
└── maps/
    └── mp/
        └── _coduo_coop.gsc
```

The repository deliberately does **not** contain a replacement
`maps/mp/mp_foy.gsc`. United Offensive's `mp_foy` map already has its own
stock map script with map setup, effects, vehicle threads, layout functions,
and other gameplay logic. Replacing that file with a tiny co-op entry point
would break the original map.

## Local stock-map patching

The build tool reads the user's own UO PK3 archive supplied through
`--stock-pk3`. It expects that archive to contain:

```text
maps/mp/mp_foy.gsc
```

Before patching, the tool checks for the stock map's `main()` function and
known map-specific markers. It then inserts this single call at the beginning
of the existing `main()`:

```gsc
level thread maps\mp\_coduo_coop::main();
```

The tool packages the patched stock map script and our separate module into
the output PK3. The original source remains in the user's archive and is not
written into the repository. The output is a personal test artifact containing
copyrighted stock script material; **do not redistribute it**. Each tester
must build their own local archive from their own game installation.

## Build and tests

Requirements: Python 3.10 or newer, standard library only.

```powershell
python tools/build_mod.py --stock-pk3 "C:\Path\To\UO\uo\pak5.pk3"
python -m unittest discover -s tests -v
```

The example PK3 path is illustrative. Supply the actual archive that contains
the stock `maps/mp/mp_foy.gsc`; the packager verifies that member exists.

The generated archive is written to `dist/CoDUO-Coop.pk3`. The output is
created as a temporary file, CRC-checked, and only then atomically replaces
the previous output. Generated archives are ignored by Git and must not be
committed.

## Current co-op module

`mod/maps/mp/_coduo_coop.gsc`:

1. Waits up to 10 seconds for the stock gametype's saved connect/disconnect
   callback pointers.
2. Fails closed with a diagnostic if those stock callbacks are unavailable.
3. Stores the original callbacks and wraps only connect/disconnect.
4. Registers each accepted connection once at callback entry.
5. Immediately forwards to the original connect handler, leaving its
   `begin` event and standard team/weapon menus untouched.
6. Replays the current objective to the joining player using the UO player
   `iprintlnbold` method.
7. Removes a registered player from the count on disconnect and prevents the
   count from going below zero.
8. Updates the server-owned `Rally the Squad` readiness objective.

The current counter is a connect-callback count, not a fully spawned-player
count. The module records a target of four players but does not yet enforce a
four-client server limit.

## Isolated in-game test

- Build the local PK3 from the user's own UO archive as described above.
- Put the generated PK3 in a separate UO mod directory.
- Select that directory with the game's `fs_game` setting.
- Start `mp_foy` with the intended stock UO 1.51 multiplayer gametype.
- Verify the original map setup still runs.
- Connect two clients and test the shared objective.
- Disconnect and reconnect clients, then repeat with three and four clients.

Keep original game archives untouched. Exact retail launch arguments, PK3
load order, script compilation, and server behaviour must be confirmed on the
target installation before compatibility is claimed.

## Packaging boundary

Do not commit original game maps, models, textures, sounds, video, executables,
copied retail scripts, or game archives. The local builder may package a
user-supplied stock script into a local test PK3, but that output is not
redistributable. Add only original project scripts and assets that the project
is authorised to distribute.
