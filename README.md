# CoDUO-Coop

**A community-made cooperative campaign mod for Call of Duty: United Offensive.**

CoDUO-Coop aims to turn the original single-player campaign into a cooperative experience for **2–4 players**, while preserving the original game's atmosphere, weapons, missions, vehicles, and pacing.

> **Development status: early prototype foundation.**
> The project is not yet a playable co-op mod. The first milestone establishes a safe mod-packaging workflow and a tiny multiplayer-map script that can be used to verify that our PK3 override is loaded.

## Project goals

- Play the United Offensive campaign together.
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
| GSC map-script smoke test for `mp_foy` | Initial prototype |
| Two-player co-op gameplay | Not implemented |
| Campaign mission conversion | Not implemented |
| Enemy AI synchronisation | Not implemented |
| Co-op save / reconnect | Not implemented |

## Build the prototype PK3

Requirements: Python 3.10 or newer. The packager uses only the Python standard library.

```powershell
python tools/build_mod.py
python -m unittest discover -s tests -v
```

The archive is written to:

```text
dist/CoDUO-Coop.pk3
```

The archive contains only files from the repository's `mod/` directory. No original game assets are included.

## First in-game smoke test

The initial script is `mod/maps/mp/mp_foy.gsc`. It is deliberately small: its only purpose is to show a message when the map script is loaded. It does **not** implement co-op gameplay yet.

A community UO scripting tutorial documents map-specific scripts under `maps/mp/<mapname>.gsc` and the use of `iprintlnbold`. The tutorial also notes that PK3 load order matters when overriding a map script. See [the map-script tutorial](https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/force316-radios-via-script).

For an isolated test, place the generated PK3 in a separate UO mod directory and select that directory through the game's `fs_game` setting. Do not overwrite or modify the original game archives. The exact launch procedure still needs validation against the user's retail installation and patch level.

## Technical direction

The first gameplay experiment will use a known United Offensive multiplayer map as a controlled test environment. We will first prove that a server can maintain shared objective state for two real players. Only after that works will we tackle single-player campaign maps and mission scripting.

Useful technical references:

- [Official United Offensive map and mod tools archive](https://www.gamefront.com/games/call-of-duty/file/call-of-duty-united-offensive-map-and-mod-tools)
- [United Offensive GSC scripting example](https://www.moddb.com/games/call-of-duty-united-offensive/tutorials/teleporting-players)
- [Open CoD:UO](https://github.com/opencoduo/coduomp) — a separate reconstructed multiplayer source project; referenced for research, not included here.
- [vcod](https://github.com/janost/vcod) — a separate Rust implementation of several Call of Duty multiplayer protocols, including UO; referenced for research, not included here.

See [Technical Research](docs/TECHNICAL_RESEARCH.md), [Mod Structure](docs/MOD_STRUCTURE.md), and the [Roadmap](docs/ROADMAP.md).

## Legal and project boundary

This is an independent fan project and is not affiliated with or endorsed by Activision or the Call of Duty developers. Call of Duty and United Offensive are trademarks of their respective owners.

You must own a legitimate copy of the game to use the mod. This repository does not distribute game executables, original assets, retail source code, or copyrighted map data. The MIT license applies only to original material authored in this repository; see [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
