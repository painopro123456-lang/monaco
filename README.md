# Monaco 2025 — Assetto Corsa track project

An original, performance-first Assetto Corsa circuit project. The tunnel is intentionally unlit: no tunnel lamp meshes, emissive lamp materials, or placed tunnel light sources are part of the target.

## Status

**Prototype tooling / track source not yet complete. This is not an installable track build yet.**

The repository now contains a 160-point provisional Monaco 2025-target centerline reference derived from the MIT-licensed `bacinger/f1-circuits` dataset, Blender road/kerb and scenery mesh tooling, a GeoJSON source validator, and automated source checks. The route is about 3.33 km, but it is not a surveyed racing line and has no elevation profile. It is a starting geometry source, not proof of 2025 accuracy. The Blender builder exports OBJ meshes for ksEditor. KN5 export, AC physics, AI fast-lane/pit-lane data, and in-game validation remain required before release.

## Performance targets

- No tunnel lights or emissive tunnel fixtures.
- One shared road material; avoid unnecessary material slots and draw calls.
- Road and collision surfaces separated from decorative scenery.
- LODs for distant buildings and grandstands.
- Texture atlases, sensible texture sizes, and compressed DDS output.
- Static scenery; no per-frame scripts for track lighting.
- Keep collision meshes simple and separate from render meshes.

## Repository layout

- `data/track.geojson` — provisional 160-point Monaco 2025-target centerline in WGS84 longitude/latitude; no elevation is supplied.
- `data/monaco_centerline.geojson` — original source reference and provenance.
- `tools/blender/generate_track.py` — lightweight road/kerb prototype exporter.
- `tools/build_track.py` — builds road, kerb, barrier, building, and grandstand OBJ meshes from curated GeoJSON.
- `tools/validate_source.py` — checks route/scenery GeoJSON structure and coordinate ranges.
- `.github/workflows/source-check.yml` — compiles the Python tools on pushes and pull requests.
- `assetto_corsa/monaco/` — intended final AC track folder (KN5, surfaces, UI, AI, map). Not populated with fake placeholder binaries.

## Generate a geometry prototype

1. Install Blender 3.6+.
2. Review `data/track.geojson` against current Monaco circuit measurements. The included route is provisional and must be verified before release.
3. Run:

```bash
blender -b -P tools/blender/generate_track.py -- --input data/track.geojson --output build/monaco_road.obj
```

The prototype script creates road and kerb meshes. For the fuller builder, prepare `data/track.geojson` and optional `data/scenery.geojson` as documented in `data/README.md`, validate them with `python tools/validate_source.py --track data/track.geojson --scenery data/scenery.geojson`, then run `blender -b -P tools/build_track.py -- --track data/track.geojson --scenery data/scenery.geojson --out build/monaco`. It exports OBJ meshes only; it does **not** produce KN5, AC physics, AI lines, or a finished playable track.

## Accuracy and licensing

Do not copy proprietary F1 game assets, track meshes, textures, logos, or extracted game data. Build original assets from appropriately licensed measurements/reference material. Validate track length, corner placement, elevation, pit entry/exit, and barriers against a reliable circuit survey before calling it accurate.
