# Technical Research

This document records implementation choices and their evidence. It
distinguishes researched engine behaviour from assumptions that still require
a test in a legitimate retail United Offensive 1.51 installation.

## UO multiplayer callback contract

The vcod CoD1/UO GSC research documents the standard multiplayer callbacks
and the level fields they dispatch through:

- `CodeCallback_PlayerConnect()` dispatches through
  `level.callbackPlayerConnect`.
- `CodeCallback_PlayerDisconnect()` dispatches through
  `level.callbackPlayerDisconnect`.
- The gametype calls `SetupCallbacks()`, which stores the original handler
  pointers in `level.default_CallbackPlayerConnect` and
  `level.default_CallbackPlayerDisconnect`.
- A map/level script can preserve those defaults, install a narrow wrapper,
  and invoke the saved function pointer.

The stock UO `dm.gsc` script reference also shows that
`Callback_PlayerConnect()` waits for the player's `begin` event and then
continues the normal team/weapon menu loop. The prototype therefore counts
the connection at callback entry and immediately forwards to the original
handler. It does not add another `waittill("begin")` waiter, which could
compete with the stock handler for the same event.

The counter consequently measures connections reaching the gametype callback,
not proof that each client has fully spawned. A later lifecycle milestone
must distinguish connecting, begun, spawned, alive, dead, and spectator states.

References:

- https://github.com/janost/vcod/blob/master/docs/research/cod11-gsc-language.md
- https://github.com/nonsensation/CoDScriptArchive/blob/967f813108564cb8931edeb0d282a27288215fc8/CoD-UO/maps/mp/gametypes/dm.gsc
- https://github.com/nonsensation/CoDScriptArchive/blob/967f813108564cb8931edeb0d282a27288215fc8/CoD1/maps/MP/gametypes/_callbacksetup.gsc

These are research references only. No script code from the archive has been
copied into this repository.

## Preserve the stock mp_foy map script

An important compatibility issue was found during the 0.1.1 review:
United Offensive already has a map-specific `maps/mp/mp_foy.gsc`. Its
`main()` performs map setup and starts original map-specific systems,
including the FX script, tank/jeep/tree threads, layout setup, base movement,
and other functions. A CoDUO-owned replacement containing only our callback
installer would silently remove those behaviours.

The repository therefore stores the co-op logic in a separate file:

```text
mod/maps/mp/_coduo_coop.gsc
```

The local packager reads the player's own stock `maps/mp/mp_foy.gsc` from
the PK3 passed through `--stock-pk3`. It validates the map's `main()` and
stock markers, injects one call to `maps\mp\_coduo_coop::main()` at the
start of the existing main function, and packages that patched script beside
the new CoDUO module.

The original map script is never committed or stored as a repository file.
The generated PK3 contains a patched copy of the user's stock script and is
therefore for local testing only; users must not redistribute that artifact.
For public releases, provide original module files and local patch/build
instructions instead of shipping the patched stock script.

The packager's stock map patch is tested with a small synthetic script fixture.
It has not yet been run against the user's retail PK3 archive.

## Player-specific objective feedback

The UO GSC object-model research lists `iprintlnbold` as both a global
function and a player method. The module uses the player method
`self iprintlnbold(...)` for the one-second late-join state replay so one
joining player receives the current objective without broadcasting the same
message to everyone else.

Reference:

- https://github.com/janost/vcod/blob/master/docs/research/cod11-gsc-object-model.md

This method call still needs compilation and execution on retail UO 1.51.

## Current 0.1.1 module behaviour

The current module is `mod/maps/mp/_coduo_coop.gsc`.

1. The preserved stock map script starts the module in a level thread.
2. The installer waits at most 200 × 0.05 seconds (10 seconds) for the stock
   saved connect/disconnect callback pointers.
3. If the callback pointers do not appear, the module fails closed and reports
   an error instead of waiting forever or replacing unknown callbacks.
4. The original pointers are stored in CoDUO-owned level fields.
5. Only connect/disconnect callbacks are wrapped. Damage and killed callbacks
   are untouched.
6. A player is registered once at connect-callback entry.
7. The stock connect handler is called immediately and retains its own
   `begin` wait and standard menus.
8. A delayed, player-targeted message replays the current objective state to
   the joining player.
9. On disconnect, the CoDUO roster is decremented before the original stock
   disconnect handler is called. The guard prevents duplicate decrements and
   the count cannot underflow below zero.
10. The shared `Rally the Squad` objective completes at two connections and
    pauses again when fewer than two remain.

The level-local roster and objective state are reset when the module installs
on a new map load. The configured four-player value is a target only; the
module does not enforce the dedicated server's max-client setting.

## Validation status

- [x] Callback names and saved-default callback convention researched.
- [x] Stock `mp_foy.gsc` conflict identified and avoided.
- [x] Separate CoDUO GSC module added.
- [x] Bounded callback installer and fail-closed diagnostic added.
- [x] Duplicate registration and disconnect-underflow guards added.
- [x] Per-player late-join objective message added.
- [x] Local stock-map patcher added; it validates stock markers and injects
  the module call without storing original script material in the repository.
- [x] Nineteen Python tests passed on a local mirror of the committed files,
  using a synthetic stock-map fixture.
- [ ] Build from the user's actual UO 1.51 PK3 containing
  `maps/mp/mp_foy.gsc`.
- [ ] Compile and load the patched GSC scripts in retail UO 1.51.
- [ ] Verify original map setup, vehicle threads, and map events still run.
- [ ] Verify team/weapon menus still work.
- [ ] Verify two-, three-, and four-client connect/disconnect/reconnect flows.
- [ ] Verify map restart and map rotation.

The Python tests validate the packager and source contracts only. They do not
compile GSC, and the synthetic stock-map fixture is not a substitute for the
actual retail map script or an in-game test.

## UO multiplayer reference notes

The vcod project documents United Offensive 1.51 as protocol 22 and describes
the UO multiplayer feature set. It is useful for researching script/runtime
differences, but any third-party source reuse requires a separate licensing
review.

References:

- https://github.com/janost/vcod
- https://github.com/janost/vcod/blob/master/docs/features/uo.md
- https://github.com/opencoduo/coduomp

Open CoD:UO is a separate reconstructed client/server/game-module project. Its
repository metadata did not expose a declared license during the initial
inspection, so this project does not copy or depend on its source.

## Architecture decision

1. Start with a PK3/GSC mod for a legitimate UO 1.51 installation.
2. Preserve original map scripts by patching a user-owned local copy at build
   time; never replace a stock map script with a reduced custom file.
3. Keep the server authoritative for player roster and shared objective state.
4. Preserve stock callbacks and stock menus.
5. Escalate to native engine work only when retail tests prove that GSC cannot
   support a required campaign feature.

## Open technical questions

- Does the exact callback wrapper compile and load on retail UO patch 1.51?
- Does the retail server invoke the disconnect callback for a connection that
  drops before the client reaches `begin`?
- Does the user's UO 1.51 PK3 use the same stock `mp_foy.gsc` markers checked
  by the local patcher?
- Can the server script VM create, track, and remove AI actors in multiplayer?
- Which single-player mission entities and scripts depend on single-player-only
  engine functions?
- Can original single-player BSP and entity data be loaded safely by the
  multiplayer executable?
- What is the correct retail-compatible strategy for persisting shared
  campaign state?

No answer should be treated as confirmed until tested against a legitimate
game installation or supported source build.


## 0.2.0 player state, objectives, and Foy events

The 0.2.0 module adds a per-connection roster entry and a separate
coop_profile struct on each player entity. It snapshots health, origin, team,
current weapon, and inventory/ammunition by UO weapon slot. The engine still
owns actual player state; no player's inventory is copied to another player
or into a shared pool.

Research notes for the CoD/UO GSC object model describe the player methods
getCurrentWeapon, getWeaponSlotWeapon, getWeaponSlotAmmo, and
getWeaponSlotClipAmmo, and United Offensive's weapon-slot additions. These
methods are used to read each profile. This is source/API research, not a
successful compile of our script; exact method calls must still be verified
on retail UO 1.51.

The lifecycle observer polls stock pers["team"], sessionstate, and health
fields. It intentionally does not wait a second time for begin, so the stock
connect handler remains the only owner of the stock team/weapon menu flow.
begun is inferred from the stock team field, while spawned and alive are
distinguished from sessionstate == "playing" and health. These transitions
need a retail test, particularly around reconnect and map restart.

The stock mp_foy.gsc research reference shows flag1 as a map-defined flag
capture trigger and belltower_damage as the trigger used by the original
belltower damage thread. The stock dom.gsc script identifies flag capture
triggers as trigger_multiple entities and its capture loop waits for the
trigger notify. The 0.2.0 module attaches observers after stock callback
setup: two distinct registered players entering flag1 complete the shared
foy_rally objective, while a belltower_damage notify emits a one-shot CoDUO
event. The prototype uses stock Domination (g_gametype dom) to initialise
the existing flag interaction; it is not the intended final campaign mode.
The original map script and its radiusDamage behaviour are not replaced.

The objective state is server-owned and versioned. A state change increments
level.coop_objective_version; the event stream increments
level.coop_event_sequence. Late joiners receive the current objective version
and most recent event privately. This is not yet a client-side network
receiver that rejects stale packets. The version is currently server-side
ordering metadata plus a state replay; stronger client-side stale-update
filtering remains open.

The stock belltower thread and the CoDUO observer both wait for the same
trigger notification. The GSC source shows both consumers, but their
coexistence still requires an in-game retail test. Python source-contract tests
do not validate GSC compilation or trigger-listener behaviour.

Research references:

- https://github.com/janost/vcod/blob/master/docs/research/cod11-gsc-object-model.md
- https://github.com/janost/vcod/blob/master/docs/research/coduo-diff.md
- https://github.com/nonsensation/CoDScriptArchive/blob/967f813108564cb8931edeb0d282a27288215fc8/CoD-UO/maps/mp/mp_foy.gsc
- https://github.com/nonsensation/CoDScriptArchive/blob/967f813108564cb8931edeb0d282a27288215fc8/CoD-UO/maps/mp/gametypes/dom.gsc
- https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/sounds-in-coduo


## 0.3 local campaign-script metadata inventory

The repository now includes `tools/inspect_campaign.py`, a standard-library
utility for scanning PK3/IWD archives in a user's local UO installation. It
aggregates map GSC paths across archives and reports likely function
definitions, namespaced script references, entity targetnames, and event names
used with wait/notify/end conditions. The report does not include script
bodies or game assets.

This is a reconnaissance aid, not a full GSC parser or dependency graph.
The `maps/sp/` path classification is only a candidate hint. Scripts may
depend on entity data, BSP contents, shared engine code, or runtime functions
that cannot be inferred from these text identifiers. Presence in an archive
does not establish that the multiplayer executable can load the map.

A smoke run against the user's supplied archive containing only
`maps/mp/mp_foy.gsc` found one multiplayer script, its apparent function
names, ten namespaced script references, seven targetnames, and the
`trigger` event. This tested the scanner against the real supplied archive,
but it is not an inventory of the full game installation.

## User-observed one-client runtime smoke

The user reported that the game displayed the CoDUO-Coop startup diagnostics
and the message `soldier joined the co-op session`. This indicates that the
module ran far enough to emit its startup and first-player registration
messages in that local session. The user did not run a second client. Shared
objective completion, late join, disconnect recovery, player snapshot
accuracy, and three/four-client behaviour remain unverified.
