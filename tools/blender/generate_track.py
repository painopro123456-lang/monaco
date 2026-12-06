"""
Generate a simple road + kerb geometry prototype from a GeoJSON LineString.
Run with Blender 3.6+:
  blender -b -P tools/blender/generate_track.py -- --input data/monaco_centerline.geojson --output build/monaco_road.obj

Input coordinates are WGS84 [longitude, latitude]. Optional elevation can be supplied as
properties.elevation_m (one value per coordinate). This is geometry tooling, not an AC KN5 exporter.
"""
import argparse
import json
import math
import os
import sys

try:
    import bpy
    from mathutils import Vector
except ImportError as exc:
    raise SystemExit("Run this script with Blender's Python (blender -b -P ...).") from exc

def args_after_dashes():
    argv = sys.argv
    return argv[argv.index("--") + 1:] if "--" in argv else []

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--road-width", type=float, default=12.0)
    p.add_argument("--kerb-width", type=float, default=0.65)
    return p.parse_args(args_after_dashes())

def load_centerline(path):
    with open(path, "r", encoding="utf-8") as f:
        doc = json.load(f)
    if doc.get("type") == "FeatureCollection":
        features = doc.get("features", [])
        feature = next((item for item in features if item.get("geometry", {}).get("type") == "LineString"), None)
        if feature is None:
            raise ValueError("FeatureCollection has no LineString feature.")
        geom = feature["geometry"]
        props = feature.get("properties", {})
    elif doc.get("type") == "Feature":
        geom = doc.get("geometry", {})
        props = doc.get("properties", {})
    else:
        geom = doc
        props = {}
    if geom.get("type") != "LineString":
        raise ValueError("GeoJSON geometry must be a LineString.")
    coords = geom.get("coordinates", [])
    if len(coords) < 4:
        raise ValueError("Centerline needs at least four coordinates.")
    for i, coordinate in enumerate(coords):
        if not isinstance(coordinate, list) or len(coordinate) < 2:
            raise ValueError(f"Coordinate {i} is malformed.")
        lon, lat = float(coordinate[0]), float(coordinate[1])
        if not (math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError(f"Coordinate {i} is outside valid WGS84 bounds.")
    lons = [float(c[0]) for c in coords]
    lats = [float(c[1]) for c in coords]
    lon0, lat0 = sum(lons)/len(lons), sum(lats)/len(lats)
    lat0r = math.radians(lat0)
    pts = []
    for i, c in enumerate(coords):
        x = (float(c[0]) - lon0) * 111320.0 * math.cos(lat0r)
        y = (float(c[1]) - lat0) * 110540.0
        z = float(c[2]) if len(c) > 2 else 0.0
        if not math.isfinite(z):
            raise ValueError(f"Coordinate {i} has invalid elevation.")
        pts.append(Vector((x, y, z)))
    for i in range(1, len(pts)):
        if (pts[i] - pts[i-1]).length < 0.05:
            raise ValueError(f"Centerline has duplicate/near-duplicate points at index {i}.")
    closure_gap = (pts[-1] - pts[0]).length
    if closure_gap > 5.0:
        raise ValueError(f"Main circuit must be closed; endpoint gap is {closure_gap:.1f} m.")
    elev = props.get("elevation_m")
    if elev:
        if len(elev) != len(pts):
            raise ValueError("properties.elevation_m must match coordinate count.")
        for i, z in enumerate(elev):
            pts[i].z = float(z)
            if not math.isfinite(pts[i].z):
                raise ValueError(f"Elevation value {i} is not finite.")
    return pts

def make_ribbon(name, points, width, z_offset=0.0, lateral_offset=0.0):
    verts, faces = [], []
    n = len(points)
    closed = (points[-1] - points[0]).length <= 5.0
    unique_n = n - 1 if closed else n
    for i, p in enumerate(points):
        if closed:
            k = 0 if i == n - 1 else i
            prev = points[(k - 1) % unique_n]
            nxt = points[(k + 1) % unique_n]
        else:
            prev = points[max(0, i-1)]
            nxt = points[min(n-1, i+1)]
        tangent = Vector((nxt.x-prev.x, nxt.y-prev.y, 0.0))
        if tangent.length < 1e-6:
            raise ValueError("Duplicate consecutive centerline points.")
        tangent.normalize()
        side = Vector((-tangent.y, tangent.x, 0.0))
        center = p + side * lateral_offset
        left = center + side * (width/2)
        right = center - side * (width/2)
        left.z += z_offset
        right.z += z_offset
        verts.extend([left, right])
    for i in range(n-1):
        a = i*2
        faces.append((a, a+1, a+3, a+2))
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj

def export_obj(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    # Blender 4.x
    if hasattr(bpy.ops.wm, "obj_export"):
        bpy.ops.wm.obj_export(filepath=os.path.abspath(path), export_selected_objects=True)
    else:
        bpy.ops.export_scene.obj(filepath=os.path.abspath(path), use_selection=True)

def main():
    a = parse_args()
    if not math.isfinite(a.road_width) or not 4.0 <= a.road_width <= 30.0:
        raise SystemExit("--road-width must be between 4 and 30 metres.")
    if not math.isfinite(a.kerb_width) or not 0.1 <= a.kerb_width <= 3.0:
        raise SystemExit("--kerb-width must be between 0.1 and 3 metres.")
    points = load_centerline(a.input)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    road = make_ribbon("ROAD_RENDER", points, a.road_width, 0.0)
    left_kerb = make_ribbon("KERB_LEFT", points, a.kerb_width, 0.015,
                           lateral_offset=(a.road_width + a.kerb_width)/2)
    right_kerb = make_ribbon("KERB_RIGHT", points, a.kerb_width, 0.015,
                            lateral_offset=-(a.road_width + a.kerb_width)/2)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (road, left_kerb, right_kerb):
        obj.select_set(True)
    bpy.context.view_layer.objects.active = road
    export_obj(a.output)
    print("Exported road/kerb prototype:", a.output)
    print("NOTE: verify kerb placement and elevation in Blender before using this mesh.")

if __name__ == "__main__":
    main()
