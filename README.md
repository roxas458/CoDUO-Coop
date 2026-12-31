# CoDUO-Coop

**A community-made cooperative campaign mod for Call of Duty: United Offensive.**

The final goal is a complete **2–4 player co-op version of the original
single-player campaign**. Players will share mission progress, objectives,
encounters, and scripted events while keeping their own health, weapons,
ammunition, inventory, and player state.

> **Development status: 0.1.0 prototype source added; retail validation pending.**
> The current build is a multiplayer callback and shared-objective test on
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
| Packager unit tests | Implemented |
| Source-contract tests for GSC callbacks | Added |
| `mp_foy` map-script entry point | Implemented |
| Stock connect/disconnect callback forwarding | Implemented in source |
| Player registration at connect-callback entry | Implemented in source |
| Shared `Rally the Squad` objective | Implemented in source |
| GSC compilation on retail UO 1.51 | Not yet verified |
| Two-client retail server test | Not yet performed |
| Campaign mission conversion | Not started |
| Enemy AI synchronisation | Not started |
| Co-op campaign saves / reconnect | Not started |

## Build and test the prototype PK3

Requirements: Python 3.10 or newer. The packager uses only the Python
standard library.

```powershell
python tools/build_mod.py
python -m unittest discover -s tests -v
```

The archive is written to:

```text
dist/CoDUO-Coop.pk3
```

The archive contains only files from the repository's `mod/` directory. No
original game assets are included.

## First in-game test

The current script is `mod/maps/mp/mp_foy.gsc`. It wraps the stock multiplayer
connect/disconnect callbacks, registers each incoming connection once, and
completes a shared test objective when two connections reach the callback. If
the count drops below two, the objective is paused again. It does not add a
second waiter for the stock `begin` event, so the original handler retains
control of team and weapon menus.

The counter currently tracks connections at callback entry, not proof that a
client has fully spawned. That distinction will be added to the lifecycle
system after the retail callback behaviour has been tested.

This test is designed to verify the server-side player lifecycle and shared
objective state. It does not add campaign AI, campaign missions, or a full
co-op user interface.

For an isolated test, place the generated PK3 in a separate UO mod directory
and select that directory through the game's `fs_game` setting. Do not
overwrite or modify the original game archives. The exact launch procedure
still needs validation against a retail UO 1.51 installation.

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
