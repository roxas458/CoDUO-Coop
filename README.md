# CoDUO-Coop

**A community-made cooperative campaign mod for Call of Duty: United Offensive.**

The final goal is a complete **2–4 player co-op version of the original
single-player campaign**. Players will share mission progress, objectives,
encounters, and scripted events while keeping their own health, weapons,
ammunition, inventory, and player state.

> **Development status: 0.1.1 source hardening complete; retail validation pending.**
> The current test is a multiplayer callback and shared-objective slice on
> `mp_foy`. It is not yet a playable co-op campaign.

## Project goals

- Play the original United Offensive campaign together.
- Support two to four human players.
- Keep each player's movement, weapons, health, and inventory independent.
- Synchronise mission objectives and important world events.
- Keep enemies and scripted encounters authoritative on the server.
- Support reconnecting and restoring a session where the engine permits it.
- Support LAN and internet sessions, including VPN-based LAN tools.
- Avoid redistributing original game files, maps, sounds, models, or executables.

## Current implementation

| Component | Status |
| --- | --- |
| Deterministic PK3 packager | Implemented |
| Local stock-map patching | Implemented |
| Stock `mp_foy` map logic preserved by builder | Implemented |
| GSC source-contract tests | Added |
| Connect/disconnect callback wrappers | Implemented in source |
| Callback install timeout and fail-closed path | Implemented in source |
| Duplicate-connect guard and disconnect underflow guard | Implemented in source |
| Per-player late-join objective message | Implemented in source |
| Shared `Rally the Squad` objective | Implemented in source |
| Retail UO 1.51 GSC compile/load test | Not yet performed |
| Two-client retail server test | Not yet performed |
| Campaign mission conversion | Not started |
| Enemy AI synchronisation | Not started |
| Co-op campaign saves / reconnect | Not started |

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

## First in-game test

The CoDUO module is `mod/maps/mp/_coduo_coop.gsc`. The build tool injects
`level thread maps\\mp\\_coduo_coop::main();` into the existing stock
`maps/mp/mp_foy.gsc`. This preserves the map's original setup, including
its original effects, vehicle, and layout functions; the repository no
longer replaces the stock map script with a reduced custom file.

The module wraps the stock multiplayer connect/disconnect callbacks, counts
each incoming connection once, forwards to the original handlers, and updates
the server-owned `Rally the Squad` test objective. The objective completes
when two connections reach the gametype callback and pauses if the count falls
below two. A joining player receives the current objective state privately.

The counter currently tracks connections at callback entry, not proof that a
client has fully spawned. That distinction remains part of the next lifecycle
milestone. GSC compilation and multiplayer behaviour still need validation
on retail UO 1.51.

For an isolated test, place the generated PK3 in a separate UO mod directory
and select that directory through the game's `fs_game` setting. Keep the
original game archives untouched. Do not redistribute the generated PK3.

## Technical direction

We start with GSC and the stock UO multiplayer runtime. We will add native
engine code only if testing proves that the required campaign features cannot
be implemented reliably through the script VM.

Useful technical references:

- [United Offensive 1.51 patch notes](https://www.gamefront.com/games/call-of-duty-united-offensive/file/call-of-duty-united-offensive-1-51-patch)
- [United Offensive GSC scripting example](https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/teleporting-players)
- [vcod — UO 1.51 feature notes](https://github.com/janost/vcod/blob/master/docs/features/uo.md)
- [vcod — GSC language and callback research](https://github.com/janost/vcod/blob/master/docs/research/cod11-gsc-language.md)
- [Open CoD:UO](https://github.com/opencoduo/coduomp) — a separate reconstructed multiplayer source project; referenced for research, not included here.

See the canonical [ROADMAP](ROADMAP.md) for the complete co-op vision,
milestones, compatibility gates, and cross-chat handoff. See [Technical
Research](docs/TECHNICAL_RESEARCH.md) and [Mod Structure](docs/MOD_STRUCTURE.md)
for implementation details.

## Legal and project boundary

This is an independent fan project and is not affiliated with or endorsed by
Activision or the Call of Duty developers. Call of Duty and United Offensive
are trademarks of their respective owners.

You must own a legitimate copy of the game to use the mod. This repository
does not distribute game executables, original assets, retail source code, or
copyrighted map data. The MIT license applies only to original material
authored in this repository; see [LICENSE](LICENSE) and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
