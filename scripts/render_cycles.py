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


def _pbr(name, color, roughness, metallic, image=None, transmission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if transmission and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = 1.45
        mat.use_screen_refraction = True
    if image and Path(image).exists():
        tex = _image_tex(mat.node_tree, image, 0.6)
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
        "furniture": _pbr("furniture", (0.45, 0.32, 0.2), 0.5, 0.0, textures.get("timber")),
        "canopy": _pbr("canopy", (0.35, 0.37, 0.4), 0.4, 0.7, textures.get("metal")),
        "fin": _pbr("fin", (0.72, 0.73, 0.75), 0.3, 0.8, textures.get("metal")),
        "grass": _pbr("grass", (0.22, 0.38, 0.18), 0.85, 0.0),
        "tree": _pbr("tree", (0.15, 0.32, 0.14), 0.7, 0.0),
        "trunk": _pbr("trunk", (0.28, 0.18, 0.1), 0.8, 0.0),
    }
    # Federated BIM node names, if this file is that model.
    library["architecture"] = library["plaster"]
    library["structure"] = library["column"]
    library["mep"] = _pbr("mep", (0.15, 0.42, 0.62), 0.35, 0.4)
    for obj in meshes():
        mat = library.get(obj.name.split(".")[0], library["plaster"])
        obj.data.materials.clear()
        obj.data.materials.append(mat)


def authored_tree():
    """A low-poly tree made of a cylinder and two icospheres. Not a download."""
    bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=1.6, location=(0, 0, 0.8))
    trunk = bpy.context.object
    trunk.name = "trunk"
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.1, location=(0, 0, 2.1))
    crown = bpy.context.object
    crown.name = "tree"
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.7, location=(0.5, 0.2, 2.6))
    crown2 = bpy.context.object
    crown2.name = "tree"
    return trunk, crown, crown2


def plant_landscape(places):
    trunk, crown, crown2 = authored_tree()
    for index, (x, y) in enumerate(places):
        for src in (trunk, crown, crown2):
            copy = src.copy()
            copy.data = src.data
            copy.location = src.location + Vector((x, y, 0))
            bpy.context.scene.collection.objects.link(copy)
            copy.name = src.name
        if index % 2 == 0:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.45, location=(x + 1.2, y - 0.6, 0.35))
            shrub = bpy.context.object
            shrub.name = "tree"
            shrub.scale = (1.4, 1.4, 0.7)
    bpy.data.objects.remove(trunk, do_unlink=True)
    bpy.data.objects.remove(crown, do_unlink=True)
    bpy.data.objects.remove(crown2, do_unlink=True)
    # A grass plane. Authored here, not a scanned site.
    bpy.ops.mesh.primitive_plane_add(size=1, location=(8, 6, -0.05))
    grass = bpy.context.object
    grass.name = "grass"
    grass.scale = (40, 36, 1)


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
        bg.inputs["Strength"].default_value = 0.85
    else:
        bg.inputs[0].default_value = (0.95, 0.75, 0.55, 1)
        bg.inputs[1].default_value = 1.0

    if spec.get("landscape"):
        plant_landscape([tuple(p) for p in spec["landscape"]])
    apply_library(spec.get("textures") or {})

    sun_data = bpy.data.lights.new("golden", "SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.62, 0.32)
    sun_data.angle = math.radians(1.2)
    sun = bpy.data.objects.new("golden", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(72), 0.15, math.radians(35))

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
        cam_data.lens = float(view.get("lens", 32))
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
