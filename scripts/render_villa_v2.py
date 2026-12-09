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
    """Force a warm-white lamp. Missing emissive maps were rendering magenta."""
    warm = (1.0, 0.9, 0.75, 1.0)
    for obj in objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            material = slot.material
            if material is None or not material.use_nodes:
                continue
            for node in material.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Color"].default_value = warm
                    node.inputs["Emission Strength"].default_value = 1.5
                    node.inputs["Base Color"].default_value = warm
                if node.type == "EMISSION":
                    if "Color" in node.inputs:
                        node.inputs["Color"].default_value = warm
                    if "Strength" in node.inputs:
                        node.inputs["Strength"].default_value = 1.5


def lawn(material, blade_mat, x0, y0, x1, y1, density=220):
    """A plane outside the house, with short blades. Scale is applied so points stay on the patch."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, 0.0))
    patch = bpy.context.object
    patch.scale = (abs(x1 - x0), abs(y1 - y0), 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    patch.data.materials.append(material)
    mesh = bpy.data.meshes.new("blade")
    mesh.from_pydata([(0, 0, 0), (0.012, 0, 0), (0.005, 0.004, 0.07)], [], [(0, 1, 2)])
    mesh.materials.append(blade_mat)
    blade = bpy.data.objects.new("blade", mesh)
    bpy.context.scene.collection.objects.link(blade)
    blade.hide_render = True
    blade.hide_set(True)
    ng = bpy.data.node_groups.new(f"Lawn{x0:.0f}{y0:.0f}", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gin = ng.nodes.new("NodeGroupInput")
    gout = ng.nodes.new("NodeGroupOutput")
    dist = ng.nodes.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = "RANDOM"
    dist.inputs["Density"].default_value = density
    info = ng.nodes.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value = blade
    info.transform_space = "RELATIVE"
    inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(gin.outputs["Geometry"], dist.inputs["Mesh"])
    ng.links.new(dist.outputs["Points"], inst.inputs["Points"])
    ng.links.new(info.outputs["Geometry"], inst.inputs["Instance"])
    ng.links.new(inst.outputs["Instances"], gout.inputs["Geometry"])
    mod = patch.modifiers.new("Grass", "NODES")
    mod.node_group = ng
    return patch


def clone_empty(src, loc, rot_z=0.0, scale=1.0):
    empty = src.copy()
    empty.location = Vector(loc)
    empty.rotation_euler.z = rot_z
    empty.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(empty)
    for child in list(src.children):
        copy = child.copy()
        copy.parent = empty
        copy.data = child.data
        bpy.context.scene.collection.objects.link(copy)
    return empty


def place_model(folder, name, loc, scale=1.0, rot_z=0.0, glow=False):
    path = MODELS / folder / f"{folder}_1k.gltf"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    newcomers = [o for o in bpy.data.objects if o not in before]
    if not any(o.type == "MESH" for o in newcomers):
        return None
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
    return empty


def wall_run(material, x0, x1, y, z0, z1, thickness=0.2):
    put(material, ((x0 + x1) / 2, y, (z0 + z1) / 2), (x1 - x0, thickness, z1 - z0))


def wall_with_gaps(material, glass_m, frame_m, x0, x1, y, z0, z1, gaps):
    """A wall along X. Each gap is (x0, x1, sill, head). Glass is only in the gaps."""
    marks = [x0]
    for gap0, gap1, _sill, _head in gaps:
        marks.extend((gap0, gap1))
    marks.append(x1)
    for i in range(0, len(marks), 2):
        wall_run(material, marks[i], marks[i + 1], y, z0, z1)
    for gap0, gap1, sill, head in gaps:
        wall_run(material, gap0, gap1, y, z0, sill)
        wall_run(material, gap0, gap1, y, head, z1)
        put(glass_m, ((gap0 + gap1) / 2, y, (sill + head) / 2), (gap1 - gap0 - 0.06, 0.03, head - sill - 0.05))
        x = gap0
        while x <= gap1 + 0.01:
            put(frame_m, (x, y, (sill + head) / 2), (0.04, 0.08, head - sill))
            x += 0.85


def build(tex):
    plaster = mat("plaster", (0.9, 0.88, 0.84), 0.7, image=tex["plaster"])
    stone = mat("stone", (0.55, 0.52, 0.48), 0.75, image=tex["stone"], scale=4)
    timber = mat("timber", (0.45, 0.28, 0.16), 0.5, image=tex["timber"], scale=3)
    glass = mat("glass", (0.8, 0.88, 0.92), 0.04, transmission=1.0)
    frame = mat("frame", (0.25, 0.26, 0.28), 0.3, 0.7, image=tex["metal"])
    slab = mat("slab", (0.75, 0.73, 0.7), 0.6, image=tex["concrete"])
    floor = mat("floor", (0.55, 0.38, 0.22), 0.45, image=tex["timber"], scale=3)
    cove = mat("cove", (1.0, 0.93, 0.82), 0.5, emission=4.0)
    water = mat("water", (0.15, 0.4, 0.48), 0.05, transmission=0.8)
    paint = mat("paint", (0.15, 0.16, 0.18), 0.35, 0.4)
    ceiling = mat("ceiling", (0.97, 0.97, 0.96), 0.85)
    rugm = mat("rug", (0.35, 0.32, 0.38), 0.9)
    linen = mat("linen", (0.9, 0.88, 0.84), 0.75)
    grass = mat("grass", (0.32, 0.48, 0.2), 0.9, image=tex.get("grass"), scale=14)
    blade = mat("blade", (0.2, 0.42, 0.14), 0.8)
    hedge_mat = mat("hedge", (0.16, 0.36, 0.14), 0.85, image=tex.get("grass"), scale=8)
    fabric = mat("fabric", (0.75, 0.73, 0.68), 0.8)
    screen = mat("screen", (0.05, 0.06, 0.07), 0.3, emission=0.4)

    # Main bar, 16 x 12 x 3.2. South windows are openings.
    wall_with_gaps(plaster, glass, frame, 0, 16, 0.1, 0, 3.2, [(4.0, 9.0, 0.2, 2.8), (10.0, 15.0, 0.4, 2.8)])
    wall_run(plaster, 0, 16, 11.9, 0, 3.2)
    put(stone, (0.08, 6.0, 1.6), (0.16, 12.0, 3.2))
    put(plaster, (15.9, 2.0, 1.6), (0.2, 4.0, 3.2))
    put(plaster, (15.9, 8.6, 1.6), (0.2, 6.8, 3.2))
    put(glass, (15.9, 6.4, 1.5), (0.03, 2.4, 2.2))
    y = 0.6
    while y < 11.5:
        put(timber, (-0.06, y, 1.7), (0.05, 0.06, 2.2))
        y += 0.18
    # Guest wing, lower roof at 2.9, offset to the east.
    put(plaster, (19.5, 3.1, 1.45), (7.0, 0.2, 2.9))
    put(plaster, (19.5, 11.9, 1.45), (7.0, 0.2, 2.9))
    put(plaster, (22.9, 7.5, 1.45), (0.2, 9.0, 2.9))
    put(glass, (22.85, 6.8, 1.4), (0.03, 3.6, 1.6))
    put(slab, (19.5, 7.5, 2.8), (7.2, 9.2, 0.16))
    # Stepped upper floor. Two bedrooms, a bath, and a south balcony.
    put(slab, (5.4, 2.8, 3.1), (11.4, 10.2, 0.2))
    wall_with_gaps(
        plaster, glass, frame, -0.2, 11.0, 0.12, 3.2, 6.4,
        [(0.8, 4.6, 3.6, 6.0), (5.6, 10.0, 3.6, 6.0)],
    )
    put(plaster, (5.3, 2.3, 4.8), (0.16, 4.0, 3.0))
    put(plaster, (2.0, 4.5, 4.8), (3.4, 0.16, 3.0))
    put(fabric, (0.7, 0.28, 4.7), (0.12, 0.08, 2.2))
    put(fabric, (4.7, 0.28, 4.7), (0.12, 0.08, 2.2))
    put(fabric, (5.5, 0.28, 4.7), (0.12, 0.08, 2.2))
    put(fabric, (10.1, 0.28, 4.7), (0.12, 0.08, 2.2))
    wall_run(plaster, -0.2, 11.0, 7.7, 3.2, 6.4)
    put(plaster, (-0.1, 2.8, 4.8), (0.2, 10.0, 3.2))
    put(plaster, (10.9, 2.8, 4.8), (0.2, 10.0, 3.2))
    put(slab, (5.4, 2.8, 6.52), (13.0, 11.6, 0.18))
    put(frame, (5.4, -2.7, 6.25), (13.0, 0.1, 0.45))
    put(glass, (5.4, -2.35, 3.75), (11.0, 0.03, 0.9))
    # White ceilings and a warm cove, not a tinted soffit.
    put(ceiling, (8.0, 6.0, 2.88), (15.6, 11.6, 0.05))
    put(ceiling, (19.5, 7.5, 2.58), (6.6, 8.4, 0.04))
    put(ceiling, (5.4, 2.8, 6.15), (10.6, 9.2, 0.05))
    put(cove, (4.5, 3.5, 2.98), (6.0, 0.08, 0.04))
    put(cove, (3.5, 1.5, 6.18), (5.0, 0.08, 0.04))
    put(floor, (8.0, 6.0, 0.02), (15.6, 11.4, 0.03))
    put(floor, (19.5, 7.5, 0.02), (6.4, 8.2, 0.03))
    put(floor, (5.4, 2.6, 3.22), (10.6, 9.4, 0.03))
    # Carport and car, west, in the wide hero.
    put(slab, (-3.3, 5.2, 2.7), (6.2, 6.0, 0.1))
    put(frame, (-6.2, 2.4, 1.35), (0.12, 0.12, 2.7))
    put(frame, (-0.4, 2.4, 1.35), (0.12, 0.12, 2.7))
    put(paint, (-3.2, 3.5, 0.48), (4.3, 1.75, 0.42))
    put(glass, (-2.9, 3.5, 0.95), (2.1, 1.55, 0.48))
    for wx, wy in ((-4.6, 2.8), (-1.8, 2.8), (-4.6, 4.2), (-1.8, 4.2)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.32, depth=0.22, location=(wx, wy, 0.32))
        wheel = bpy.context.object
        wheel.rotation_euler = (0, math.radians(90), 0)
        wheel.data.materials.append(paint)
    # Lawn stays outside the walls. Short blades, a hedge, and a path.
    lawn(grass, blade, -2.0, -8.2, 20.0, -0.35, 260)
    lawn(grass, blade, -10.0, 0.2, -0.4, 12.5, 180)
    lawn(grass, blade, 23.2, 2.5, 28.0, 12.5, 160)
    put(hedge_mat, (8.0, -7.2, 0.55), (16.0, 0.7, 1.1))
    put(slab, (6.5, -2.4, 0.02), (3.2, 4.2, 0.04))
    put(water, (5.0, -5.0, -0.18), (6.0, 3.0, 0.28))
    put(stone, (5.0, -5.0, 0.0), (6.6, 3.6, 0.06))
    # Stair treads and a handrail.
    for i in range(14):
        put(timber, (12.4, 8.2 + i * 0.24, 0.12 + i * 0.22), (1.1, 0.26, 0.06))
        put(frame, (13.05, 8.2 + i * 0.24, 0.55 + i * 0.22), (0.04, 0.04, 0.7))
    put(frame, (13.05, 9.7, 2.15), (0.06, 3.2, 0.05))
    put(screen, (11.6, 9.2, 1.7), (0.04, 0.16, 0.28))
    # Living. Sofa 02 is the modern fabric/leather sofa, not the painted antique.
    place_model("sofa_02", "sofa", (4.2, 3.6, 0), 1.0, math.pi)
    place_model("modern_arm_chair_01", "chair", (2.2, 4.6, 0), 1.0, 0.8)
    place_model("modern_coffee_table_01", "table", (4.0, 4.8, 0), 1.0, 0)
    put(rugm, (4.0, 4.2, 0.02), (3.6, 2.6, 0.015))
    place_model("fern_02", "roomplant", (1.2, 2.2, 0), 0.45, 0.3)
    place_model("fern_02", "roomplant2", (7.2, 2.0, 0), 0.4, 1.1)
    put(paint, (0.18, 4.8, 1.35), (0.08, 1.9, 1.15))
    put(screen, (0.24, 4.8, 1.38), (0.03, 1.6, 0.9))
    put(timber, (0.22, 4.8, 0.42), (0.35, 1.8, 0.4))
    place_model("dining_table", "dining", (12.4, 3.6, 0), 1.0, 0)
    place_model("dining_chair_02", "dchair", (11.4, 2.8, 0), 1.0, 0.4)
    place_model("modern_ceiling_lamp_01", "livlamp", (4.2, 4.0, 2.7), 1.0, 0, glow=True)
    place_model("modern_ceiling_lamp_01", "stairlamp", (12.6, 9.4, 2.5), 1.0, 0, glow=True)
    # Bedroom, fully furnished, on the upper floor.
    put(timber, (2.5, 2.6, 3.7), (1.7, 0.08, 0.9))
    put(linen, (2.5, 1.7, 3.48), (1.6, 2.0, 0.22))
    put(fabric, (2.5, 1.5, 3.62), (1.5, 1.5, 0.1))
    put(linen, (2.1, 2.4, 3.72), (0.45, 0.32, 0.12))
    put(linen, (2.9, 2.4, 3.72), (0.45, 0.32, 0.12))
    put(rugm, (2.6, 1.8, 3.24), (2.8, 2.4, 0.02))
    place_model("side_table_01", "sideL", (1.3, 2.2, 3.22), 1.0, 0)
    place_model("modern_wooden_cabinet", "wardrobe", (4.7, 2.4, 3.22), 1.0, math.pi / 2)
    place_model("modern_ceiling_lamp_01", "bedlamp", (2.6, 2.0, 5.5), 1.0, 0, glow=True)
    tree = place_model("island_tree_01", "tree", (-7.5, -1.2, 0), 1.05, 0.4)
    clone_empty(tree, (18.5, -1.0, 0), 1.2, 0.9)
    clone_empty(tree, (7.5, 14.5, 0), 0.3, 0.85)
    fern = place_model("fern_02", "fern", (1.0, -1.3, 0), 1.15, 0)
    clone_empty(fern, (9.2, -1.2, 0), 0.8, 1.05)
    clone_empty(fern, (-1.2, 3.5, 0), 1.4, 0.9)
    clone_empty(fern, (15.2, 1.2, 0), 0.5, 1.0)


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
        scene.view_settings.look = "AgX - Base Contrast"
    except TypeError:
        scene.view_settings.view_transform = "Filmic"
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(spec["hdri"])
    world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.28
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 1.6
    sun_data.color = (1.0, 0.5, 0.28)
    sun_data.angle = math.radians(8)
    sun = bpy.data.objects.new("sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(84), 0.05, math.radians(28))
    for name, loc, energy, size in (
        ("liv", (4.2, 4.0, 2.55), 220, 1.8),
        ("din", (12.4, 3.6, 2.9), 50, 1.2),
        ("bed", (2.5, 1.8, 5.6), 70, 1.2),
        ("stair", (12.6, 9.2, 2.7), 40, 0.6),
        ("win1", (6.5, 0.7, 1.6), 90, 3.2),
        ("win2", (12.5, 0.7, 1.6), 70, 2.8),
        ("win3", (2.6, 0.55, 4.7), 50, 2.2),
    ):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.size = size
        data.color = (1.0, 0.94, 0.86)
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = Vector(loc)
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    for view in spec["views"]:
        scene.render.resolution_x, scene.render.resolution_y = view["size"]
        if view.get("ortho"):
            cam_data.type = "ORTHO"
            cam_data.ortho_scale = float(view.get("ortho", 32))
        else:
            cam_data.type = "PERSP"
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
