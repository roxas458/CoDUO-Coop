# UO campaign mission audit — template

> Copy this file for one mission segment after reviewing the local metadata inventory. Do not paste retail GSC source, proprietary assets, or extracted entity data into the repository.

## Identification

- Mission order:
- Campaign / faction:
- Display name:
- Map identifier:
- Candidate map script path:
- Related archives (local filenames only):
- Audit status: `not-started | researching | blocked | feasible | converted | retail-tested`

## Script and dependency inventory

| Script / subsystem | Role | Required by mission? | Evidence / notes |
| --- | --- | --- | --- |
| | | | |

- Shared script dependencies:
- Namespaced script calls:
- Important entity targetnames:
- Important script events / notifications:

## Mission flow

| Step | Player-facing objective | Activation condition | Completion condition | Failure / retry behaviour |
| --- | --- | --- | --- | --- |
| | | | | |

## World and encounter systems

- Enemy groups / spawn waves:
- Friendly squad AI:
- Vehicles and seat/driver requirements:
- Scripted set pieces / explosions / radio events:
- Interactions / pickups / doors:
- Cinematics / camera control:
- Checkpoints / save transitions:
- Mission transition / next-map handoff:

## Multiplayer feasibility

| Requirement | Stock UO MP evidence | Required adaptation | Risk |
| --- | --- | --- | --- |
| Map/BSP loading | | | |
| Script VM functions | | | |
| Player spawning / respawn | | | |
| AI ownership / replication | | | |
| Shared objectives | | | |
| Vehicles | | | |
| Checkpoints / persistence | | | |

## Validation record

- Local source/inventory reviewed:
- Static analysis performed:
- Script compile/load test:
- One-client test:
- Two-client test:
- Additional client-count test:
- Known blockers:
- Decision: `reject | research-more | prototype | convert`

## Acceptance criteria for a first playable slice

- [ ] The chosen segment loads in the target multiplayer executable without replacing unrelated stock map logic.
- [ ] Two clients can start and finish the same mission segment.
- [ ] Shared objective transitions are decided by the server.
- [ ] Each player keeps independent health, weapons, ammunition, and life state.
- [ ] Enemies and scripted events behave consistently for both clients.
- [ ] The segment has a defined failure/retry or checkpoint outcome.
- [ ] The result has been tested in a legitimate retail UO 1.51 installation.
