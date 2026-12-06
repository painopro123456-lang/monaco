# Required Monaco source data

Add verified and licensed source datasets here before generating meshes.

- `track.geojson`: surveyed Monaco Grand Prix lap centerline as one or more LineStrings in driving order. The main circuit must be tagged `properties.kind=main`; add the pit lane separately with `kind=pit`. Set `width_m` per segment. Coordinates are WGS84 longitude/latitude with optional elevation metres as the third coordinate.
- `scenery.geojson`: building/grandstand footprint Polygons and barrier LineStrings. Set `properties.kind` to `building`, `grandstand`, or `barrier`; set `height_m` where known.

Do not use guessed coordinates or invented elevation. Preserve source attribution and verify its licence before committing datasets.