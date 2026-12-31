# CoDUO-Coop

**An independent co-op campaign project for Call of Duty: United Offensive.**

The final goal is a complete **2–4 player co-op version of the original
single-player campaign**. Players will share mission progress, objectives,
encounters, and scripted events while keeping their own health, weapons,
ammunition, inventory, and player state.

> **Development status: the 0.2.0 module startup and first player-registration message have been observed in the user's local game; multi-client validation remains pending.**
> The `mp_foy` prototype is still a systems test, not a playable campaign
> conversion. The 0.3.0 groundwork adds a local metadata-only campaign-script
> inventory tool.

## Project goals

- Play the original United Offensive campaign together.
- Support two to four human players.
- Keep each player's movement, health, weapons, ammunition, and inventory independent.
- Synchronise mission objectives and important world events from the server.
- Keep enemies and scripted encounters authoritative on the server.
- Support reconnecting and restoring a session where the engine permits it.
- Support LAN and internet sessions, including VPN-based LAN tools.
- Avoid redistributing original game files, maps, sounds, models, or executables.

## Current implementation

| Component | Status |
| --- | --- |
| Deterministic PK3 packager | Implemented |
| User-supplied stock-map patching | Implemented |
| Stock `mp_foy` map logic preserved by builder | Implemented |
| Connect/disconnect callback wrappers | Implemented in source |
| Bounded callback installer / fail-closed path | Implemented in source |
| Per-connection player IDs and server-side roster | Implemented in source |
| Player lifecycle: connected, begun, spawned, alive, dead, spectator | Source implementation; first player registration observed, detailed state snapshots pending |
| Individual health, weapon, inventory-slot and ammo snapshots | Implemented in source |
| Versioned shared objective state and event sequence | Implemented in source |
| Private late-join objective replay | Implemented in source |
| `mp_foy` flag interaction requiring two distinct players | Implemented in source |
| `mp_foy` belltower damage event observer | Implemented in source |
| Shared item-pickup ownership / duplicate prevention | Not implemented |
| GSC module startup and first player registration | Observed by user in a one-client local session; exact game patch/build not recorded |
| Two-client shared objective completion | Not tested |
| Detailed player snapshots, late join and disconnect recovery | Not tested |
| Belltower observer coexistence with stock damage thread | Not tested |
| Local PK3/IWD campaign metadata inspector | Implemented; full-install scan pending |
| Full single-player campaign inventory | Pending local scan |
| Campaign mission conversion / enemy AI synchronisation | Not started |
| Co-op campaign saves / reconnect | Not started |

See [`ROADMAP.md`](ROADMAP.md) for milestones and the exact validation gates.

## Campaign source inventory

The read-only inspector scans the user's local `.pk3` and `.iwd` archives and
reports map GSC paths, likely function names, script references, entity
targetnames, and event names. It does not write GSC source or game assets.

```powershell
python tools/inspect_campaign.py --game-root "C:\Games\Call of Duty + United Offensive" --output "$env:USERPROFILE\Desktop\CoDUO-campaign-inventory.md"
```

Review the generated report before selecting a first single-player mission
segment. See [Campaign Feasibility 0.3](docs/CAMPAIGN_FEASIBILITY_0.3.md)
and the [Mission Audit Template](docs/MISSION_AUDIT_TEMPLATE.md).

## Build a local UO test PK3

Requirements: Python 3.10 or newer. The packager uses only the Python
standard library.

The builder must receive the **user's own UO PK3 archive containing
`maps/mp/mp_foy.gsc`**. It extracts that map script in memory, verifies that
it resembles the stock `mp_foy` script, injects one call to the CoDUO module
inside its existing `main()`, and packages the patched map script beside
`_coduo_coop.gsc`.

```powershell
python tools/build_mod.py --stock-pk3 "C:\Path\To\United Offensive\uo\pak5.pk3"
python -m unittest discover -s tests -v
```

The example path is illustrative. Use the actual PK3 from your installation;
the builder checks that it contains the required map script. Output:

```text
dist/CoDUO-Coop.pk3
```

**Important:** this generated test PK3 contains a patched copy of the user's
original map script. It is for local testing only and must not be uploaded,
shared, or redistributed. The repository stores only our own module and
patching tool; each tester builds from their own lawful game installation.

## 0.2.0 gameplay slice

The module is `mod/maps/mp/_coduo_coop.gsc`. It wraps the stock connect and
disconnect callbacks and keeps a separate profile on each player entity.
Profiles snapshot health, team, position, current weapon, and the weapon,
reserve-ammo, and clip-ammo values for UO weapon slots. These snapshots are
not merged into a shared inventory; the game remains responsible for each
player's actual weapon state.

The shared objective `foy_rally` uses explicit `hidden`, `active`, `completed`,
`failed`, and `paused` states with a monotonically increasing version. The
prototype uses the stock **Domination (`g_gametype dom`)** rules on `mp_foy`
to exercise that map-defined flag trigger. Once two players are connected,
the objective becomes active. Two different living players must enter the
existing `flag1` capture trigger to complete it. This is a systems test, not
the final campaign game mode.
An unfinished interaction is removed when that player disconnects.

The module also observes the existing `belltower_damage` trigger and emits a
one-shot, sequenced co-op event when the tower is hit. The stock map's own
belltower response remains in place. Both observers are attached only after
the stock map and gametype callback setup have run.

These are source-level features, not a claim of confirmed retail behaviour.
The lifecycle fields, weapon-slot getters, multiple trigger listeners, script
compilation, map load order, and two-client behaviour must still be verified
against the user's UO 1.51 installation.

## Technical direction

We start with GSC and the stock UO multiplayer runtime. We will add native
engine code only if testing proves that the required campaign features cannot
be implemented reliably through the script VM.

Useful technical references:

- [United Offensive 1.51 patch notes](https://www.gamefront.com/games/call-of-duty-united-offensive/file/call-of-duty-united-offensive-1-51-patch)
- [United Offensive GSC trigger example](https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/sounds-in-coduo)
- [United Offensive `mp_foy.gsc` research archive](https://github.com/nonsensation/CoDScriptArchive/blob/967f813108564cb8931edeb0d282a27288215fc8/CoD-UO/maps/mp/mp_foy.gsc)
- [vcod — UO 1.51 feature notes](https://github.com/janost/vcod/blob/master/docs/features/uo.md)
- [vcod — UO GSC object model research](https://github.com/janost/vcod/blob/master/docs/research/cod11-gsc-object-model.md)
- [vcod — GSC language and callback research](https://github.com/janost/vcod/blob/master/docs/research/cod11-gsc-language.md)
- [Open CoD:UO](https://github.com/opencoduo/coduomp) — a separate reconstructed multiplayer source project; referenced for research, not included here.

See [Technical Research](docs/TECHNICAL_RESEARCH.md),
[Mod Structure](docs/MOD_STRUCTURE.md), and
[Co-op gameplay 0.2.0](docs/COOP_GAMEPLAY_0.2.md) for implementation details.

## Legal and project boundary

This is an independent fan project and is not affiliated with or endorsed by
Activision or the Call of Duty developers. Call of Duty and United Offensive
are trademarks of their respective owners.

You must own a legitimate copy of the game to use the mod. This repository
does not distribute game executables, original assets, retail source code, or
copyrighted map data. The MIT license applies only to original material
authored in this repository; see [LICENSE](LICENSE) and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).