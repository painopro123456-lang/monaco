# Monaco 2025 — Assetto Corsa track project

An original, performance-first Assetto Corsa circuit project. The tunnel is intentionally unlit: no tunnel lamp meshes, emissive lamp materials, or placed tunnel light sources are part of the target.

## Status

**Prototype tooling / track source not yet complete. This is not an installable track build yet.**

The repository contains an initial 160-point Monaco centerline reference, a Blender road/kerb geometry prototype, source attribution, and automated source checks. The centerline is derived from the MIT-licensed f1-circuits dataset and is an initial geographic reference, not a verified modern 2025 racing line or a surveyed elevation profile. Assetto Corsa's track model must then be exported to KN5 with Kunos ksEditor, and AI fast-lane/pit-lane data must be authored and tested in-game.

## Performance targets

- No tunnel lights or emissive tunnel fixtures.
- One shared road material; avoid unnecessary material slots and draw calls.
- Road and collision surfaces separated from decorative scenery.
- LODs for distant buildings and grandstands.
- Texture atlases, sensible texture sizes, and compressed DDS output.
- Static scenery; no per-frame scripts for track lighting.
- Keep collision meshes simple and separate from render meshes.

## Repository layout

- `data/monaco_centerline.geojson` — source route as a LineString in WGS84 longitude/latitude, with optional elevation in a parallel `properties.elevation_m` array.
- `tools/blender/generate_track.py` — generates a road ribbon and simple kerbs from that source in Blender.
- `assetto_corsa/monaco/` — intended final AC track folder (KN5, surfaces, UI, AI, map). Not populated with fake placeholder binaries.

## Generate a geometry prototype

1. Install Blender 3.6+.
2. Review `data/monaco_centerline.geojson` against a current Monaco circuit map. The included historical trace is a starting reference and must be verified before release.
3. Run:

```bash
blender -b -P tools/blender/generate_track.py -- --input data/monaco_centerline.geojson --output build/monaco_road.obj
```

The script creates a road mesh and kerb meshes in a local metric coordinate system. It does **not** produce KN5, AI lines, pit lane, or a finished playable track.

## Accuracy and licensing

Do not copy proprietary F1 game assets, track meshes, textures, logos, or extracted game data. Build original assets from appropriately licensed measurements/reference material. Validate track length, corner placement, elevation, pit entry/exit, and barriers against a reliable circuit survey before calling it accurate.
