# CoDUO-Coop — Project Roadmap and Handoff

**Last updated:** 2026-12-31  
**Repository:** https://github.com/roxas458/CoDUO-Coop  
**Default branch:** `main`  
**Current milestone:** 0.3.0 — Campaign feasibility groundwork  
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
        └── _coduo_coop.gsc
```

The test map is `mp_foy`. Its original UO installation already contains a
substantial `maps/mp/mp_foy.gsc` with map setup, FX, vehicle threads, and
layout logic. We must not replace that file with a reduced custom script.

The local PK3 builder reads the user's own stock map script from the PK3 passed
through `--stock-pk3`, verifies stock map markers, injects a call to
`maps\mp\_coduo_coop::main()` into the existing map `main()`, and packages
the patched script beside our separate module. The stock script is not stored
in the repository. The generated PK3 contains the user's game script and is
for local testing only; it must not be redistributed.

### Current script flow

1. The build tool reads maps/mp/mp_foy.gsc from the user's own UO PK3.
2. It validates the map's main(), _load::main(), and layout_images() markers
   before patching, then injects one module call without replacing stock logic.
3. The module waits at most 10 seconds for the gametype's saved connect and
   disconnect callbacks; it fails closed if they are missing.
4. It wraps only connect/disconnect and forwards to each saved stock handler.
   Stock team selection, weapon menus, damage, death, and spawn handlers are
   not replaced.
5. Every accepted connection receives a monotonically increasing session ID
   and an individual profile stored on that player's entity.
6. A lifecycle observer tracks connected, begun, spawned, alive, dead, and
   spectator states from stock player fields, and snapshots that player's
   health, position, weapon slots, reserve ammo, and clip ammo.
7. The server owns the foy_rally objective, its hidden/active/completed/failed/
   paused states, objective version, and ordered event sequence.
8. Late joiners receive the current objective version and latest event
   privately. The server broadcasts objective transitions and one-shot events.
9. The Foy flag observer and belltower observer are attached only after the
   stock callback setup. They use map entities already present in mp_foy.
10. The prototype flag test uses stock Domination (g_gametype dom) to initialise
    the existing flag trigger. This is a systems test, not the final campaign
    game mode. The original belltower thread retains its radius-damage work.

The roster measures connections reaching the gametype callback. The lifecycle
observer separately infers begun/spawned/alive/dead/spectator states from stock
fields; it does not add another begin waiter. Exact lifecycle timing and
weapon-slot method availability still require a retail UO 1.51 test.

### Current 0.2.0 gameplay slice

The first gameplay objective is **Rally at the First Flag** on mp_foy. Two
different registered, living players must enter the existing flag1 capture
trigger. The objective moves to active when the squad has at least two
registered connections and completes after two unique interactions. A
participant's unfinished contribution is removed when they disconnect.

The map also has an existing belltower_damage trigger. CoDUO observes its
trigger notification and emits one deduplicated co-op event while the original
stock map thread remains responsible for the radiusDamage response.

The server stores per-player profiles separately from the shared mission
state. These are source-level snapshots and event/state contracts; the
module has not yet been compiled or run in the retail game. Shared pickup
ownership, campaign AI, save/reconnect, mission conversion, and four-player
admission enforcement are still future work.

### Current implementation status

| Component | Status |
| --- | --- |
| Deterministic PK3 packager and stock-map patcher | Implemented |
| Stock mp_foy map logic preserved by local builder | Implemented |
| Atomic PK3 output and CRC validation | Implemented |
| Existing builder/GSC tests | 32 passed in the previous validation run (10 builder, 22 GSC source-contract) |
| New campaign-inspector tests | 9 passed locally; full combined suite not yet run |
| Local PK3/IWD campaign metadata inspector | Implemented; full-install inventory pending |
| One-client runtime smoke | User observed module startup and the player-join message; two-client behaviour remains untested |
| Separate _coduo_coop.gsc module | Implemented |
| Bounded callback installer / fail-closed path | Implemented in source |
| Individual per-connection roster and stable session IDs | Implemented in source |
| Player lifecycle states and individual health/weapon/ammo snapshots | Implemented in source |
| Versioned shared objective state and private late-join replay | Implemented in source |
| Existing mp_foy flag interaction and belltower event observers | Implemented in source |
| Retail UO 1.51 GSC compile/load | Startup and first player registration observed by the user; exact executable build and full feature coverage still need recording |
| Retail two-client objective and individual-state test | Not yet performed |
| Late-join/disconnect and three/four-client tests | Not yet performed |
| Shared item-pickup ownership / duplicate prevention | Not implemented |
| Four-player limit enforcement | Not implemented |
| Campaign map conversion / AI synchronisation | Not started |
| Shared campaign saves / reconnect | Not started |

**Important:** a GitHub commit containing GSC code is not proof that the retail
1.51 script compiler accepts it or that a stock server loads it. The next
milestone gate is an actual UO 1.51 test. The 32 Python tests validate builder
fixtures and source contracts only; they do not compile GSC or run the game.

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

**Status: source hardening and local tests complete; retail validation pending**

- [x] Identify the original `mp_foy.gsc` and stop replacing it with a
  reduced custom map script.
- [x] Move co-op logic into the separate `_coduo_coop.gsc` module.
- [x] Add a local patcher that preserves the user's stock map script and
  injects only one module call.
- [x] Validate the expected stock-map markers before patching.
- [x] Make entry-point injection idempotent.
- [x] Write PK3 output to a temporary file, validate CRC/content, then
  atomically replace the output.
- [x] Make callback installation bounded (10 seconds) and fail closed.
- [x] Make connect registration idempotent.
- [x] Guard disconnect bookkeeping against duplicate decrement and underflow.
- [x] Send late-join objective state privately to the joining player.
- [x] Keep stock `begin` waiting and stock team/weapon menus untouched.
- [x] Add regression tests for stock map preservation and failure cases.
- [x] Run all 19 Python tests successfully on a local mirror with a synthetic
  stock-map fixture.
- [ ] Build from the user's actual UO 1.51 PK3 containing
  `maps/mp/mp_foy.gsc`.
- [ ] Compile/load the patched scripts in retail UO 1.51.
- [ ] Confirm original map setup, FX, vehicle, and layout behaviour still work.
- [ ] Confirm team/weapon menus and ordinary multiplayer behaviour still work.
- [ ] Test one client waiting, two clients completing the objective, and
  disconnect returning it to waiting.
- [ ] Test reconnect, map restart/rotation, and disconnect-before-`begin`.
- [ ] Test two, three, and four retail clients.
- [ ] Test with stock UO 1.51 clients that have no custom client code.

**Exit condition:** the preserved stock map loads without regressions, two
retail clients observe the same server-owned objective state, reconnect and
disconnect behaviour is stable, and the same test passes with three and four
clients. No campaign support is claimed at this milestone.

### 0.2.0 — Co-op gameplay foundation

**Status: source foundation implemented; module startup and first-player registration observed in one local game session; shared-objective and multi-client validation pending**

- [x] Define a reusable server-side player roster with monotonically increasing per-connection IDs.
- [x] Separate connected, begun, spawned, alive, dead, and spectator states using stock player lifecycle fields.
- [x] Capture each player's health, position, team, current weapon, weapon slots, reserve ammunition, and clip ammunition in a distinct profile.
- [x] Define objective identifiers and explicit states: hidden, active, completed, failed, and paused.
- [x] Add server-side objective activation/completion events and private late-join state replay.
- [x] Add a monotonic server-side objective version and event sequence.
- [x] Add source-level death, respawn, and disconnect bookkeeping while preserving stock lifecycle callbacks.
- [ ] Verify item pickup ownership and prevent duplicate shared pickups.
- [x] Add a real map interaction using the existing mp_foy flag1 capture trigger (test with stock Domination, g_gametype dom).
- [x] Add a one-shot co-op event observer for the existing belltower_damage trigger.
- [x] Add source-contract tests and diagnostics for objective/event transitions.
- [x] Observe the module entry point and first player-registration message in the user's local one-client game session (exact patch/build identity not recorded).
- [ ] Verify all remaining GSC calls, weapon-slot getters, trigger observers, and lifecycle behaviour against the target retail UO 1.51 runtime.
- [ ] Verify individual player profile snapshots against real client health, weapons, and ammunition.
- [ ] Complete foy_rally with two retail clients entering the flag1 trigger.
- [ ] Verify late join, repeated trigger entry, disconnect, and replacement-player flows.
- [ ] Verify the belltower observer does not interfere with the stock radius-damage thread.
- [ ] Repeat tests with three/four clients and unmodified stock clients.

The current implementation stores authoritative objective and event versions on
the server and replays the latest values to a joining client. It does not yet
include a custom client-side packet receiver that rejects stale updates.
The first interaction depends on the stock Domination gametype to initialise
the existing Foy flag trigger; this is only a test harness for shared
interaction logic, not the intended campaign mode.

**Exit condition:** two retail UO 1.51 clients complete a real world-trigger
objective together, each player's state remains independent, and a late join
and disconnect do not desynchronise the session. Stock map events must remain
intact. Static Python tests alone do not satisfy this gate.

### 0.3.0 — Campaign feasibility and first playable slice

**Status: metadata-only inspection tooling implemented; full local campaign inventory and mission feasibility review pending**

- [x] Add a read-only inspector for local PK3/IWD archives that reports map GSC metadata without extracting or publishing retail source.
- [x] Detect likely function definitions, namespaced script references, map entity targetnames, and script event names.
- [x] Merge duplicate script paths across archives and report unreadable archive warnings.
- [x] Add a reusable per-mission audit template.
- [ ] Run the inspector against the user's complete United Offensive installation.
- [ ] Review all single-player map script candidates and identify mission entry points and shared helper dependencies.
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

### 0.1.1 manual compatibility checklist

1. Build from the user's own PK3 containing `maps/mp/mp_foy.gsc`:
   `python tools/build_mod.py --stock-pk3 "<path-to-stock-uo-pk3>"`.
2. Run `python -m unittest discover -s tests -v`.
3. Inspect the PK3 and confirm it contains both
   `maps/mp/mp_foy.gsc` (the patched stock script) and
   `maps/mp/_coduo_coop.gsc`.
4. Confirm the patched map script still contains the original stock map
   setup calls and only adds the CoDUO module invocation.
5. Put the PK3 in a separate mod directory for a legitimate UO 1.51 install.
6. Start the server on `mp_foy` with the mod active.
7. Confirm the callback installer reports success. Also test a missing callback
   setup to confirm the bounded fail-closed diagnostic.
8. Connect one client and confirm the private joining-player message says
   the squad is waiting for a second player.
9. Connect a second client and confirm the objective-complete transition is
   broadcast to both players.
10. Connect third and fourth clients; confirm the objective remains complete
    and new joiners receive its current state without replacing stock menus.
11. Disconnect one player and confirm the objective returns to waiting.
12. Reconnect that player and confirm the count returns to two without
    duplicate registration.
13. Test disconnect before `begin`, map restart, and map rotation.
14. Confirm original `mp_foy` FX, tank/jeep/tree threads, base movement, and
    layout setup still work.
15. Confirm standard team selection, weapon selection, damage, death, and
    stock client connectivity remain intact.

The generated local test PK3 includes a patched copy of the user's stock map
script and is not redistributable. Each tester must build from their own
legitimate game archive.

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
- `docs/COOP_GAMEPLAY_0.2.md` — 0.2.0 player, objective, and event systems.
- `docs/CAMPAIGN_FEASIBILITY_0.3.md` — local inventory workflow and limits.
- `docs/MISSION_AUDIT_TEMPLATE.md` — per-mission feasibility worksheet.
- `mod/maps/mp/_coduo_coop.gsc` — current GSC multiplayer module.
- `tools/build_mod.py` — deterministic PK3 packager.
- `tools/inspect_campaign.py` — metadata-only local campaign-script inspector.
- `tests/test_build_mod.py` — PK3 packager tests.
- `tests/test_campaign_inspector.py` — local archive inventory tests.
- `tests/test_gsc_contract.py` — static checks for the prototype's script
  contract. These do not compile GSC.

---

## 8. Handoff instructions for a new chat

When continuing this project in another chat:

1. Open the GitHub repository and read this root `ROADMAP.md` first.
2. Read `docs/TECHNICAL_RESEARCH.md` and `docs/MOD_STRUCTURE.md`.
3. Inspect the latest `main` branch before editing; do not rely on an old
   chat's description of the source.
4. Continue campaign-feasibility work under milestone 0.3.0 while keeping the 0.2.0 two-client acceptance gate open. Do not mark 0.2.0 complete based only on the one-client smoke observation.
5. Keep the final destination unchanged: **a complete 2–4 player cooperative
   version of the original United Offensive single-player campaign**.
6. Preserve stock callbacks and stock multiplayer behaviour.
7. Do not claim UO 1.51 compatibility, campaign support, or passing tests
   unless the corresponding test has actually been run.
8. Do not add GitHub Actions build workflows unless explicitly requested.
9. Do not commit original game assets or third-party source code without
   documented rights and required notices.

**Next concrete task:** run `tools/inspect_campaign.py` against the user's
complete United Offensive installation and review the metadata-only report.
Use it to map the single-player mission scripts and shared dependencies, then
select one contained segment for a feasibility audit. Keep the two-client
0.2.0 shared-objective test open; the observed single-client startup does not
satisfy that milestone's exit condition.
