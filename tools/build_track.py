"""Build a Monaco scene from local GeoJSON using Blender 3.6+.

blender -b -P tools/build_track.py -- --track data/track.geojson --scenery data/scenery.geojson --out build/monaco
Track properties: kind=main|pit, width_m. Scenery: Polygon kind=building|grandstand or LineString kind=barrier; height_m.
WGS84 lon/lat, optional altitude metres. Exports OBJ for ksEditor; it does not create KN5.
"""
import argparse, json, math, os, sys
try:
    import bpy
    from mathutils import Vector
except ImportError as exc:
    raise SystemExit("Run this with Blender 3.6+: blender -b -P tools/build_track.py -- ...") from exc

def cli():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p=argparse.ArgumentParser()
    p.add_argument("--track",required=True); p.add_argument("--scenery"); p.add_argument("--out",required=True)
    return p.parse_args(argv)

def read_features(path):
    with open(path,encoding="utf-8") as f: d=json.load(f)
    if d.get("type")=="FeatureCollection": return d.get("features",[])
    if d.get("type")=="Feature": return [d]
    raise ValueError(path+" must be GeoJSON Feature or FeatureCollection")

def project(coords):
    lon0=sum(c[0] for c in coords)/len(coords); lat0=sum(c[1] for c in coords)/len(coords)
    latr=math.radians(lat0)
    return lambda c: ((c[0]-lon0)*111320*math.cos(latr),(c[1]-lat0)*110540,c[2] if len(c)>2 else 0.0)

def make_mesh(name,verts,faces,col):
    me=bpy.data.meshes.new(name+"_mesh"); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(name,me); col.objects.link(ob); return ob

def ribbon(name,coords,width,xy,col,zoff=0.0,offset=0.0):
    pts=[Vector(xy(c)) for c in coords]; verts=[]; faces=[]
    if len(pts)<2: raise ValueError(name+" needs two points")
    for i,p in enumerate(pts):
        d=pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]; d.z=0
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
    verts=[(x,y,z) for x,y,z in base]+[(x,y,z+height) for x,y,z in base]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n; faces.append((i,j,n+j,n+i))
    return make_mesh(name,verts,faces,col)

def export_obj(path,objects):
    if not objects: return
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects: ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    os.makedirs(os.path.dirname(os.path.abspath(path)),exist_ok=True)
    if hasattr(bpy.ops.wm,"obj_export"): bpy.ops.wm.obj_export(filepath=path,export_selected_objects=True)
    else: bpy.ops.export_scene.obj(filepath=path,use_selection=True)

def main():
    a=cli(); tf=read_features(a.track); sf=read_features(a.scenery) if a.scenery else []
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
    for i,f in enumerate(tf):
        g=f.get("geometry",{}); p=f.get("properties",{})
        if g.get("type")!="LineString": continue
        kind=p.get("kind","main")
        if kind not in ("main","pit"): raise ValueError("Track kind must be main or pit")
        width=float(p.get("width_m",12))
        roads.append(ribbon("ROAD_"+kind.upper()+"_"+str(i),g["coordinates"],width,xy,track_col,0.02))
        for side in (-1,1):
            roads.append(ribbon("KERB_"+str(i)+"_"+str(side),g["coordinates"],0.55,xy,track_col,0.035,side*(width/2+0.275)))
    for i,f in enumerate(sf):
        g=f.get("geometry",{}); p=f.get("properties",{}); kind=p.get("kind","building")
        if kind in ("building","grandstand") and g.get("type")=="Polygon":
            ob=building(kind.upper()+"_"+str(i),g["coordinates"],float(p.get("height_m",12)),xy,scenery_col)
            if ob: scenery.append(ob)
        elif kind=="barrier" and g.get("type")=="LineString":
            scenery.append(wall("BARRIER_"+str(i),g["coordinates"],float(p.get("height_m",1.2)),xy,scenery_col))
    export_obj(os.path.join(a.out,"monaco_track.obj"),roads)
    export_obj(os.path.join(a.out,"monaco_scenery.obj"),scenery)
    print("OBJ scene exported. Import in ksEditor, assign materials/colliders, export KN5 and test in Assetto Corsa.")
    print("No tunnel lights are generated.")
if __name__=="__main__": main()
