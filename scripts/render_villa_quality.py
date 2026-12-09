"""Quality Cycles stills of Lantern Court House with CC0 plants.

    blender --background --python scripts/render_villa_quality.py -- spec.json

The house GLB is the presentation model. Trees and ferns are Poly Haven CC0.
The car, pool and battens are authored boxes in this file.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path("/workspace")


def look_at(cam, eye, target):
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()


def pbr(name, color, rough=0.5, metal=0.0, image=None, transmission=0.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    if transmission and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = 1.33 if name == "water" else 1.45
    if emission and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.45, 1)
        bsdf.inputs["Emission Strength"].default_value = emission
    if image and Path(image).exists():
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(image)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def box(name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    assign(obj, mat)
    return obj


def main():
    spec = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=spec["glb"])

    tex = spec["textures"]
    library = {
        "plaster": pbr("plaster", (0.86, 0.83, 0.76), 0.65, image=tex["plaster"]),
        "partition": pbr("partition", (0.93, 0.91, 0.86), 0.7, image=tex["plaster"]),
        "glass": pbr("glass", (0.75, 0.86, 0.9), 0.05, transmission=1.0),
        "frame": pbr("frame", (0.45, 0.46, 0.48), 0.3, 0.85, image=tex["metal"]),
        "column": pbr("column", (0.55, 0.54, 0.52), 0.6, image=tex["stone"]),
        "slab": pbr("slab", (0.72, 0.7, 0.66), 0.5, image=tex["concrete"]),
        "stair": pbr("stair", (0.55, 0.4, 0.28), 0.45, image=tex["timber"]),
        "rail": pbr("rail", (0.25, 0.27, 0.3), 0.3, 0.9),
        "paving": pbr("paving", (0.55, 0.53, 0.48), 0.8, image=tex["concrete"]),
        "furniture": pbr("furniture", (0.55, 0.38, 0.22), 0.45, image=tex["timber"]),
        "upholstery": pbr("upholstery", (0.72, 0.66, 0.58), 0.7),
        "floor": pbr("floor", (0.62, 0.45, 0.28), 0.4, image=tex["timber"]),
        "tile": pbr("tile", (0.82, 0.8, 0.76), 0.35),
        "drive": pbr("drive", (0.45, 0.44, 0.42), 0.7, image=tex["concrete"]),
        "canopy": pbr("canopy", (0.35, 0.37, 0.4), 0.4, 0.6),
        "fin": pbr("fin", (0.55, 0.4, 0.26), 0.5, image=tex["timber"]),
        "shade": pbr("shade", (0.9, 0.8, 0.6), 0.4, emission=2.0),
        "lamp": pbr("lamp", (1, 0.85, 0.6), 0.3, emission=8.0),
    }
    for obj in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        key = obj.name.split(".")[0]
        assign(obj, library.get(key, library["plaster"]))

    # Site works, same metre coordinates as the house origin.
    water = pbr("water", (0.15, 0.35, 0.42), 0.05, transmission=0.9)
    stone = library["column"]
    timber = library["fin"]
    car_paint = pbr("carpaint", (0.15, 0.16, 0.18), 0.35, 0.6)
    box("pool", (3.5, -8.2, -0.35), (6.4, 3.4, 0.45), water)
    box("coping", (3.5, -8.2, -0.08), (6.8, 3.8, 0.1), stone)
    box("car-body", (9.5, -5.2, 0.55), (4.2, 1.8, 0.7), car_paint)
    box("car-cabin", (9.2, -5.2, 1.15), (2.1, 1.6, 0.55), pbr("carglass", (0.7, 0.8, 0.85), 0.05, transmission=0.8))
    for wx, wy in ((7.8, -5.8), (11.2, -5.8), (7.8, -4.6), (11.2, -4.6)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.32, depth=0.22, location=(wx, wy, 0.32))
        wheel = bpy.context.object
        wheel.rotation_euler = (0, 1.5708, 0)
        assign(wheel, pbr("tyre", (0.05, 0.05, 0.05), 0.8))
    # Timber battens on the west face.
    y = 1.2
    while y < 11.5:
        box("batten", (-0.12, y, 1.8), (0.08, 0.08, 2.2), timber)
        y += 0.28
    # Stone pier at the entrance.
    box("pier", (4.6, -0.15, 1.6), (0.45, 0.28, 3.2), stone)

    # CC0 plants.
    tree_path = str(ROOT / "assets/cc0/models/island_tree_01/island_tree_01_1k.gltf")
    fern_path = str(ROOT / "assets/cc0/models/fern_02/fern_02_1k.gltf")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=tree_path)
    prototypes = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    spots = [(-6, -4, 1.1), (18, -1, 0.9), (-2, 16, 1.0), (20, 12, 0.85), (12, -9, 0.7), (22, 4, 1.15)]
    for x, y, scale in spots:
        for src in prototypes:
            copy = src.copy()
            copy.data = src.data
            bpy.context.scene.collection.objects.link(copy)
            copy.location = src.location * scale + Vector((x, y, 0))
            copy.scale = (scale, scale, scale)
    for src in prototypes:
        bpy.data.objects.remove(src, do_unlink=True)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=fern_path)
    ferns = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for x, y in ((2.2, -1.2), (11, -1.4), (-1.2, 6), (16, 8), (6, 14), (-4, 2)):
        for src in ferns:
            copy = src.copy()
            copy.data = src.data
            bpy.context.scene.collection.objects.link(copy)
            copy.location = Vector((x, y, 0))
            copy.scale = (1.4, 1.4, 1.4)
    for src in ferns:
        bpy.data.objects.remove(src, do_unlink=True)

    bpy.ops.mesh.primitive_plane_add(size=1, location=(8, 4, -0.08))
    ground = bpy.context.object
    ground.scale = (48, 40, 1)
    assign(ground, pbr("grass", (0.3, 0.42, 0.2), 0.9, image=tex["grass"]))

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(spec.get("samples", 256))
    scene.cycles.use_denoising = False
    scene.cycles.device = "CPU"
    scene.cycles.sample_clamp_indirect = 4.0
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(spec["hdri"])
    world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.45

    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 6.0
    sun_data.color = (1.0, 0.55, 0.25)
    sun_data.angle = math.radians(6.0)
    sun = bpy.data.objects.new("sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(78), 0.05, math.radians(40))

    def area(name, loc, energy, size=1.2):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.size = size
        data.color = (1.0, 0.78, 0.55)
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = Vector(loc)

    area("ceil-living", (2.6, 4.0, 2.7), 250, 1.6)
    area("ceil-dining", (7.4, 2.2, 2.7), 120, 1.1)
    area("win", (2.6, 0.4, 1.5), 80, 1.8)

    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.clip_start = 0.05
    cam_data.clip_end = 500

    for view in spec["views"]:
        w, h = view["size"]
        scene.render.resolution_x = int(w)
        scene.render.resolution_y = int(h)
        cam_data.lens = float(view.get("lens", 35))
        scene.view_settings.exposure = float(view.get("exposure", 0.0))
        look_at(cam, view["eye"], view["target"])
        dest = Path(view["path"])
        dest.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(dest)
        bpy.ops.render.render(write_still=True)
        print("WROTE", dest)


if __name__ == "__main__":
    main()
