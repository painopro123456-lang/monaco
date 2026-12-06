# Track specification — Monaco 2025 target

## Non-negotiable
- Tunnel contains zero light fixtures, zero emissive lamp meshes, and zero placed tunnel light sources.
- Preserve a dark tunnel interior while retaining the road, walls, ceiling, collision, and daylight transition.
- Optimize for older GPUs: baked/static lighting where appropriate, low material count, texture atlases, LODs, and simple collision meshes.

## Required authored deliverables before release
- Surveyed centerline and elevation profile.
- Road, kerbs, walls, barriers, pit lane, pit buildings, and trackside scenery.
- KN5 model exported with ksEditor.
- surfaces.ini with tested physical surfaces.
- ui_track.json and map.png.
- AI fast_lane.ai and pit_lane.ai, tested with multiple cars.
- Replay cameras and timing sectors.
- In-game validation: practice start, AI session, pit entry/exit, collisions, night session, and FPS comparison.

## Acceptance checks
1. No light objects or emissive materials inside tunnel in the exported KN5.
2. No missing KN5/material/texture references in the AC log.
3. Car remains on track through every corner; barriers have collision.
4. AI completes laps and enters/exits pits safely.
5. Track loads from Content Manager and vanilla Assetto Corsa.
6. Record average/minimum FPS on the target machine and compare with a baseline.
