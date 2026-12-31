# Technical Research

This document records the initial implementation choices and their evidence.
It deliberately distinguishes verified facts from assumptions that still
require an in-game test.

## Confirmed starting points

### United Offensive modding tools exist

Historical United Offensive map and mod tools were released for the game.
The archived tool README describes Graydiant and the expected game-path
configuration. The tools are intended for the original Windows-era
environment, so modern Windows compatibility must be tested separately.

Reference: https://www.gamefront.com/games/call-of-duty/file/call-of-duty-united-offensive-map-and-mod-tools

### GSC map scripts can override map-specific behaviour

A United Offensive community tutorial documents map scripts located at
`maps/mp/<mapname>.gsc`, with a `main()` entry point and script functions
such as `getent`, `waittill`, `setorigin`, and `iprintlnbold`.

A separate UO tutorial describes placing a later-loading PK3 in a dedicated
mod directory selected with `fs_game`, and explains that load order determines
which version of a map script is used.

References:

- https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/teleporting-players
- https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/force316-radios-via-script

These examples establish a plausible mod entry point; they do not prove that
all single-player mission systems are available in the multiplayer runtime.

### UO multiplayer is a distinct implementation target

The current vcod project documents United Offensive 1.51 as protocol 22 and
describes the multiplayer client/server feature set, including UO weapons,
sprint, vehicles, and stock multiplayer gametypes. Its UO page also lists
script functions that its own server implementation does not yet support.
This is useful evidence that script compatibility must be checked function by
function rather than assumed.

References:

- https://github.com/janost/vcod
- https://github.com/janost/vcod/blob/master/docs/features/uo.md

Open CoD:UO separately publishes reconstructed multiplayer client, server,
and game-module source. It may help future engine-level research, but this
repository does not copy or depend on its source. Its public repository
metadata did not expose a declared license during the initial inspection.

Reference: https://github.com/opencoduo/coduomp

## Why the first test map is mp_foy

The vcod UO feature notes reference `mp_foy` as a map used for UO server
and vehicle-trigger testing. That makes it a useful first multiplayer
sandbox. It is not a campaign mission and is not evidence that single-player
maps can be loaded by the multiplayer executable.

## Current architecture decision

1. **Start with a PK3 script mod.** This avoids requiring a custom executable
   before we know which gameplay changes the script VM can support.
2. **Keep the server authoritative.** Shared objective completion and mission
   progression must be decided by the server, not by each player's client.
3. **Use a tiny map script as a load test.** The current `mp_foy.gsc` only
   prints a message. It does not claim to synchronise players or objectives.
4. **Escalate to engine-level work only when evidence requires it.** If the
   multiplayer script API cannot support campaign mechanics, evaluate a
   separately licensed source base or a narrow native extension.

## Open technical questions

- Which UO multiplayer script events and player APIs are available on retail
  patch 1.51?
- Can the server script VM create, track, and remove AI actors in multiplayer?
- Which single-player mission entities and scripts depend on single-player-only
  engine functions?
- Can original single-player BSP and entity data be loaded safely by the
  multiplayer executable?
- What is the correct cross-platform and retail-compatible strategy for
  persisting shared campaign state?
- Which engine-level source projects may legally be used as dependencies?

No answer should be treated as confirmed until it has been tested against a
legitimate game installation or supported source build.
