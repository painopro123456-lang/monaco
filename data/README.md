# Required Monaco source data

Add verified and licensed source datasets here before generating meshes. The checked-in `track.geojson` is a provisional centerline reference, not a surveyed or release-ready racing line.

- `track.geojson`: Monaco 2025 target centerline reference. The current 160-point route is derived from Tomislav Bacinger's MIT-licensed `f1-circuits` dataset. It has no elevation data and still requires survey comparison, smoothing/width review, and validation in Assetto Corsa. The main circuit must be tagged `properties.kind=main`; add the pit lane separately with `kind=pit`. Set `width_m` per segment. Coordinates are WGS84 longitude/latitude with optional elevation metres as the third coordinate.
- `scenery.geojson`: building/grandstand footprint Polygons and barrier LineStrings. Set `properties.kind` to `building`, `grandstand`, or `barrier`; set `height_m` where known.

Do not use guessed coordinates or invented elevation. Preserve source attribution and verify its licence before committing datasets.