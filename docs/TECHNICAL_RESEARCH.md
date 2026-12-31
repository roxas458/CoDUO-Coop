# Technical Research

This document records implementation choices and their evidence. It
distinguishes researched engine behaviour from assumptions that still require
a test in a legitimate retail United Offensive 1.51 installation.

## Confirmed starting points

### United Offensive modding tools exist

Historical United Offensive map and mod tools were released for the game.
The archived tool README describes Graydiant and the expected game-path
configuration. The tools are intended for the original Windows-era
environment, so modern Windows compatibility must be tested separately.

Reference: https://www.gamefront.com/games/call-of-duty-united-offensive-map-and-mod-tools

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
- https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/sounds-in-coduo

These examples establish a plausible mod entry point; they do not prove that
all single-player mission systems are available in the multiplayer runtime.

### UO multiplayer callback contract

The vcod CoD1/UO GSC research documents the five standard multiplayer
callbacks and the level fields they dispatch through:

- `CodeCallback_PlayerConnect()` dispatches through
  `level.callbackPlayerConnect`.
- `CodeCallback_PlayerDisconnect()` dispatches through
  `level.callbackPlayerDisconnect`.
- The gametype calls `SetupCallbacks()`, which stores the original handler
  pointers in `level.default_CallbackPlayerConnect` and
  `level.default_CallbackPlayerDisconnect`.
- A level/map script can wrap a callback and still invoke the original
  handler through the saved default pointer.

The same research describes the CoD 1.1, 1.5, and United Offensive 1.51
script/compiler family. It is the basis for using the same callback names in
this prototype.

References:

- https://github.com/janost/vcod/blob/master/docs/research/cod11-gsc-language.md
- https://github.com/nonsensation/CoDScriptArchive/blob/967f813108564cb8931edeb0d282a27288215fc8/CoD1/maps/MP/gametypes/_callbacksetup.gsc

The script archive is a research reference only. No script source from it has
been copied into this repository.

### Why the connect hook registers at callback entry

The stock CoD gametype's `Callback_PlayerConnect()` can wait for the player's
`begin` event and then continue running its normal team/weapon menu loop. The
CoDUO wrapper therefore does not add another `waittill("begin")` listener and
does not put its bookkeeping after a direct call to that long-running handler.

Instead, the wrapper registers the incoming connection once at callback entry,
starts a short delayed broadcast of the current objective state, and immediately
calls the saved stock callback. This leaves the stock handler responsible for
its own `begin` event and all normal menus.

The current counter therefore measures connections reaching the gametype
callback. It does not yet distinguish a client that is still loading from one
that has spawned and is actively playing. That richer lifecycle model belongs
to milestone 0.2.0. Connection failures and disconnects before `begin` must be
covered by the retail test matrix.

This design is based on the stock callback flow documented in the references
above. The exact behaviour still needs validation with the retail UO 1.51
script VM.

### UO multiplayer is a distinct implementation target

The vcod project documents United Offensive 1.51 as protocol 22 and describes
the multiplayer client/server feature set, including UO weapons, sprint,
vehicles, and stock multiplayer gametypes. Its UO page also lists script
functions that its own server implementation does not yet support. This is
useful evidence that script compatibility must be checked function by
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

Reference: https://github.com/janost/vcod/blob/master/docs/features/uo.md

## Current prototype design

The current script is `mod/maps/mp/mp_foy.gsc`.

1. The map script starts a thread that waits until the gametype's saved
   default connect and disconnect callbacks are defined.
2. It stores those original pointers in CoDUO-owned level fields.
3. It replaces only the connect and disconnect callback pointers.
4. It does not replace damage or killed callbacks.
5. The connect wrapper registers a connection once at callback entry, starts
   a delayed objective-state replay, and immediately calls the stock connect
   callback without adding another `begin` waiter.
6. The disconnect wrapper calls the stock disconnect callback and removes
   that player's registration from the server-side count.
7. A shared `Rally the Squad` objective becomes complete at two registered
   players and pauses again if the count falls below two.
8. The global `iprintlnbold` messages communicate state transitions to
   players in the session.

This objective is a session-readiness proof of concept. It is not a campaign
objective and does not yet use a world trigger.

## Validation status

- [x] Callback names and saved-default callback convention researched.
- [x] Connect-time roster registration and disconnect bookkeeping added to the GSC source.
- [x] Shared two-player objective state added to the GSC source.
- [x] Static tests added for the source contract.
- [x] Thirteen Python tests passed on a local mirror of the current committed source.
- [x] The PK3 packager produced an archive containing `maps/mp/mp_foy.gsc`; ZIP CRC verification passed.
- [ ] Compile and load the script in a legitimate retail UO 1.51 installation.
- [ ] Verify callback ordering and stock menu behaviour on the retail server.
- [ ] Verify two-client and disconnect behaviour on the retail server.

A source-contract test checks strings and intended structure; it does not
compile GSC and does not prove runtime compatibility. A local mirror was used
because a fresh Git checkout was unavailable in the test environment.

## Current architecture decision

1. **Start with a PK3 script mod.** This avoids requiring a custom executable
   before we know which gameplay changes the script VM can support.
2. **Keep the server authoritative.** Shared objective completion and mission
   progression must be decided by the server, not by each player's client.
3. **Preserve stock callbacks.** Wrap only the needed handlers and forward to
   the original gametype callback.
4. **Escalate to engine-level work only when evidence requires it.** If the
   multiplayer script API cannot support campaign mechanics, evaluate a
   separately licensed source base or a narrow native extension.

## Open technical questions

- Does the exact callback wrapper compile and load on retail UO patch 1.51?
- Does the retail server invoke the disconnect callback for a connection
  that drops before the client reaches `begin`?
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
