"""Render a turntable of a GLB with Blender Eevee. Frames are real geometry.

    blender --background --python scripts/render_turntable.py -- model.glb frames 16 800
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    glb, outdir, count_s, size_s = sys.argv[sys.argv.index("--") + 1 :]
    count = int(count_s)
    size = int(size_s)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.90, 0.88, 0.84, 1)
    bg.inputs[1].default_value = 1.0

    # Discipline colours, matched to the GLB node names.
    palette = {
        "architecture": (0.86, 0.83, 0.76, 1),
        "structure": (0.55, 0.58, 0.62, 1),
        "mep": (0.15, 0.42, 0.62, 1),
    }
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        mat = bpy.data.materials.new(obj.name + "-mat")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = palette.get(obj.name, (0.7, 0.7, 0.7, 1))
        bsdf.inputs["Roughness"].default_value = 0.55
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
    cam_data.lens = 50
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

    area("key", centre + Vector((radius * 2, -radius * 2, radius * 2.2)), 8)
    area("fill", centre + Vector((-radius * 2, -radius, radius)), 3)

    dist = radius * 2.6
    el = math.radians(28)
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
