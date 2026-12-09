"""Cycles stills of the rebuilt villa. Furniture and plants are Poly Haven CC0.

    blender --background --python scripts/render_villa_v2.py -- spec.json
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path("/workspace")
MODELS = ROOT / "assets/cc0/models"


def look_at(cam, eye, target):
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()


def mat(name, color, rough=0.5, metal=0.0, image=None, transmission=0.0, emission=0.0, scale=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if transmission and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = 1.45
    if emission and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.78, 0.55, 1)
        bsdf.inputs["Emission Strength"].default_value = emission
    if image and Path(image).exists():
        tex = m.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(image))
        mapping = m.node_tree.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (scale, scale, scale)
        coords = m.node_tree.nodes.new("ShaderNodeTexCoord")
        m.node_tree.links.new(coords.outputs["UV"], mapping.inputs["Vector"])
        m.node_tree.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def put(material, loc, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.scale = size
    obj.data.materials.append(material)
    return obj


def tame(objects):
    for obj in objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            material = slot.material
            if material is None or not material.use_nodes:
                continue
            for node in material.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = min(float(node.inputs["Emission Strength"].default_value), 3.0)
                    node.inputs["Emission Color"].default_value = (1.0, 0.8, 0.55, 1)
                if node.type == "EMISSION" and "Strength" in node.inputs:
                    node.inputs["Strength"].default_value = min(float(node.inputs["Strength"].default_value), 3.0)


def place_model(folder, name, loc, scale=1.0, rot_z=0.0, glow=False):
    path = MODELS / folder / f"{folder}_1k.gltf"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    newcomers = [o for o in bpy.data.objects if o not in before]
    if not any(o.type == "MESH" for o in newcomers):
        return
    if glow:
        tame(newcomers)
    empty = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(empty)
    for obj in newcomers:
        if obj.parent is None:
            obj.parent = empty
    empty.location = Vector(loc)
    empty.rotation_euler.z = rot_z
    empty.scale = (scale, scale, scale)


def build(tex):
    plaster = mat("plaster", (0.86, 0.82, 0.74), 0.65, image=tex["plaster"])
    stone = mat("stone", (0.55, 0.52, 0.48), 0.75, image=tex["stone"], scale=4)
    timber = mat("timber", (0.45, 0.28, 0.16), 0.5, image=tex["timber"], scale=3)
    glass = mat("glass", (0.75, 0.86, 0.9), 0.04, transmission=1.0)
    frame = mat("frame", (0.35, 0.36, 0.38), 0.25, 0.8, image=tex["metal"])
    slab = mat("slab", (0.7, 0.68, 0.64), 0.55, image=tex["concrete"])
    floor = mat("floor", (0.55, 0.38, 0.22), 0.4, image=tex["timber"], scale=3)
    cove = mat("cove", (1, 0.78, 0.5), 0.4, emission=6.0)
    water = mat("water", (0.1, 0.32, 0.38), 0.05, transmission=0.85)
    paint = mat("paint", (0.12, 0.13, 0.15), 0.3, 0.5)

    # Ground floor shell with a south window wall left open.
    put(plaster, (8.25, 0.1, 1.6), (16.5, 0.2, 3.2))  # will be covered; skip solid south
    # Remove the solid south by not using it. Build pieces.
    bpy.data.objects.remove(bpy.context.object, do_unlink=True)
    put(plaster, (0.75, 0.1, 1.6), (1.5, 0.2, 3.2))
    put(plaster, (12.75, 0.1, 1.6), (7.5, 0.2, 3.2))
    put(plaster, (5.25, 0.1, 0.1), (7.5, 0.2, 0.2))
    put(plaster, (5.25, 0.1, 3.0), (7.5, 0.2, 0.4))
    put(glass, (5.25, 0.1, 1.5), (7.4, 0.04, 2.4))
    x = 1.5
    while x <= 9.0:
        put(frame, (x, 0.08, 1.5), (0.04, 0.08, 2.6))
        x += 0.9
    put(frame, (5.25, 0.08, 1.5), (7.5, 0.04, 0.04))
    # Other walls.
    put(plaster, (8.25, 11.9, 1.6), (16.5, 0.2, 3.2))
    put(stone, (0.05, 6.0, 1.6), (0.16, 12.0, 3.2))
    put(plaster, (16.4, 2.4, 1.6), (0.2, 4.8, 3.2))
    put(plaster, (16.4, 10.6, 1.6), (0.2, 2.8, 3.2))
    put(glass, (16.4, 6.8, 1.6), (0.04, 5.2, 2.4))
    # Battens on the stone wall.
    y = 1.0
    while y < 11:
        put(timber, (-0.08, y, 1.7), (0.06, 0.07, 2.4))
        y += 0.22
    # Upper floor cantilever.
    put(slab, (8.25, 5.1, 3.1), (16.5, 13.8, 0.2))
    # Upper south wall is an opening, not a solid that hides the glass.
    put(plaster, (0.75, -1.7, 4.8), (1.5, 0.2, 3.2))
    put(plaster, (12.75, -1.7, 4.8), (7.5, 0.2, 3.2))
    put(plaster, (5.25, -1.7, 3.4), (7.5, 0.2, 0.4))
    put(plaster, (5.25, -1.7, 6.2), (7.5, 0.2, 0.4))
    put(glass, (5.25, -1.72, 4.8), (7.4, 0.03, 2.2))
    x = 1.5
    while x <= 9.0:
        put(frame, (x, -1.7, 4.8), (0.04, 0.08, 2.4))
        x += 0.9
    put(plaster, (8.25, 11.9, 4.8), (16.5, 0.2, 3.2))
    put(plaster, (0.1, 5.1, 4.8), (0.2, 13.8, 3.2))
    put(plaster, (16.4, 5.1, 4.8), (0.2, 13.8, 3.2))
    # Roof and fascia.
    put(slab, (8.25, 5.1, 6.52), (18.3, 15.6, 0.22))
    put(frame, (8.25, -2.55, 6.25), (18.3, 0.12, 0.55))
    put(frame, (8.25, 12.75, 6.25), (18.3, 0.12, 0.55))
    # Floors and ceiling cove.
    put(floor, (8.25, 6.0, 0.02), (15.8, 11.2, 0.04))
    put(floor, (8.25, 5.1, 3.22), (15.8, 13.2, 0.04))
    put(cove, (8.0, 5.5, 2.9), (12.0, 0.12, 0.06))
    put(cove, (6.0, 6.0, 6.08), (10.0, 0.12, 0.06))
    # Carport on the west, in the hero frame, with a car.
    put(slab, (-3.3, 5.5, 2.7), (5.6, 6.0, 0.12))
    put(frame, (-5.9, 2.8, 1.35), (0.12, 0.12, 2.7))
    put(frame, (-0.7, 2.8, 1.35), (0.12, 0.12, 2.7))
    put(paint, (-3.2, 5.4, 0.55), (4.2, 1.8, 0.55))
    put(paint, (-4.5, 4.7, 0.28), (0.55, 0.2, 0.55))
    put(paint, (-1.9, 4.7, 0.28), (0.55, 0.2, 0.55))
    put(paint, (-4.5, 6.1, 0.28), (0.55, 0.2, 0.55))
    put(paint, (-1.9, 6.1, 0.28), (0.55, 0.2, 0.55))
    # Site, so the house sits on ground instead of the HDRI horizon.
    grass = mat("grass", (0.25, 0.38, 0.16), 0.8, image=tex.get("grass"))
    put(grass, (6.0, 2.0, -0.04), (48.0, 36.0, 0.06))
    put(slab, (4.0, -2.2, 0.01), (14.0, 3.6, 0.04))
    # Glass balustrade on the cantilever.
    put(glass, (8.25, -2.05, 3.7), (16.2, 0.04, 1.0))
    put(frame, (8.25, -2.05, 4.2), (16.2, 0.05, 0.04))
    # Pale ceilings so the rooms are not the dark underside of the slab.
    ceiling = mat("ceiling", (0.92, 0.9, 0.86), 0.7)
    put(ceiling, (8.0, 6.0, 2.96), (15.4, 11.0, 0.04))
    put(ceiling, (8.0, 5.0, 6.15), (15.4, 13.0, 0.04))
    # Pool.
    put(water, (6.0, -6.5, -0.3), (7.0, 3.2, 0.4))
    put(stone, (6.0, -6.5, -0.05), (7.4, 3.6, 0.08))
    # Stair, simple treads.
    for i in range(16):
        put(timber, (14.8, 7.2 + i * 0.22, 0.15 + i * 0.2), (1.2, 0.28, 0.08))
    # Furniture. Real CC0 models, metres.
    place_model("painted_wooden_sofa", "sofa", (3.6, 4.6, 0), 1.0, math.pi)
    place_model("modern_arm_chair_01", "chair", (2.0, 5.4, 0), 1.0, 0.6)
    place_model("modern_coffee_table_01", "table", (3.8, 5.6, 0), 1.0, 0)
    rug = mat("rug", (0.42, 0.28, 0.18), 0.85)
    put(rug, (3.6, 5.2, 0.025), (3.4, 2.4, 0.015))
    place_model("fern_02", "roomplant", (1.6, 2.2, 0), 0.55, 0.2)
    place_model("dining_table", "dining", (12.2, 3.4, 0), 1.0, 0)
    place_model("dining_chair_02", "dchair", (11.2, 2.6, 0), 1.0, 0)
    place_model("old_bed_frame", "bed", (4.6, 3.6, 3.22), 1.0, 0)
    linen = mat("linen", (0.82, 0.78, 0.7), 0.7)
    put(linen, (4.6, 3.6, 3.55), (1.9, 1.15, 0.16))
    place_model("modern_ceiling_lamp_01", "lamp", (4.0, 4.8, 2.55), 1.0, 0, glow=True)
    place_model("hanging_industrial_lamp", "pendant", (14.6, 8.5, 2.5), 1.0, 0, glow=True)
    place_model("hanging_industrial_lamp", "pendant2", (4.5, 5.4, 5.7), 1.0, 0, glow=True)
    # Tree.
    place_model("island_tree_01", "tree", (-4.5, -2.0, 0), 1.0, 0.4)
    place_model("fern_02", "fern", (1.5, -1.2, 0), 1.3, 0)
    place_model("fern_02", "fern2", (14.0, -1.0, 0), 1.2, 1)


def main():
    spec = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(spec["textures"])
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(spec.get("samples", 80))
    scene.cycles.use_denoising = False
    scene.cycles.device = "CPU"
    scene.cycles.sample_clamp_indirect = 6.0
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        scene.view_settings.view_transform = "Filmic"
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(spec["hdri"])
    world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.55
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 5.0
    sun_data.color = (1.0, 0.62, 0.35)
    sun_data.angle = math.radians(8)
    sun = bpy.data.objects.new("sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(72), 0.1, math.radians(35))
    for name, loc, energy, size in (
        ("liv", (4.0, 4.0, 2.85), 180, 1.4),
        ("din", (12.0, 3.2, 2.85), 100, 1.0),
        ("bed", (4.5, 5.2, 6.0), 80, 0.8),
        ("stair", (14.5, 8.5, 2.6), 70, 0.5),
    ):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.size = size
        data.color = (1.0, 0.75, 0.5)
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = Vector(loc)
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    for view in spec["views"]:
        scene.render.resolution_x, scene.render.resolution_y = view["size"]
        cam_data.lens = view.get("lens", 35)
        scene.view_settings.exposure = view.get("exposure", 0.0)
        look_at(cam, view["eye"], view["target"])
        dest = Path(view["path"])
        dest.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(dest)
        bpy.ops.render.render(write_still=True)
        print("WROTE", dest)


if __name__ == "__main__":
    main()
