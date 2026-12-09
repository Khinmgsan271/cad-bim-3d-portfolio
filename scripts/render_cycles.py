"""Cycles stills of a real GLB. Materials, trees and grass are applied here.

    blender --background --python scripts/render_cycles.py -- spec.json

spec keys: glb, out views [{name, path, eye, target, lens, size}],
optional textures {plaster, timber, concrete, metal}, hdri, samples.
Trees are authored in this file and instanced. They are not a downloaded model.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def meshes():
    return [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]


def _image_tex(node_tree, path, scale):
    tex = node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    mapping = node_tree.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    coord = node_tree.nodes.new("ShaderNodeTexCoord")
    node_tree.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    node_tree.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    return tex


def _pbr(name, color, roughness, metallic, image=None, transmission=0.0, tex_scale=0.6, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if transmission and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = 1.45
        mat.use_screen_refraction = True
    if emission and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.82, 0.55, 1)
        bsdf.inputs["Emission Strength"].default_value = emission
    if image and Path(image).exists():
        tex = _image_tex(mat.node_tree, image, tex_scale)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1)
    return mat


def apply_library(textures):
    library = {
        "plaster": _pbr("plaster", (0.86, 0.83, 0.76), 0.65, 0.0, textures.get("plaster")),
        "partition": _pbr("partition", (0.93, 0.91, 0.87), 0.7, 0.0, textures.get("plaster")),
        "glass": _pbr("glass", (0.75, 0.86, 0.9), 0.04, 0.0, transmission=1.0),
        "frame": _pbr("frame", (0.55, 0.56, 0.58), 0.35, 0.85, textures.get("metal")),
        "column": _pbr("column", (0.62, 0.62, 0.6), 0.55, 0.0, textures.get("concrete")),
        "slab": _pbr("slab", (0.7, 0.68, 0.64), 0.5, 0.0, textures.get("concrete")),
        "stair": _pbr("stair", (0.55, 0.4, 0.28), 0.45, 0.0, textures.get("timber")),
        "rail": _pbr("rail", (0.25, 0.27, 0.3), 0.3, 0.9, textures.get("metal")),
        "paving": _pbr("paving", (0.55, 0.53, 0.48), 0.8, 0.0, textures.get("concrete")),
        "furniture": _pbr("furniture", (0.55, 0.38, 0.22), 0.45, 0.0, textures.get("timber")),
        "upholstery": _pbr("upholstery", (0.62, 0.38, 0.26), 0.75, 0.0),
        "rug": _pbr("rug", (0.42, 0.24, 0.16), 0.85, 0.0),
        "lamp": _pbr("lamp", (0.95, 0.88, 0.7), 0.25, 0.0, emission=8.0),
        "shade": _pbr("shade", (0.85, 0.78, 0.62), 0.55, 0.0, emission=1.5),
        "floor": _pbr("floor", (0.62, 0.45, 0.28), 0.4, 0.0, textures.get("timber")),
        "tile": _pbr("tile", (0.82, 0.8, 0.76), 0.35, 0.0),
        "drive": _pbr("drive", (0.45, 0.44, 0.42), 0.7, 0.0, textures.get("concrete")),
        "canopy": _pbr("canopy", (0.35, 0.37, 0.4), 0.4, 0.7, textures.get("metal")),
        "fin": _pbr("fin", (0.72, 0.73, 0.75), 0.3, 0.8, textures.get("metal")),
        "grass": _pbr("grass", (0.28, 0.42, 0.2), 0.85, 0.0, textures.get("grass"), tex_scale=4.0),
        "tree": _pbr("tree", (0.18, 0.36, 0.16), 0.7, 0.0),
        "shrub": _pbr("shrub", (0.22, 0.4, 0.18), 0.75, 0.0),
        "trunk": _pbr("trunk", (0.32, 0.2, 0.1), 0.8, 0.0),
    }
    # Federated BIM node names, if this file is that model.
    library["architecture"] = library["plaster"]
    library["structure"] = library["column"]
    library["mep"] = _pbr("mep", (0.15, 0.42, 0.62), 0.35, 0.4)
    library["existing"] = library["grass"]
    library["proposed"] = library["drive"]
    for obj in meshes():
        mat = library.get(obj.name.split(".")[0], library["plaster"])
        obj.data.materials.clear()
        obj.data.materials.append(mat)


def plant_landscape(places):
    """Authored plants. Each entry is [x, y, kind, scale]. Not a downloaded model."""
    for x, y, kind, scale in places:
        if kind == "shrub":
            bpy.ops.mesh.primitive_ico_sphere_add(
                subdivisions=1, radius=0.55 * scale, location=(x, y, 0.32 * scale)
            )
            shrub = bpy.context.object
            shrub.name = "shrub"
            shrub.scale = (1.7, 1.7, 0.6)
            continue
        height = (2.6 if kind == "tall" else 1.7) * scale
        bpy.ops.mesh.primitive_cylinder_add(radius=0.1 * scale, depth=height, location=(x, y, height / 2))
        bpy.context.object.name = "trunk"
        crown = (0.75 if kind == "tall" else 1.05) * scale
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=crown, location=(x, y, height * 0.85))
        bpy.context.object.name = "tree"
        if kind == "broad":
            bpy.ops.mesh.primitive_ico_sphere_add(
                subdivisions=1, radius=crown * 0.65, location=(x + 0.35 * scale, y + 0.15 * scale, height)
            )
            bpy.context.object.name = "tree"
    bpy.ops.mesh.primitive_plane_add(size=1, location=(8, 4, -0.09))
    grass = bpy.context.object
    grass.name = "grass"
    grass.scale = (42, 34, 1)


def interior_lights():
    """Ceiling panels and window lights so the rooms are not a night shot."""

    def area(name, loc, rot, energy, size):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.size = size
        data.color = (1.0, 0.82, 0.62)
        obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = Vector(loc)
        obj.rotation_euler = rot

    down = (0.0, 0.0, 0.0)
    into = (math.radians(-90), 0.0, 0.0)
    area("ceil-living", (2.6, 4.2, 2.75), down, 180, 1.8)
    area("ceil-dining", (7.6, 2.2, 2.75), down, 90, 1.2)
    area("ceil-stair", (7.4, 10.4, 2.65), down, 70, 0.9)
    area("ceil-gallery", (5.9, 6.4, 6.35), down, 60, 0.8)
    # Just inside the south and west glazing, aimed into the rooms.
    area("win-south", (2.6, 0.45, 1.5), into, 120, 2.2)
    area("win-dining", (7.5, 0.45, 1.5), into, 70, 1.6)
    area("win-west", (0.45, 3.2, 1.5), (0.0, math.radians(90), 0.0), 50, 1.4)


def look_at(cam, eye, target):
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()


def main():
    spec = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=spec["glb"])
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(spec.get("samples", 64))
    # This Blender build has no OpenImageDenoise. Frames are denoised afterwards.
    scene.cycles.use_denoising = False
    scene.cycles.device = "CPU"
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.cycles.sample_clamp_indirect = 3.0

    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    hdri = spec.get("hdri")
    if hdri and Path(hdri).exists():
        env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri)
        world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.55
    else:
        bg.inputs[0].default_value = (0.95, 0.75, 0.55, 1)
        bg.inputs[1].default_value = 1.0

    if spec.get("landscape"):
        plant_landscape(spec["landscape"])
    if spec.get("interior_lights"):
        interior_lights()
    for light in spec.get("lights") or []:
        data = bpy.data.lights.new(light["name"], "AREA")
        data.energy = float(light.get("energy", 40))
        data.size = float(light.get("size", 0.8))
        data.color = (1.0, 0.82, 0.62)
        obj = bpy.data.objects.new(light["name"], data)
        scene.collection.objects.link(obj)
        obj.location = Vector(light["loc"])
        obj.rotation_euler = tuple(light.get("rot") or (0, 0, 0))
    if not spec.get("landscape"):
        bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.01))
        ground = bpy.context.object
        ground.name = "paving"
    if not spec.get("keep_materials"):
        apply_library(spec.get("textures") or {})
    elif bpy.data.objects.get("paving") is not None:
        mat = _pbr("paving", (0.45, 0.44, 0.42), 0.8, 0.0, (spec.get("textures") or {}).get("concrete"))
        ground = bpy.data.objects["paving"]
        ground.data.materials.clear()
        ground.data.materials.append(mat)
    if spec.get("override"):
        mat = bpy.data.materials.get(spec["override"]) or _pbr(spec["override"], (0.6, 0.45, 0.3), 0.45, 0.0, (spec.get("textures") or {}).get("timber"))
        for obj in meshes():
            obj.data.materials.clear()
            obj.data.materials.append(mat)

    sun_data = bpy.data.lights.new("golden", "SUN")
    sun_data.energy = 5.5
    sun_data.color = (1.0, 0.45, 0.16)
    sun_data.angle = math.radians(9.0)
    sun = bpy.data.objects.new("golden", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(78), 0.04, math.radians(42))

    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.clip_start = 0.05
    cam_data.clip_end = 400

    for view in spec["views"]:
        w, h = view["size"]
        scene.render.resolution_x = int(w)
        scene.render.resolution_y = int(h)
        cam_data.lens = float(view.get("lens", 35))
        scene.view_settings.exposure = float(view.get("exposure", 0.2))
        look_at(cam, view["eye"], view["target"])
        offsets = view.get("offsets") or []
        for item in offsets:
            obj = bpy.data.objects.get(item["name"])
            if obj is not None:
                obj.location = obj.location + Vector(item["offset"])
        dest = Path(view["path"])
        dest.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(dest)
        bpy.ops.render.render(write_still=True)
        for item in offsets:
            obj = bpy.data.objects.get(item["name"])
            if obj is not None:
                obj.location = obj.location - Vector(item["offset"])
        print("WROTE", dest)


if __name__ == "__main__":
    main()
