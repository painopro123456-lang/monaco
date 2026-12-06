#!/usr/bin/env python3
"""Validate the supplied Monaco centerline without third-party dependencies."""
import json
import math
import pathlib
import sys

path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "data/monaco_centerline.geojson")
doc = json.loads(path.read_text(encoding="utf-8"))
if doc.get("type") == "FeatureCollection":
    features = doc.get("features", [])
    feature = next((x for x in features if x.get("geometry", {}).get("type") == "LineString"), None)
elif doc.get("type") == "Feature":
    feature = doc
else:
    feature = {"geometry": doc}
if not feature:
    raise SystemExit("ERROR: no LineString feature found")
coords = feature["geometry"].get("coordinates", [])
if len(coords) < 20:
    raise SystemExit(f"ERROR: too few centerline points: {len(coords)}")
if coords[0][:2] != coords[-1][:2]:
    raise SystemExit("ERROR: centerline is not closed (first and last coordinate differ)")
lat0 = sum(p[1] for p in coords) / len(coords)
scale_x = 111320.0 * math.cos(math.radians(lat0))
scale_y = 110540.0
length = 0.0
for a, b in zip(coords, coords[1:]):
    dx = (b[0] - a[0]) * scale_x
    dy = (b[1] - a[1]) * scale_y
    length += math.hypot(dx, dy)
print(f"Centerline points: {len(coords)}")
print(f"Approx. geographic loop length: {length:.1f} m")
print("NOTE: this validates input geometry only; it does not certify modern F1 layout accuracy.")
