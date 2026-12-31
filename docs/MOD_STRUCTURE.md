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
python -m unittest discover -s tests -v
```

The default output is `dist/CoDUO-Coop.pk3`. Generated archives are ignored by
Git and must not be committed.

## Current map-script entry point

The current test map is `mp_foy`. Its script performs the following steps:

1. Waits for the stock gametype's saved connect/disconnect callbacks.
2. Stores the stock callbacks and installs CoDUO-Coop wrappers.
3. Registers the incoming connection once at connect-callback entry, without
   installing a second waiter for the stock `begin` event.
4. Calls the original connect callback so standard team/weapon menus remain
   under stock gametype control.
5. Replays the current objective state after a short delay for a joining
   client and removes registered players from the roster on disconnect.
6. Completes the shared `Rally the Squad` session objective when two
   connections have reached the callback; pauses it again if fewer than two
   remain.

The wrapper forwards to the original gametype callbacks. Damage and death
callbacks are not modified.

This count currently represents connections reaching the gametype callback;
it is not yet a verified count of fully spawned players. This is a multiplayer
session test, not a converted single-player mission. The GSC source still needs
to be compiled and tested on retail UO 1.51.

## Isolated in-game test

For the initial retail test:

- Build the PK3 with the packager above.
- Put it in a separate UO mod directory.
- Select that directory with the game's `fs_game` setting.
- Start the `mp_foy` multiplayer map with the intended stock UO 1.51
  server/gametype.
- Join with two clients and verify the objective transitions.

Keep original game archives untouched. Exact retail launch arguments and
archive load order must be confirmed on the target installation before being
published as a supported procedure.

## Packaging boundary

Do not place original game maps, models, textures, sounds, video, executables,
or copied retail scripts in this tree. Add only original scripts and assets
that the project is authorised to distribute.
