# Assetto Corsa package scaffold

This folder contains early metadata and physical-surface definitions only. It is **not an installable track**.

## Current scaffold
- `ui/ui_track.json`: provisional track-selection metadata.
- `data/surfaces.ini`: starting surface definitions matching the Blender builder's material names: `ROAD`, `KERB`, `PITLANE`, `WALL`, and `BUILDING`.

## Still required
- Verified modern Monaco centerline and elevation.
- Complete scenery, road markings, start/finish and timing gates.
- Exported `monaco.kn5` (and collision model if separated) from ksEditor.
- `models.ini`, AI fast lane and pit lane.
- UI preview and map images.
- Replay cameras, sectors, and in-game checks.

Do not install this folder into Assetto Corsa yet. The tunnel must remain completely unlit: do not add tunnel lamps, emissive lamp materials, or placed tunnel light sources.
