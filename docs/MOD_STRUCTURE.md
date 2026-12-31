# Mod Structure

## Source tree

```text
mod/
└── maps/
    └── mp/
        └── mp_foy.gsc
```

The directory under `mod/` is mirrored into the root of the PK3 archive.
For example, `mod/maps/mp/mp_foy.gsc` becomes
`maps/mp/mp_foy.gsc` inside the archive.

## PK3 packaging

A PK3 is a ZIP-format archive. The project packager:

- includes regular files under `mod/`;
- stores archive paths with forward slashes;
- sorts entries to keep their order stable;
- uses a fixed ZIP timestamp and file mode;
- rejects symbolic links and unsafe archive paths;
- validates the resulting archive CRCs;
- never reads from the installed game directory.

Run:

```powershell
python tools/build_mod.py
```

Custom source and output paths can be supplied:

```powershell
python tools/build_mod.py --source mod --output dist/CoDUO-Coop.pk3
```

## Map-script smoke test

The initial script path is `maps/mp/mp_foy.gsc`. Its `main()` function emits
a single on-screen message. It is intended only to verify that the custom
map script is selected by the game's PK3 search order.

For an isolated test, put the archive in a dedicated mod directory (for
example, `uo/LOADORDER/`) and select it through `fs_game`. Keep the original
game archives untouched. Exact retail launch arguments must be confirmed on
the target installation before being published as a supported procedure.

## Packaging boundary

Do not place original game maps, models, textures, sounds, video, executables,
or copied retail scripts in this tree. Add only original scripts and assets
that the project is authorised to distribute.
