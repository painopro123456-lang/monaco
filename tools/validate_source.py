"""Validate Monaco track and scenery GeoJSON before Blender export."""
import argparse
import json
import math
import pathlib
import sys


def load(path):
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(path + ": expected a GeoJSON object")
    features = data.get("features", []) if data.get("type") == "FeatureCollection" else [data] if data.get("type") == "Feature" else []
    if not isinstance(features, list) or not features:
        raise ValueError(path + ": expected non-empty GeoJSON Feature/FeatureCollection")
    for index, feature in enumerate(features):
        if not isinstance(feature, dict):
            raise ValueError(f"{path}: feature {index} must be an object")
        if not isinstance(feature.get("geometry"), dict):
            raise ValueError(f"{path}: feature {index} must contain a geometry object")
        if feature.get("properties") is not None and not isinstance(feature["properties"], dict):
            raise ValueError(f"{path}: feature {index} properties must be an object")
    return features


def coords_ok(coords, label, minimum=2):
    if not isinstance(coords, list) or len(coords) < minimum:
        raise ValueError(label + ": too few coordinates")
    parsed = []
    for coordinate in coords:
        if not isinstance(coordinate, list) or len(coordinate) < 2:
            raise ValueError(label + ": malformed coordinate")
        lon, lat = float(coordinate[0]), float(coordinate[1])
        if not (math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError(label + ": invalid WGS84 coordinate")
        altitude = float(coordinate[2]) if len(coordinate) > 2 else 0.0
        if not math.isfinite(altitude):
            raise ValueError(label + ": invalid elevation")
        parsed.append((lon, lat))
    return parsed


def distance_m(a, b):
    lat = math.radians((a[1] + b[1]) / 2)
    return math.hypot((b[0] - a[0]) * 111320 * math.cos(lat), (b[1] - a[1]) * 110540)


def line_length(coords):
    return sum(distance_m(a, b) for a, b in zip(coords, coords[1:]))


def validate_track(path):
    features = load(path)
    mains, pits = [], 0
    for index, feature in enumerate(features):
        geometry = feature.get("geometry") or {}
        props = feature.get("properties") or {}
        if geometry.get("type") != "LineString":
            raise ValueError(f"track feature {index}: expected LineString")
        coords = coords_ok(geometry.get("coordinates"), f"track feature {index}", 3)
        if any(distance_m(a, b) < 0.05 for a, b in zip(coords, coords[1:])):
            raise ValueError(f"track feature {index}: duplicate or near-duplicate consecutive points")
        kind = props.get("kind", "main")
        width = float(props.get("width_m", 12))
        if not math.isfinite(width) or not 4 <= width <= 30:
            raise ValueError(f"track feature {index}: width_m must be 4..30")
        if kind == "main":
            mains.append(coords)
        elif kind == "pit":
            pits += 1
        else:
            raise ValueError(f"track feature {index}: kind must be main or pit")
    if not mains:
        raise ValueError("missing main circuit")

    lengths = []
    for index, route in enumerate(mains):
        gap = distance_m(route[0], route[-1])
        if gap > 0.5:
            raise ValueError(f"main circuit {index} is not closed (gap {gap:.1f} m; maximum 0.5 m)")
        length = line_length(route)
        if not 3003 <= length <= 3671:
            raise ValueError(f"main circuit {index} length {length:.0f} m is outside 10% of 3337 m reference")
        lengths.append(length)
    return len(mains), pits, lengths


def validate_scenery(path):
    if not path:
        return 0
    features = load(path)
    for index, feature in enumerate(features):
        geometry = feature.get("geometry") or {}
        props = feature.get("properties") or {}
        kind = props.get("kind", "building")
        if geometry.get("type") == "Polygon":
            rings = geometry.get("coordinates") or []
            if not rings:
                raise ValueError(f"scenery feature {index}: empty polygon")
            if len(rings) != 1:
                raise ValueError(f"scenery feature {index}: polygon holes are not supported")
            ring = coords_ok(rings[0], f"scenery feature {index} exterior", 4)
            if len(set(ring[:-1])) < 3:
                raise ValueError(f"scenery feature {index}: exterior needs three distinct vertices")
            if any(distance_m(a, b) < 0.05 for a, b in zip(ring, ring[1:])):
                raise ValueError(f"scenery feature {index}: exterior has duplicate consecutive points")
            if distance_m(ring[0], ring[-1]) > 0.5:
                raise ValueError(f"scenery feature {index}: polygon exterior ring is not closed")
            if kind not in ("building", "grandstand"):
                raise ValueError(f"scenery feature {index}: polygon kind must be building or grandstand")
        elif geometry.get("type") == "LineString":
            barrier = coords_ok(geometry.get("coordinates"), f"scenery feature {index}", 2)
            if any(distance_m(a, b) < 0.05 for a, b in zip(barrier, barrier[1:])):
                raise ValueError(f"scenery feature {index}: barrier has duplicate consecutive points")
            if kind != "barrier":
                raise ValueError(f"scenery feature {index}: LineString kind must be barrier")
        else:
            raise ValueError(f"scenery feature {index}: expected Polygon or LineString")
        height = float(props.get("height_m", 12))
        if not math.isfinite(height) or not 0.1 <= height <= 300:
            raise ValueError(f"scenery feature {index}: height_m must be 0.1..300")
    return len(features)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--track", required=True)
    parser.add_argument("--scenery")
    args = parser.parse_args()
    try:
        main_count, pit_count, lengths = validate_track(args.track)
        scenery_count = validate_scenery(args.scenery)
        for index, length in enumerate(lengths):
            print(f"Main lap {index + 1}: {length:.0f} m")
        print(f"VALID: {main_count} main route(s), {pit_count} pit route(s), {scenery_count} scenery feature(s)")
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        print("INVALID:", error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
