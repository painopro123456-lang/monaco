"""Validate Monaco source GeoJSON before building."""
import argparse, json, math, pathlib, sys
def load(path):
    d=json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    fs=d.get("features",[]) if d.get("type")=="FeatureCollection" else [d] if d.get("type")=="Feature" else []
    if not fs: raise ValueError(path+": expected non-empty GeoJSON Feature/FeatureCollection")
    return fs
def coords_ok(cs,label):
    if not isinstance(cs,list) or len(cs)<2: raise ValueError(label+": too few coordinates")
    for c in cs:
        if not isinstance(c,list) or len(c)<2: raise ValueError(label+": malformed coordinate")
        lon,lat=float(c[0]),float(c[1])
        if not (-180<=lon<=180 and -90<=lat<=90): raise ValueError(label+": outside WGS84")
        if len(c)>2 and not math.isfinite(float(c[2])): raise ValueError(label+": invalid elevation")
def main():
    p=argparse.ArgumentParser(); p.add_argument("--track",required=True); p.add_argument("--scenery"); a=p.parse_args()
    try:
        main_n=pit_n=0
        for i,f in enumerate(load(a.track)):
            g=f.get("geometry",{}); props=f.get("properties",{})
            if g.get("type")!="LineString": raise ValueError(f"track feature {i}: expected LineString")
            coords_ok(g.get("coordinates"),f"track feature {i}")
            kind=props.get("kind","main")
            if kind=="main": main_n+=1
            elif kind=="pit": pit_n+=1
            else: raise ValueError(f"track feature {i}: kind must be main or pit")
            width=float(props.get("width_m",12))
            if not 4<=width<=30: raise ValueError(f"track feature {i}: invalid width_m")

        if not main_n: raise ValueError("missing main circuit")
        # Confirm the main lap is closed and close to Monaco's published 3.337 km.
        route=next(f["geometry"]["coordinates"] for f in load(a.track) if f.get("properties",{}).get("kind","main")=="main")
        first,last=route[0],route[-1]
        gap=math.hypot((first[0]-last[0])*111320*math.cos(math.radians(first[1])),(first[1]-last[1])*110540)
        if gap>5: raise ValueError(f"main circuit is not closed (gap {gap:.1f} m)")
        length=0.0
        for left,right in zip(route,route[1:]):
            lat=math.radians((left[1]+right[1])/2)
            dx=(right[0]-left[0])*111320*math.cos(lat); dy=(right[1]-left[1])*110540
            length+=math.hypot(dx,dy)
        if not 3003<=length<=3671: raise ValueError(f"main route length {length:.0f} m is outside 10% of 3337 m reference")
        print(f"Main lap: {length:.0f} m; closure gap: {gap:.2f} m")

        if a.scenery:
            for i,f in enumerate(load(a.scenery)):
                g=f.get("geometry",{}); cs=g.get("coordinates",[])
                if g.get("type")=="Polygon":
                    if not cs: raise ValueError(f"scenery feature {i}: empty polygon")
                    coords_ok(cs[0],f"scenery feature {i}")
                elif g.get("type")=="LineString": coords_ok(cs,f"scenery feature {i}")
                else: raise ValueError(f"scenery feature {i}: unsupported geometry")
                h=float(f.get("properties",{}).get("height_m",12))
                if not .1<=h<=300: raise ValueError(f"scenery feature {i}: invalid height_m")
        print(f"VALID: {main_n} main route(s), {pit_n} pit route(s)")
    except Exception as e:
        print("INVALID:",e,file=sys.stderr); return 1
    return 0
if __name__=="__main__": raise SystemExit(main())
