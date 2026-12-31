# Co-op gameplay foundation — 0.2.0

**Status:** source implementation added; retail UO 1.51 compile and runtime
validation remain open.

## Design boundary

The server owns the roster, objective states, objective versions, and co-op
event sequence. A player profile belongs to one player entity. Health,
position, team, weapon slots, reserve ammunition, and clip ammunition are
captured per player and are never copied into a squad-wide inventory.

The code uses the stock multiplayer runtime. It wraps only the connect and
disconnect callbacks. It does not replace stock damage, death, team,
weapon-menu, or spawn callbacks, and does not add another begin waiter.

## Player roster and identity

Each accepted connection receives a monotonically increasing ID for the
current map/session. The roster stores connected player entities, and each
entity holds a separate coop_profile struct.

The lifecycle observer tracks:

- connected: the stock connect callback reached CoDUO and registered the player.
- begun: the stock connect flow has assigned a team in pers.
- spawned: stock session state is playing, but positive health has not yet been observed.
- alive: stock session state is playing and health is positive.
- dead: stock session state is dead.
- spectator: stock session state is spectator after a team value exists.
- disconnected: the disconnect wrapper removed the entity from the roster.

The observer polls stock state and captures snapshots every 0.25 seconds.
The exact order of pers, sessionstate, and health changes must be checked
on retail 1.51. IDs are per connection, not permanent cross-session account
identifiers.

## Individual character snapshots

Each profile records the player's session ID, name, life state, team,
health, world position, and current weapon. It also records weapon inventory
by slot, reserve ammunition, and clip ammunition.

The tracked United Offensive slot names are primary, primaryb, pistol,
grenade, smokegrenade, satchel, and binocular. These are read-only
snapshots; the engine remains the authority for actual weapon ownership and
ammunition. No player receives another player's inventory.

The script uses the player methods getcurrentweapon, getWeaponSlotWeapon,
getWeaponSlotAmmo, and getWeaponSlotClipAmmo. The vcod research documents
the corresponding player methods and UO weapon-slot additions. Exact method
calls must still be compiled and exercised on the target retail UO 1.51 build.

## Shared objective state machine

The first objective is foy_rally, initialised as hidden. When fewer than
two connections are registered it is paused; with two or more, it becomes
active. It becomes completed after two distinct registered, living
players enter the first mp_foy flag capture trigger.

The prototype uses stock Domination (g_gametype dom) because that gametype
initialises the map-defined flag capture triggers. This is only a way to
exercise a real map interaction; the eventual campaign mod is not intended
to depend on Domination rules.

failed is a supported state for later mission logic but is not currently
entered by this test objective. Each objective transition increments
level.coop_objective_version, and the objective stores that version.
Duplicate writes of the same state are ignored.

The general event broadcaster increments level.coop_event_sequence and
keeps the most recent event ID/message. A joining player receives a private
replay of the current objective version and most recent event. The current
implementation does not include a client-side packet receiver that rejects
stale network messages; the version/sequence is server-side ordering metadata
and replay state only.

## First map interactions and event

The stock UO mp_foy.gsc reference contains these existing map entities:

- flag1, configured by the map as a flag capture trigger;
- belltower_damage, observed by the original map's belltower damage thread.

CoDUO adds observers after stock map and gametype callbacks have been
initialised:

1. Two distinct players entering flag1 complete the shared foy_rally
   objective. A player's repeat touches do not count twice.
2. If a participant disconnects before completion, their unfinished
   interaction credit is removed so another player can take their place.
3. belltower_damage emits a one-shot sequenced co-op event. The original
   stock map thread still performs its radius-damage response.

The observers use existing map entities. No retail map script, BSP, or other
copyrighted game file is included in this repository. No new map entity is
fabricated, and no stock map function is replaced.

## Known limits in 0.2.0

- The target remains two to four players; the four-client server limit is not enforced by this GSC module.
- The roster counts accepted connect callbacks; the lifecycle observer separately tracks stock states.
- The first interaction and belltower event are specific to mp_foy; this is not a campaign mission conversion.
- The belltower event observer and stock damage observer both listen to the same trigger notify. Multiple-listener behaviour must be confirmed on retail UO 1.51.
- Shared pickup ownership and duplicate pickup prevention are not implemented.
- There is no campaign save, reconnect restoration, AI squad synchronisation, or converted single-player mission yet.
- The module has not been compiled or run in a retail game. Static tests only validate source contracts.

## Manual 0.2.0 validation checklist

1. Build the local PK3 from the user's own UO archive, then run all Python tests. Do not share the generated PK3.
2. Start the UO 1.51 multiplayer test on mp_foy with stock Domination (g_gametype dom); confirm stock map setup, vehicle threads, flags, and belltower still work.
3. Confirm callback installation and unique player IDs for two clients.
4. Verify each player's health, current weapon, inventory, reserve ammo, and clip ammo remain individual after firing, reloading, weapon switching, death, and respawn.
5. Verify the lifecycle sequence for connect, begin, spawn, death, respawn, spectator, and disconnect.
6. Have player one enter flag1; confirm the objective remains active.
7. Have player two enter flag1; confirm one completion transition and a single completion event.
8. Repeat with third/fourth players and with repeated touches by one player.
9. Disconnect a participant after one rally interaction; confirm the credit is removed and a replacement can complete the target.
10. Damage the belltower; verify the CoDUO event occurs once and the original radius-damage response still runs.
11. Join late and confirm the joining player receives the latest objective version and event privately.
12. Repeat with stock clients and confirm team/weapon menus and ordinary multiplayer behaviour remain unchanged.

## Research references

- Stock United Offensive mp_foy.gsc research copy:
  https://github.com/nonsensation/CoDScriptArchive/blob/967f813108564cb8931edeb0d282a27288215fc8/CoD-UO/maps/mp/mp_foy.gsc
- Stock Domination flag trigger script:
  https://github.com/nonsensation/CoDScriptArchive/blob/967f813108564cb8931edeb0d282a27288215fc8/CoD-UO/maps/mp/gametypes/dom.gsc
- UO GSC trigger scripting example:
  https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/sounds-in-coduo
- vcod UO player and entity object-model research:
  https://github.com/janost/vcod/blob/master/docs/research/cod11-gsc-object-model.md
- vcod United Offensive differences and weapon-slot research:
  https://github.com/janost/vcod/blob/master/docs/research/coduo-diff.md


## User-observed smoke check

The user reported seeing the CoDUO-Coop startup messages and
`soldier joined the co-op session` in a local one-client game session. Record
this as a successful startup/first-registration observation only. The user
chose not to start a second client, so shared objective activation and
completion remain untested. This observation does not satisfy the 0.2.0
two-client acceptance condition.
