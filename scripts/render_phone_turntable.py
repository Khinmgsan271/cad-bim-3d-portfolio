"""Turntable of Kite S1. Uses the part colours from the GLB node names."""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

PALETTE = {
    "frame": (0.09, 0.09, 0.10, 1),
    "display": (0.16, 0.42, 0.52, 1),
    "back": (0.06, 0.06, 0.07, 1),
    "camera": (0.14, 0.14, 0.15, 1),
    "lens-a": (0.02, 0.025, 0.03, 1),
    "lens-b": (0.02, 0.025, 0.03, 1),
    "power": (0.35, 0.36, 0.38, 1),
    "volume-up": (0.35, 0.36, 0.38, 1),
    "volume-down": (0.35, 0.36, 0.38, 1),
}


def main():
    glb, outdir, count_s = sys.argv[sys.argv.index("--") + 1 :]
    count = int(count_s)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 800
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.93, 0.90, 0.86, 1)
    bg.inputs[1].default_value = 1.0
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        mat = bpy.data.materials.new(obj.name + "-mat")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = PALETTE.get(obj.name, (0.2, 0.2, 0.2, 1))
        bsdf.inputs["Roughness"].default_value = 0.4
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    points = []
    for obj in scene.objects:
        if obj.type == "MESH":
            for corner in obj.bound_box:
                points.append(obj.matrix_world @ Vector(corner))
    centre = sum(points, Vector()) / len(points)
    radius = max((p - centre).length for p in points)
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 70
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def area(name, loc, energy):
        light = bpy.data.lights.new(name, "AREA")
        light.energy = energy
        light.size = radius * 2
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = loc

    area("key", centre + Vector((radius, -radius * 1.5, radius * 1.2)), 4)
    area("fill", centre + Vector((-radius, -radius, radius * 0.5)), 1.5)
    dist = radius * 3.2
    el = math.radians(24)
    for i in range(count):
        az = math.radians(i * 360 / count)
        cam.location = centre + Vector(
            (dist * math.cos(el) * math.sin(az), -dist * math.cos(el) * math.cos(az), dist * math.sin(el))
        )
        cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(out / f"frame_{i:03d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
