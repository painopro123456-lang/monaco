"""Build a Monaco scene from local GeoJSON using Blender 3.6+.

blender -b -P tools/build_track.py -- --track data/track.geojson --scenery data/scenery.geojson --out build/monaco
Track properties: kind=main|pit, width_m. Scenery: Polygon kind=building|grandstand or LineString kind=barrier; height_m.
WGS84 lon/lat, optional altitude metres. Exports OBJ for ksEditor; it does not create KN5.
"""
import argparse, json, math, os, sys
try:
    import bpy
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
except ImportError as exc:
    raise SystemExit("Run this with Blender 3.6+: blender -b -P tools/build_track.py -- ...") from exc

def cli():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p=argparse.ArgumentParser()
    p.add_argument("--track",required=True); p.add_argument("--scenery"); p.add_argument("--out",required=True); p.add_argument("--blend-output")
    return p.parse_args(argv)

def read_features(path):
    with open(path,encoding="utf-8") as f: d=json.load(f)
    if not isinstance(d,dict):
        raise ValueError(path+" must contain a GeoJSON object")
    if d.get("type")=="FeatureCollection":
        features=d.get("features")
        if not isinstance(features,list) or not features:
            raise ValueError(path+" FeatureCollection must contain features")
    elif d.get("type")=="Feature":
        features=[d]
    else:
        raise ValueError(path+" must be GeoJSON Feature or FeatureCollection")
    for i,feature in enumerate(features):
        if not isinstance(feature,dict) or not isinstance(feature.get("geometry"),dict):
            raise ValueError(f"{path}: feature {i} is malformed")
        if feature.get("properties") is not None and not isinstance(feature["properties"],dict):
            raise ValueError(f"{path}: feature {i} properties must be an object")
    return features

def project(coords):
    lon0=sum(float(c[0]) for c in coords)/len(coords)
    lat0=sum(float(c[1]) for c in coords)/len(coords)
    latr=math.radians(lat0)
    def convert(c):
        z=float(c[2]) if len(c)>2 else 0.0
        if not all(math.isfinite(v) for v in (float(c[0]),float(c[1]),z)):
            raise ValueError("Coordinates and elevations must be finite numbers")
        return ((float(c[0])-lon0)*111320*math.cos(latr),
                (float(c[1])-lat0)*110540,z)
    return convert

def validate_inputs(track_features, scenery_features):
    all_xy=[]
    for i, feature in enumerate(track_features):
        geom=feature.get("geometry") or {}; props=feature.get("properties") or {}
        if geom.get("type")!="LineString":
            raise ValueError(f"Track feature {i} must be a LineString")
        coords=geom.get("coordinates") or []
        if len(coords)<3: raise ValueError(f"Track feature {i} needs at least 3 points")
        kind=props.get("kind","main")
        if kind not in ("main","pit"): raise ValueError(f"Track feature {i} has invalid kind")
        width=float(props.get("width_m",12))
        if not math.isfinite(width) or not 4<=width<=30:
            raise ValueError(f"Track feature {i} width_m must be 4..30")
        parsed=[]
        for j,p in enumerate(coords):
            if not isinstance(p,(list,tuple)) or len(p)<2:
                raise ValueError(f"Track feature {i} coordinate {j} is malformed")
            lon,lat=float(p[0]),float(p[1]); z=float(p[2]) if len(p)>2 else 0.0
            if not all(map(math.isfinite,(lon,lat,z))) or not -180<=lon<=180 or not -90<=lat<=90:
                raise ValueError(f"Track feature {i} coordinate {j} is invalid")
            if parsed and math.hypot((lon-parsed[-1][0])*111320*math.cos(math.radians(lat)),
                                     (lat-parsed[-1][1])*110540)<0.05:
                raise ValueError(f"Track feature {i} has duplicate consecutive points")
            parsed.append((lon,lat)); all_xy.append((lon,lat))
        if kind=="main":
            gap=math.hypot((float(coords[0][0])-float(coords[-1][0]))*111320*math.cos(math.radians(float(coords[0][1]))),
                           (float(coords[0][1])-float(coords[-1][1]))*110540)
            if gap>0.5: raise ValueError(f"Main route {i} is open ({gap:.1f} m gap; maximum 0.5 m)")
    for i, feature in enumerate(scenery_features):
        geom=feature.get("geometry") or {}; props=feature.get("properties") or {}
        kind=props.get("kind","building")
        height=float(props.get("height_m",12))
        if not math.isfinite(height) or not .1<=height<=300:
            raise ValueError(f"Scenery feature {i} height_m must be 0.1..300")
        if geom.get("type")=="Polygon":
            rings=geom.get("coordinates") or []
            if not rings or len(rings[0])<4 or kind not in ("building","grandstand"):
                raise ValueError(f"Scenery feature {i} has invalid polygon/kind")
            if len(rings)!=1:
                raise ValueError(f"Scenery feature {i} polygon holes are not supported; provide exterior-only footprints")
            for ring in rings:
                if len(ring)<4: raise ValueError(f"Scenery feature {i} has a short ring")
                if any(not isinstance(p,(list,tuple)) or len(p)<2 for p in ring):
                    raise ValueError(f"Scenery feature {i} has a malformed polygon coordinate")
                if len({(float(p[0]),float(p[1])) for p in ring[:-1]})<3:
                    raise ValueError(f"Scenery feature {i} exterior needs three distinct vertices")
                if any(math.hypot((float(b[0])-float(a[0]))*111320*math.cos(math.radians(float(a[1]))),
                                  (float(b[1])-float(a[1]))*110540)<0.05 for a,b in zip(ring,ring[1:])):
                    raise ValueError(f"Scenery feature {i} polygon has duplicate consecutive points")
                mean_lat=math.radians((float(ring[0][1])+float(ring[-1][1]))/2)
                if math.hypot((float(ring[0][0])-float(ring[-1][0]))*111320*math.cos(mean_lat),
                              (float(ring[0][1])-float(ring[-1][1]))*110540)>.5:
                    raise ValueError(f"Scenery feature {i} polygon ring is not closed")
                for p in ring:
                    lon,lat=float(p[0]),float(p[1]); z=float(p[2]) if len(p)>2 else 0.0
                    if not all(map(math.isfinite,(lon,lat,z))) or not -180<=lon<=180 or not -90<=lat<=90:
                        raise ValueError(f"Scenery feature {i} has invalid coordinates")
                    all_xy.append((lon,lat))
        elif geom.get("type")=="LineString" and kind=="barrier":
            if len(geom.get("coordinates") or [])<2: raise ValueError(f"Barrier {i} needs at least 2 points")
            barrier_coords=geom["coordinates"]
            for p in barrier_coords:
                if not isinstance(p,(list,tuple)) or len(p)<2:
                    raise ValueError(f"Barrier {i} has a malformed coordinate")
                lon,lat=float(p[0]),float(p[1]); z=float(p[2]) if len(p)>2 else 0.0
                if not all(map(math.isfinite,(lon,lat,z))) or not -180<=lon<=180 or not -90<=lat<=90:
                    raise ValueError(f"Barrier {i} has invalid coordinates")
                all_xy.append((lon,lat))
            for a,b in zip(barrier_coords,barrier_coords[1:]):
                if math.hypot((float(b[0])-float(a[0]))*111320*math.cos(math.radians(float(a[1]))),
                              (float(b[1])-float(a[1]))*110540)<0.05:
                    raise ValueError(f"Barrier {i} has duplicate consecutive points")
        else:
            raise ValueError(f"Scenery feature {i} must be a building/grandstand polygon or barrier line")
    if not any((f.get("properties") or {}).get("kind","main")=="main" for f in track_features):
        raise ValueError("No main circuit route found")
    if not all_xy: raise ValueError("No usable geometry found")
    lons=[p[0] for p in all_xy]; lats=[p[1] for p in all_xy]
    if max(lons)-min(lons)>.15 or max(lats)-min(lats)>.15:
        raise ValueError("Input geometry spans over 15 km; check for mixed coordinate systems or outliers")

def assign_material(ob,name):
    mat=bpy.data.materials.get(name)
    if mat is None:
        mat=bpy.data.materials.new(name=name)
    if ob.data.materials:
        ob.data.materials[0]=mat
    else:
        ob.data.materials.append(mat)
    return ob

def make_mesh(name,verts,faces,col):
    me=bpy.data.meshes.new(name+"_mesh")
    me.from_pydata(verts,[],faces)
    me.update()
    # The KN5 exporter calculates tangents and requires a UV layer.
    # Use a deterministic planar world-space projection so every generated
    # road, kerb, wall and building can be exported without missing UV data.
    uv_layer=me.uv_layers.new(name="UVMap")
    for polygon in me.polygons:
        for loop_index in polygon.loop_indices:
            vertex=me.vertices[me.loops[loop_index].vertex_index].co
            uv_layer.data[loop_index].uv=(vertex.x*0.1,vertex.y*0.1)
    ob=bpy.data.objects.new(name,me)
    col.objects.link(ob)
    return ob

def ribbon(name,coords,width,xy,col,zoff=0.0,offset=0.0):
    pts=[Vector(xy(c)) for c in coords]; verts=[]; faces=[]
    if len(pts)<2: raise ValueError(name+" needs two points")
    closed=(pts[-1]-pts[0]).length<=5.0
    unique_n=len(pts)-1 if closed else len(pts)
    # The source route may close within the 0.5 m validation tolerance.
    # Snap the mesh endpoint to the first point so the exported road has no seam.
    if closed:
        pts[-1]=pts[0].copy()
    for i,p in enumerate(pts):
        if closed:
            k=0 if i==len(pts)-1 else i
            d=pts[(k+1)%unique_n]-pts[(k-1)%unique_n]
        else:
            d=pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]
        d.z=0
        if d.length<1e-5: raise ValueError(name+" has duplicate points")
        d.normalize(); n=Vector((-d.y,d.x,0)); center=p+n*offset
        for s in (-1,1):
            v=center+n*(width*s/2); v.z+=zoff; verts.append(tuple(v))
    for i in range(len(pts)-1): faces.append((2*i,2*i+1,2*i+3,2*i+2))
    return make_mesh(name,verts,faces,col)

def wall(name,coords,height,xy,col,width=0.8):
    pts=[Vector(xy(c)) for c in coords]; verts=[]; faces=[]
    for i,p in enumerate(pts):
        d=pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]; d.z=0
        if d.length<1e-5: raise ValueError(name+" has duplicate points")
        d.normalize(); n=Vector((-d.y,d.x,0))*width/2
        for v in (p-n,p+n,p-n+Vector((0,0,height)),p+n+Vector((0,0,height))): verts.append(tuple(v))
    for i in range(len(pts)-1):
        a=4*i; b=a+4
        faces.extend([(a,a+1,b+1,b),(a+2,b+2,b+3,a+3),(a,a+2,a+3,a+1),(b,b+1,b+3,b+2)])
    # Close both ends so barrier collision/render meshes are watertight.
    faces.extend([(0,2,3,1),
                  (4*(len(pts)-1),4*(len(pts)-1)+1,
                   4*(len(pts)-1)+3,4*(len(pts)-1)+2)])
    return make_mesh(name,verts,faces,col)

def building(name,rings,height,xy,col):
    ring=rings[0]
    if len(ring)<4: return None
    base=[xy(c) for c in ring[:-1]]; n=len(base)
    if n<3: return None

    # Triangulate the footprint instead of making one ngon roof. Monaco
    # building footprints are often concave; a single ngon can fill the
    # concavity incorrectly or produce broken roof geometry.
    polygon=[(x,y) for x,y,_ in base]
    # Blender returns vertex INDEX triples here, not Vector objects.
    triangles=tessellate_polygon([polygon])
    roof=[]
    for tri in triangles:
        if len(tri)==3 and len(set(tri))==3 and all(0<=i<n for i in tri):
            roof.append(tuple(i+n for i in tri))
    if not roof:
        raise ValueError(name+" footprint could not be triangulated")

    verts=[(x,y,z) for x,y,z in base]+[(x,y,z+height) for x,y,z in base]
    faces=[tuple(reversed(tuple(i for i in range(n))))] + roof
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,n+j,n+i))
    return make_mesh(name,verts,faces,col)

def export_obj(path,objects):
    if not objects: return
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects: ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    os.makedirs(os.path.dirname(os.path.abspath(path)),exist_ok=True)
    if hasattr(bpy.ops.wm,"obj_export"): bpy.ops.wm.obj_export(filepath=path,export_selected_objects=True)
    else: bpy.ops.export_scene.obj(filepath=path,use_selection=True)

def add_ac_helpers(main_feature,xy,track_col):
    coords=main_feature["geometry"]["coordinates"]
    props=main_feature.get("properties") or {}
    width=float(props.get("width_m",12))
    p0=Vector(xy(coords[0])); p1=Vector(xy(coords[1]))
    direction=p1-p0; direction.z=0
    if direction.length<1e-5:
        raise ValueError("Cannot place AC start/timing helpers on a zero-length start segment")
    direction.normalize()
    normal=Vector((-direction.y,direction.x,0))
    heading=math.atan2(direction.y,direction.x)
    def empty(name,position):
        ob=bpy.data.objects.new(name,None)
        track_col.objects.link(ob)
        ob.empty_display_type="ARROWS"
        ob.location=position
        # Assetto Corsa spawn pivots use local Y as UP and local Z as
        # FORWARD. Blender's default Z-up orientation is not valid here.
        ob.rotation_mode="QUATERNION"
        ob.rotation_quaternion=direction.to_track_quat("Z","Y")
        return ob
    # Two correctly oriented grid spawns plus the hotlap spawn. There is
    # deliberately no pit spawn: this prototype has no physical pit lane.
    spawn_height=0.12
    empty("AC_START_0",p0+Vector((0,0,spawn_height)))
    empty("AC_START_1",p0-direction*8.0+Vector((0,0,spawn_height)))
    empty("AC_HOTLAP_START_0",p0+Vector((0,0,spawn_height)))
    gate_center=p0+direction*8.0
    empty("AC_TIME_0_L",gate_center+normal*(width/2))
    empty("AC_TIME_0_R",gate_center-normal*(width/2))

def main():
    a=cli(); tf=read_features(a.track); sf=read_features(a.scenery) if a.scenery else []
    validate_inputs(tf,sf)
    coords=[]
    for f in tf:
        if f.get("geometry",{}).get("type")=="LineString": coords+=f["geometry"]["coordinates"]
    for f in sf:
        g=f.get("geometry",{}); c=g.get("coordinates",[])
        if g.get("type")=="Polygon" and c: coords+=c[0]
        elif g.get("type")=="LineString": coords+=c
    if len(coords)<4: raise SystemExit("Track input has no usable LineString")
    xy=project(coords)
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    root=bpy.context.scene.collection
    track_col=bpy.data.collections.new("MONACO_TRACK"); root.children.link(track_col)
    scenery_col=bpy.data.collections.new("MONACO_SCENERY"); root.children.link(scenery_col)
    roads=[]; scenery=[]
    main_feature=None
    for i,f in enumerate(tf):
        g=f.get("geometry",{}); p=f.get("properties",{})
        if p.get("kind","main")=="main" and main_feature is None: main_feature=f
        if g.get("type")!="LineString": continue
        kind=p.get("kind","main")
        if kind not in ("main","pit"): raise ValueError("Track kind must be main or pit")
        width=float(p.get("width_m",12))
        road=ribbon("ROAD_"+kind.upper()+"_"+str(i),g["coordinates"],width,xy,track_col,0.02)
        roads.append(assign_material(road,"ROAD" if kind=="main" else "PITLANE"))
        for side in (-1,1):
            kerb=ribbon("KERB_"+str(i)+"_"+str(side),g["coordinates"],0.55,xy,track_col,0.035,side*(width/2+0.275))
            roads.append(assign_material(kerb,"KERB"))
    if main_feature is None: raise ValueError("No main route available for AC start/timing helpers")
    add_ac_helpers(main_feature,xy,track_col)
    for i,f in enumerate(sf):
        g=f.get("geometry",{}); p=f.get("properties",{}); kind=p.get("kind","building")
        if kind in ("building","grandstand") and g.get("type")=="Polygon":
            ob=building(kind.upper()+"_"+str(i),g["coordinates"],float(p.get("height_m",12)),xy,scenery_col)
            if ob: scenery.append(assign_material(ob,"BUILDING"))
        elif kind=="barrier" and g.get("type")=="LineString":
            barrier=wall("BARRIER_"+str(i),g["coordinates"],float(p.get("height_m",1.2)),xy,scenery_col)
            scenery.append(assign_material(barrier,"WALL"))
    export_obj(os.path.join(a.out,"monaco_track.obj"),roads)
    export_obj(os.path.join(a.out,"monaco_scenery.obj"),scenery)
    if a.blend_output:
        os.makedirs(os.path.dirname(os.path.abspath(a.blend_output)),exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend_output))
        print("Blender scene saved: "+os.path.abspath(a.blend_output))
    print("OBJ scene exported. No tunnel lights are generated.")
if __name__=="__main__": main()
