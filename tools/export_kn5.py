#!/usr/bin/env python3
"""Export the current Blender track scene to KN5 without car-only CLI checks."""
import argparse
import json
import os
import sys

import bpy


def arguments():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    parser=argparse.ArgumentParser()
    parser.add_argument("--exporter",required=True,help="Path to the pinned blender-assetto-corsa-tools checkout")
    parser.add_argument("--settings",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--root-name",default="monaco")
    return parser.parse_args(argv)


def main():
    args=arguments()
    sys.path.insert(0,os.path.abspath(args.exporter))

    # Register only the object/material/texture properties required by the
    # track writer. The upstream CLI also insists on car wheels, which is
    # irrelevant for a circuit scene.
    from ui.nodes_ui import register as register_nodes
    from ui.materials_ui import register as register_materials
    from ui.textures_ui import register as register_textures
    from exporter.kn5_writer import KN5Writer
    from exporter.texture_writer import TextureWriter
    from exporter.material_writer import MaterialWriter
    from exporter.node_writer import NodeWriter
    from utils.constants import KN5_HEADER_BYTES

    if not hasattr(bpy.types.Object,"assettoCorsa"):
        register_nodes()
    if not hasattr(bpy.types.Material,"assettoCorsa"):
        register_materials()
    if not hasattr(bpy.types.ShaderNodeTexImage,"assettoCorsa"):
        register_textures()

    with open(args.settings,encoding="utf-8") as stream:
        settings=json.load(stream)
    warnings=[]
    os.makedirs(os.path.dirname(os.path.abspath(args.output)),exist_ok=True)
    with open(args.output,"wb") as output:
        output.write(KN5_HEADER_BYTES)
        writer=KN5Writer(output)
        writer.write_uint(5)
        TextureWriter(output,bpy.context,warnings).write()
        materials=MaterialWriter(output,bpy.context,settings,warnings)
        materials.write()
        NodeWriter(output,bpy.context,settings,warnings,materials,
                   root_node_name=args.root_name).write()

    size=os.path.getsize(args.output)
    if size<=4096:
        raise RuntimeError(f"KN5 output is unexpectedly small ({size} bytes)")
    print(f"KN5 track export successful: {args.output} ({size:,} bytes)")
    for warning in warnings:
        print("KN5 warning: "+str(warning))


if __name__=="__main__":
    main()
