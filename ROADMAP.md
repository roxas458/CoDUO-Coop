# CoDUO-Coop — Project Roadmap and Handoff

**Last updated:** 2026-12-31  
**Repository:** https://github.com/roxas458/CoDUO-Coop  
**Default branch:** `main`  
**Current milestone:** 0.1.0 — Two-player session and shared objective prototype  
**Primary game target:** Call of Duty: United Offensive, patch 1.51

This is the canonical long-term project document. Read it before continuing work
in another chat or changing the architecture. The shorter
[`docs/ROADMAP.md`](docs/ROADMAP.md) points here so the roadmap has one source
of truth.

---

## 1. What we are building

CoDUO-Coop is an independent cooperative campaign mod for the original
single-player campaign of **Call of Duty: United Offensive**.

The final goal is a complete **2–4 player co-op campaign**. Players should be
able to start the story together, fight through the same battles, complete
shared objectives, use the same mission spaces and vehicles, reach checkpoints,
and continue their campaign together.

This is not intended to be a normal deathmatch server with friendly fire
disabled, nor a set of disconnected co-op arenas. The goal is to adapt the
single-player campaign and its mission logic for multiple human players.

### Core experience

- Two to four human players in one cooperative campaign session.
- The same mission, map, objective phase, important scripted events, and
  campaign progress for everyone in the session.
- Server-authoritative mission state: one decision is made by the server and
  propagated to all players.
- Independent player state: each player retains their own position, health,
  weapons, ammunition, inventory, and life state.
- Shared mission objectives and progression. Players should not have to vote
  constantly to advance ordinary mission objectives.
- Enemies and friendly AI must react to the whole squad, not behave as
  unrelated copies on each client.
- Mission events, ambushes, reinforcements, explosions, radios, vehicle
  sequences, and other scripted set pieces should happen consistently.
- Vehicles should support multiple players where the original vehicle and
  mission design make that possible.
- Death, respawn, checkpoints, reconnects, and campaign continuation must be
  designed as co-op systems rather than left to accidental stock behaviour.
- Support LAN and internet play. Radmin VPN should work as a normal LAN-style
  connection path; it must not become a hard dependency.
- Preserve the original game's identity, atmosphere, weapons, maps, sounds,
  and pacing wherever technically and legally possible.

### Player-count policy

- **Initial implementation:** two players, because this is the smallest useful
  networked co-op test.
- **Intended session size:** two to four players.
- The current prototype records connected players but does not yet enforce a
  four-player admission limit. The actual server limit must be configured and
  verified separately.
- Do not claim four-player support until a four-client test has passed.

---

## 2. Technical principles

### Start with the stock UO multiplayer runtime

The first implementation should be a PK3/GSC mod for a legitimate UO 1.51
installation. Reuse the stock multiplayer networking and player lifecycle
where it is sufficient.

Do not create a replacement engine or custom network protocol before proving
that the stock runtime cannot support the required feature.

### Preserve stock callbacks

The multiplayer gametype owns callbacks for player connect, disconnect,
damage, death, and game start. When adding a hook:

1. Wait until the gametype has installed and saved its original callback.
2. Store the original callback pointer.
3. Install a narrow CoDUO-Coop wrapper.
4. Call the original handler from the wrapper.
5. Change only the callback(s) required by the current feature.

Never silently replace standard team selection, weapon menus, damage, death,
or other stock behaviour.

### Server-authoritative state

Shared state belongs to the server:

- connected-player roster;
- current mission and objective phase;
- shared objective completion;
- scripted event progression;
- AI encounter state;
- checkpoint and campaign progress.

Clients may display and interact with this state, but must not independently
decide that an objective has been completed.

### Keep player state separate

A shared mission does not mean one shared player object. Each participant
needs independent:

- player entity and network identity;
- health, damage, death and respawn state;
- position and movement;
- weapon, ammunition and inventory;
- vehicle seat and interaction state;
- personal HUD and input.

### GSC first, native code only when justified

Use GSC for map logic, player lifecycle callbacks, objectives, triggers,
scripted encounters, and early prototypes.

If a required campaign or engine feature cannot be implemented reliably in
the stock script VM, document the missing capability and build a small
evidence-based native extension plan. Do not add a C++ dependency simply
because a source reconstruction exists.

### Do not copy third-party code without licensing clearance

- Open CoD:UO is a useful reconstructed multiplayer source reference, but
  the repository metadata checked during initial research did not expose a
  declared license. Do not copy its source until permission or clear licensing
  terms are available.
- vcod is a useful protocol and UO behaviour reference and is GPL-3.0. Treat
  code reuse as a licensing decision, not as a casual copy/paste.
- Other script archives and tutorials are research references. Do not bundle
  their source or original game scripts without checking the applicable rights.

### No proprietary game data in this repository

Do not commit retail executables, original maps, BSP files, models, sounds,
textures, video, copied retail scripts, or game archives. The user must own
and supply a legitimate game installation. The MIT license applies only to
original project material.

### Build and release discipline

- Keep manual/local builds as the default.
- Do not add GitHub Actions build workflows unless the user explicitly asks.
- Never describe a static test as a retail game test.
- Keep generated archives in `dist/`; do not commit generated PK3 files.
- Keep the original game installation untouched during tests.

---

## 3. Current architecture

### Current mod entry point

```text
mod/
└── maps/
    └── mp/
        └── mp_foy.gsc
```

The current multiplayer test map is `mp_foy`. It is a controlled multiplayer
sandbox, not a converted campaign mission.

### Current script flow

1. The map script starts and launches `CoDUO_InstallCallbacks()`.
2. The installer waits until the gametype's
   `level.default_CallbackPlayerConnect` and
   `level.default_CallbackPlayerDisconnect` pointers exist.
3. The original pointers are stored in CoDUO-owned level fields.
4. The script replaces only `level.callbackPlayerConnect` and
   `level.callbackPlayerDisconnect` with thin wrappers.
5. The connect wrapper registers the incoming player once at connect-callback
   entry, then starts a short delayed state announcement for that player.
6. The wrapper calls the saved original gametype callback immediately, leaving
   its `begin` wait and standard team/weapon menu handling untouched.
7. The disconnect wrapper calls the original gametype handler and removes the
   player from the shared count if that player was registered.
8. The server updates the shared `Rally the Squad` objective state and uses
   `iprintlnbold` to broadcast state transitions to all players.

The stock UO connect handler can wait for `begin` and then continue processing
normal menus. Our wrapper therefore does not install a second `begin` waiter
and does not put registration after a direct call to that long-running handler.
It counts the accepted connect callback, while separate lifecycle work in a
later milestone will distinguish connecting, begun, spawned, and active players.

### Current 0.1.0 objective

**Rally the Squad**

- Initial state: waiting for two players.
- When the second player reaches the connect callback: objective becomes complete.
- When the connection count drops below two: objective returns to paused/waiting.
- The objective state is stored on the server in a level variable.
- State transitions are broadcast to all clients in the session.

This is a technical vertical slice to prove player connection/disconnection
hooks and a shared server-owned objective. The count currently reflects
connections reaching the gametype callback, not proof that each client has
finished loading or spawned. It is not yet a campaign objective with a world
trigger.

### Current implementation status

| Component | Status |
| --- | --- |
| Deterministic PK3 packager | Implemented |
| PK3 integrity check in packager | Implemented |
| Packager unit tests | Passed locally |
| GSC source-contract tests | Passed locally |
| `mp_foy` map-script entry point | Added |
| Original connect callback preservation | Implemented in script |
| Original disconnect callback preservation | Implemented in script |
| Player registration at connect-callback entry | Implemented in script |
| Disconnect roster decrement | Implemented in script |
| Shared two-player readiness objective | Implemented in script |
| GSC retail compilation | Not yet verified |
| Retail UO 1.51 two-client test | Not yet performed |
| Four-player limit enforcement | Not implemented |
| Campaign map conversion | Not started |
| Campaign AI synchronisation | Not started |
| Shared campaign saves / reconnect | Not started |

**Important:** a GitHub commit containing GSC code is not proof that the retail
1.51 script compiler accepts it or that a stock server loads it. The next
milestone gate is an actual UO 1.51 test.

---

## 4. Milestones

### 0.0 — Repository and packaging foundation

**Status: completed**

- [x] Public repository and project boundary.
- [x] MIT license for original project code only.
- [x] Third-party notices.
- [x] Deterministic Python PK3 packager using the standard library.
- [x] Unit tests for archive layout, stable ordering, CRC validation, unsafe
  paths, and symlink rejection.
- [x] Initial `mp_foy` map-script entry point.
- [x] Technical research notes.

### 0.1.0 — Two-player session and shared objective prototype

**Status: source and local packaging tests complete; retail test pending**

- [x] Wait for stock gametype connect/disconnect callback pointers.
- [x] Preserve original connect and disconnect callbacks.
- [x] Register each incoming player once at connect-callback entry.
- [x] Keep the stock `begin` waiter and menu handler untouched.
- [x] Avoid duplicate player registration.
- [x] Replay the current objective state after a short delay for a joining client.
- [x] Track disconnects for registered players.
- [x] Keep one authoritative server-side player count.
- [x] Add the shared `Rally the Squad` objective.
- [x] Complete the objective when at least two players are registered.
- [x] Reset/pause the objective when the count falls below two.
- [x] Add source-contract tests and package-content test.
- [x] Run all 13 Python tests successfully against a local mirror of the current committed source.
- [x] Build the PK3 and verify its single GSC entry and CRC.
- [ ] Compile/load the script in a legitimate retail UO 1.51 installation.
- [ ] Verify the server reports that the CoDUO-Coop callbacks are installed.
- [ ] Connect client 1 and verify the waiting state.
- [ ] Connect client 2 and verify both clients receive objective completion.
- [ ] Connect client 3 and 4 and confirm that the completed objective is stable.
- [ ] Disconnect one client and verify the objective pauses for everyone.
- [ ] Verify ordinary stock team/weapon menu behaviour remains intact.
- [ ] Verify unmodified UO 1.51 clients can connect to the test server.

The local tests use a mirror assembled from the committed GitHub file contents.
A fresh repository checkout/build was not available in the test environment.
The GSC source-contract tests are static checks; they do not compile GSC.

**Exit condition:** two real retail clients join the same UO 1.51 session,
observe the same objective state, and see the state reset when one disconnects.
No campaign support is claimed at this milestone.

### 0.1.1 — Compatibility and reliability pass

- [ ] Test the retail UO 1.51 dedicated server and client.
- [ ] Test a stock host with the mod installed and a stock client without
  custom client code.
- [ ] Test two, three, and four clients.
- [ ] Test a client that disconnects before `begin` and confirm the roster does not leak.
- [ ] Test reconnect after a normal disconnect.
- [ ] Test map restart and map rotation.
- [ ] Test relevant UO 1.51 server gametypes, beginning with Deathmatch.
- [ ] Add server diagnostics for registration and objective transitions.
- [ ] Fix any GSC compiler or callback-order incompatibilities discovered.

### 0.2.0 — Co-op gameplay foundation

- [ ] Define a reusable server-side player roster with stable per-session IDs.
- [ ] Separate connected, begun, spawned, alive, dead, and spectator states.
- [ ] Track each player's health, weapon, ammunition, and inventory without
  merging player state.
- [ ] Define objective identifiers and explicit objective states:
  hidden, active, completed, failed, and paused.
- [ ] Add objective activation/completion events and late-join state replay.
- [ ] Add a server-side event sequence or version so clients can ignore stale
  objective updates.
- [ ] Add reliable death, respawn, and disconnect handling.
- [ ] Verify item pickup ownership and prevent duplicate shared pickups.
- [ ] Build a simple world trigger objective on a test map.
- [ ] Add developer diagnostics for state transitions and desynchronisation.

**Exit condition:** two players can complete a real world-trigger objective
together, including a late join and a disconnect, while the server remains
the source of truth.

### 0.3.0 — Campaign feasibility and first playable slice

- [ ] Create an inventory of every original UO single-player campaign mission.
- [ ] Record its map, scripts, objectives, AI, vehicles, triggers, cinematics,
  checkpoints, and dependencies.
- [ ] Compare single-player mission requirements with the multiplayer runtime.
- [ ] Identify which original campaign assets can be read locally without
  copying them into this repository.
- [ ] Select one contained mission segment as the first conversion candidate.
- [ ] Determine whether the multiplayer executable can load the required
  single-player BSP, entity data, and world scripts.
- [ ] If direct loading is impossible, document the smallest legal and
  technically sound adaptation path.
- [ ] Convert one mission segment with one shared objective and one enemy
  encounter.
- [ ] Complete the segment with two players from start to finish.

**Exit condition:** one real campaign segment is playable cooperatively.
A multiplayer map with a custom message does not satisfy this milestone.

### 0.4.0 — Campaign systems

- [ ] Create a reusable mission state machine.
- [ ] Synchronise mission start, briefing completion, objective activation,
  objective completion, failure, checkpoint, and mission end.
- [ ] Convert mission triggers and scripted world events.
- [ ] Adapt friendly squad AI so it can accompany the whole human team.
- [ ] Adapt enemy AI targeting, encounter pacing, reinforcement spawning,
  damage, and death cleanup for multiple human players.
- [ ] Preserve key mission set pieces and scripted sequences.
- [ ] Adapt tank and jeep sequences so players can occupy the intended seats.
- [ ] Handle players entering or leaving a mission area at different times.
- [ ] Add a controlled late-join policy for active missions.
- [ ] Add co-op difficulty tuning only where the original encounter design
  requires it; do not silently change the original difficulty everywhere.

### 0.5.0 — Campaign persistence and session recovery

- [ ] Define a versioned co-op save format.
- [ ] Persist mission ID, objective states, checkpoint, world state that must
  survive reload, and each player's individual progress.
- [ ] Save atomically so an interrupted write cannot corrupt the campaign.
- [ ] Restore a session after a server restart.
- [ ] Reconnect a player to their own state when the session is still active.
- [ ] Define what happens when the host disconnects.
- [ ] Evaluate host migration only after a stable authoritative session model
  exists. A documented dedicated-host model is acceptable as an intermediate
  solution.
- [ ] Test save compatibility across mod updates.

### 0.6.0 — Full campaign conversion

- [ ] Convert each UO campaign mission in order.
- [ ] Verify mission-specific objectives and scripted events.
- [ ] Verify enemy and friendly AI in every converted encounter.
- [ ] Verify unique weapons, vehicles, interactions, and set pieces.
- [ ] Verify checkpoint and mission transition behaviour.
- [ ] Run full playthroughs with two players before expanding the test matrix
  to three and four players.
- [ ] Maintain a mission-by-mission compatibility table; never mark an
  untested mission complete.

### 0.7.0 — Quality, compatibility, and release

- [ ] Test retail UO 1.51 installations from supported distributions.
- [ ] Document any Steam, GOG, or retail-specific installation differences
  only after they have been tested.
- [ ] Test LAN, direct internet connections, and VPN-based LAN connections.
- [ ] Test latency, packet loss, reconnects, and long sessions.
- [ ] Add clean install/uninstall instructions and config validation.
- [ ] Add a readable co-op lobby and objective HUD if the engine interface
  supports them safely.
- [ ] Publish known issues and a compatibility matrix.
- [ ] Package only original project files.
- [ ] Create a release only after the full campaign and save tests are complete.

---

## 5. Test strategy

Use four distinct test levels and report them separately.

1. **Python tests:** packager correctness, archive safety, and source-contract
   assertions. These can run without game files.
2. **GSC compile/load test:** script accepted and loaded by the target
   UO 1.51 multiplayer script VM.
3. **Retail network test:** actual stock UO 1.51 server with two or more
   legitimate clients.
4. **Campaign playthrough:** real single-player campaign segment converted
   and completed cooperatively.

A pass at one level does not imply a pass at the next level.

### 0.1.0 manual test checklist

1. Build with `python tools/build_mod.py`.
2. Run `python -m unittest discover -s tests -v`.
3. Inspect the PK3 and confirm it contains `maps/mp/mp_foy.gsc`.
4. Put the PK3 in a separate mod directory for a legitimate UO 1.51 install.
5. Start the server on `mp_foy` with the mod active.
6. Confirm the callback-install message appears.
7. Connect one client; confirm the squad is waiting for a second player.
8. Connect a second client; confirm both receive the completion message.
9. Confirm stock team/weapon menus still appear normally (the CoDUO wrapper must not consume the stock `begin` event).
10. Connect more clients up to four; check that the objective remains complete.
11. Disconnect one client; confirm the objective pauses for everyone.
12. Confirm normal team/weapon menus and ordinary multiplayer gameplay still
    work.

Do not overwrite retail PK3 files. Do not use proprietary assets from the game
as test fixtures in the repository.

---

## 6. Important technical references

These are research references, not bundled dependencies:

- [United Offensive 1.51 patch notes](https://www.gamefront.com/games/call-of-duty-united-offensive/file/call-of-duty-united-offensive-1-51-patch)
- [UO GSC scripting example: teleporting players](https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/teleporting-players)
- [UO GSC trigger example](https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/sounds-in-coduo)
- [vcod UO 1.51 feature notes](https://github.com/janost/vcod/blob/master/docs/features/uo.md)
- [vcod CoD1/UO GSC language and callback research](https://github.com/janost/vcod/blob/master/docs/research/cod11-gsc-language.md)
- [Open CoD:UO reconstructed multiplayer source](https://github.com/opencoduo/coduomp)
- [United Offensive map and mod tools archive](https://www.gamefront.com/games/call-of-duty-united-offensive/file/call-of-duty-united-offensive-map-and-mod-tools)

The CoD1/UO callback research documents the engine callback names,
`level.callbackPlayerConnect`, `level.callbackPlayerDisconnect`, and the
saved `level.default_Callback*` pointers. The vcod UO notes identify UO 1.51
as protocol 22. These references support the callback approach, but they do
not replace testing our exact script in the retail UO 1.51 script VM.

---

## 7. Repository map

- `README.md` — public project summary and quick start.
- `ROADMAP.md` — this canonical project plan and chat handoff.
- `LICENSE` — MIT terms for original project material only.
- `THIRD_PARTY_NOTICES.md` — external references and licensing boundaries.
- `docs/TECHNICAL_RESEARCH.md` — researched engine and scripting constraints.
- `docs/MOD_STRUCTURE.md` — PK3 layout and build procedure.
- `mod/maps/mp/mp_foy.gsc` — current GSC multiplayer prototype.
- `tools/build_mod.py` — deterministic PK3 packager.
- `tests/test_build_mod.py` — PK3 packager tests.
- `tests/test_gsc_contract.py` — static checks for the prototype's script
  contract. These do not compile GSC.

---

## 8. Handoff instructions for a new chat

When continuing this project in another chat:

1. Open the GitHub repository and read this root `ROADMAP.md` first.
2. Read `docs/TECHNICAL_RESEARCH.md` and `docs/MOD_STRUCTURE.md`.
3. Inspect the latest `main` branch before editing; do not rely on an old
   chat's description of the source.
4. Continue from the current unchecked items under milestone 0.1.0.
5. Keep the final destination unchanged: **a complete 2–4 player cooperative
   version of the original United Offensive single-player campaign**.
6. Preserve stock callbacks and stock multiplayer behaviour.
7. Do not claim UO 1.51 compatibility, campaign support, or passing tests
   unless the corresponding test has actually been run.
8. Do not add GitHub Actions build workflows unless explicitly requested.
9. Do not commit original game assets or third-party source code without
   documented rights and required notices.

**Next concrete task:** validate the new GSC callback wrapper and
`Rally the Squad` objective in a real UO 1.51 multiplayer session, fix any
script/compiler problems, then complete the 0.1.0 acceptance checklist before
starting campaign conversion.
