"""Headless Blender render of the Kite S1 GLB. Run with blender --background --python."""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    glb, png, azimuth, elevation = sys.argv[sys.argv.index("--") + 1 :]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1400
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.93, 0.90, 0.86, 1)
    bg.inputs[1].default_value = 1.0

    colours = {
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
    for obj in list(scene.objects):
        if obj.type != "MESH":
            continue
        mat = bpy.data.materials.new(obj.name + "-mat")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = colours.get(obj.name, (0.2, 0.2, 0.2, 1))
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
    az = math.radians(float(azimuth))
    el = math.radians(float(elevation))
    dist = radius * 3.4
    cam.location = centre + Vector(
        (dist * math.cos(el) * math.sin(az), -dist * math.cos(el) * math.cos(az), dist * math.sin(el))
    )
    direction = centre - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    def area(name, loc, energy, size):
        light = bpy.data.lights.new(name, "AREA")
        light.energy = energy
        light.size = size
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (centre - obj.location).to_track_quat("-Z", "Y").to_euler()

    area("key", centre + Vector((radius, -radius * 1.4, radius * 1.2)), 6, radius * 1.5)
    area("fill", centre + Vector((-radius * 1.2, -radius, radius * 0.4)), 2.5, radius * 2)
    area("rim", centre + Vector((0, radius * 1.3, radius * 0.8)), 2, radius)
    scene.render.filepath = png
    Path(png).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
