---
description: Generate a game-ready 3D asset (TRELLIS or SAM 3D) with critic loop and platform budget gate
argument-hint: "<what to make> [platforms] [hero|prop|background]"
---
Make this asset: $ARGUMENTS

Use the `asset-pipeline` skill. Ask only for missing brief items (size, style, platforms — default quest3, class — default prop).
Delegate generation to the `asset-artist` agent and judging to the `asset-critic` agent; loop up to 3 rounds.
Deliver only an asset that passes the budget gate, and show the render sheet path and stats line.
