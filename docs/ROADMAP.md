# Development Roadmap

The roadmap separates a small, testable multiplayer proof of concept from the
much larger task of converting the single-player campaign.

## 0.0 — Repository and packaging foundation

- [x] Establish the repository and legal boundary.
- [x] Add a deterministic PK3 packager using the Python standard library.
- [x] Add unit tests for packaging, archive paths, and symlink rejection.
- [x] Add a map-script smoke test for a known UO multiplayer map.
- [ ] Verify the archive and script in a real United Offensive 1.51 installation.

## 0.1 — Two-player server-side prototype

- [ ] Confirm the script load order on a clean UO installation.
- [ ] Verify two human clients can join the same test session.
- [ ] Track connected players and late joins without relying on client-side state.
- [ ] Create one shared objective with server-authoritative completion state.
- [ ] Ensure disconnecting one player does not reset the other player's session.
- [ ] Test retail server/client compatibility before using alternative engines.

**Exit condition:** two players can join, see the same objective state, and
complete one simple objective in the same match.

## 0.2 — Co-op gameplay foundation

- [ ] Define player roles and per-player state.
- [ ] Define shared mission state and objective transitions.
- [ ] Implement reliable handling of death, respawn, and player disconnects.
- [ ] Verify weapon, ammo, health, and pickup ownership remain consistent.
- [ ] Add basic revive / recovery rules only after the engine's supported
  player-state operations have been verified.
- [ ] Add diagnostics for desynchronisation and invalid mission transitions.

## 0.3 — Campaign conversion research

- [ ] Inventory the original UO single-player missions and their script
  dependencies without copying game assets into this repository.
- [ ] Identify which mission systems exist only in the single-player
  executable or script VM.
- [ ] Select one small mission segment for a controlled conversion test.
- [ ] Determine whether the original BSP/entity data can be loaded by the
  multiplayer runtime or must be adapted.
- [ ] Rebuild mission objectives and encounter flow using lawful local game
  files and original project scripts.

**Exit condition:** one short campaign section is playable by two players
from start to finish.

## 0.4 — Campaign systems

- [ ] Synchronise mission phases, triggers, checkpoints, and scripted events.
- [ ] Adapt squad encounters and enemy behaviour for multiple human players.
- [ ] Preserve vehicle sequences and mission-specific interactions where
  technically possible.
- [ ] Add host migration or a documented host-authoritative reconnect model.
- [ ] Add campaign progress persistence and recovery from interrupted sessions.

## 0.5 — Release preparation

- [ ] Validate supported UO patch versions and game distributions.
- [ ] Test LAN, internet, and VPN-based connectivity.
- [ ] Add a clean installer/uninstaller and configuration validation.
- [ ] Publish compatibility notes, known limitations, and checksums.
- [ ] Package only original project code and mod files; never include retail
  game data.

## Non-goals

- Redistributing the game or its assets.
- Replacing the original game with an unauthorised repack.
- Claiming full campaign support before every mission has been tested.
- Treating a networked deathmatch session as proof of campaign co-op.
