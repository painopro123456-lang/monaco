#!/usr/bin/env python3
"""Render a lightweight Assetto Corsa track map from a GeoJSON centerline."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--track",required=True)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    data=json.loads(Path(args.track).read_text(encoding="utf-8"))
    features=data.get("features",[data]) if data.get("type")=="FeatureCollection" else [data]
    route=next((f["geometry"]["coordinates"] for f in features
                if (f.get("properties") or {}).get("kind","main")=="main"),None)
    if not route or len(route)<3:
        raise SystemExit("No main circuit route found")
    points=[(float(p[0]),float(p[1])) for p in route]
    xs=[p[0] for p in points]; ys=[p[1] for p in points]
    minx,maxx=min(xs),max(xs); miny,maxy=min(ys),max(ys)
    spanx=max(maxx-minx,1e-9); spany=max(maxy-miny,1e-9)
    scale=min(440/spanx,440/spany)
    width=512; height=512
    coords=[(36+(x-minx)*scale,476-(y-miny)*scale) for x,y in points]
    image=Image.new("RGBA",(width,height),(18,22,28,255))
    draw=ImageDraw.Draw(image)
    draw.line(coords,fill=(220,225,230,255),width=7,joint="curve")
    draw.line(coords,fill=(70,155,220,255),width=3,joint="curve")
    draw.ellipse((coords[0][0]-6,coords[0][1]-6,coords[0][0]+6,coords[0][1]+6),fill=(255,255,255,255))
    Path(args.output).parent.mkdir(parents=True,exist_ok=True)
    image.save(args.output)
if __name__=="__main__": main()
