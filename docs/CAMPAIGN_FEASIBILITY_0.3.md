# Campaign feasibility groundwork — 0.3.0

**Status:** local inspection tooling is implemented; the user's full-installation inventory and mission feasibility review are still pending.

## Why this step exists

The project cannot safely convert the original single-player campaign by guessing which scripts, maps, triggers, and helper functions exist. Before selecting a first mission segment, we need a repeatable inventory of the user's own United Offensive installation.

`tools/inspect_campaign.py` scans PK3 and IWD archives under a game directory and emits a metadata-only inventory of map GSC files. It does not patch archives, extract source files to disk, or copy retail scripts into this repository.

## Run locally

Requirements: Python 3.10 or newer. The scanner uses only the Python standard library.

PowerShell:

```powershell
python tools/inspect_campaign.py `
  --game-root "C:\Games\Call of Duty + United Offensive" `
  --output "$env:USERPROFILE\Desktop\CoDUO-campaign-inventory.md"
```

Optional JSON output:

```powershell
python tools/inspect_campaign.py `
  --game-root "C:\Games\Call of Duty + United Offensive" `
  --output "$env:USERPROFILE\Desktop\CoDUO-campaign-inventory.json" `
  --format json
```

The scanner recursively discovers `.pk3` and `.iwd` archives and reports:

- archive names relative to the game directory;
- unique `maps/**/*.gsc` paths and which archives contain them;
- heuristically detected function definitions;
- namespaced script references such as `maps/sp/_load::main`;
- `getent` / `getentarray` targetnames;
- event names passed to `waittill`, `notify`, and `endon`;
- unreadable archives and skipped oversized script entries.

It merges metadata for duplicate script paths found in multiple archives. The report intentionally contains identifiers and paths only; it does not contain GSC bodies, BSP data, assets, executables, or extracted game files.

Use [`MISSION_AUDIT_TEMPLATE.md`](MISSION_AUDIT_TEMPLATE.md) to record the findings for each candidate mission segment.

## How to use the report

1. Run the scanner against the full game installation, not only the one PK3 that contains the multiplayer Foy map.
2. Review all scripts classified as `single-player-candidate` and their referenced helpers.
3. Group the candidates into mission folders and record dependencies on shared scripts, entities, triggers, vehicles, and cinematics.
4. Compare those requirements with capabilities already identified in the stock multiplayer runtime.
5. Choose one small, self-contained mission segment for the first conversion feasibility test.

The report can be shared for analysis because it omits script bodies and proprietary assets. Do not upload whole game archives or copied GSC source files to the repository.

## Limitations

- `single-player-candidate` is only a path-based hint for `maps/sp/`; folder naming alone does not establish that a script is a mission entry point.
- Regex-based function and reference discovery is heuristic. It is not a complete parser, call graph, decompiler, or dependency resolver.
- Some game logic may be embedded in entity data, BSP files, compiled assets, native engine code, or scripts outside the `maps/` directory.
- Finding a script in a PK3 does not prove that the UO multiplayer executable can load its map or run its functions.
- This tool does not compile GSC and does not change or validate the game installation.

## Current validation boundary

The user has observed the 0.2.0 module's startup diagnostics and a single-player registration message in their local game. This is a useful one-client smoke observation. Two-client shared objective completion, late join, disconnect recovery, three/four-client behaviour, and campaign execution remain unverified.
