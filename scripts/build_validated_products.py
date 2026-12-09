"""Build the lamp, stool and crate with tools/blender_ops, then render them.

    blender -b --python scripts/build_validated_products.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from blender_ops.session import Session  # noqa: E402

OUT = ROOT / "projects" / "16-blender-ops" / "output"


def look(cam, eye, target):
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()


def render(path: Path, eye, target, lens=50):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 960
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(path)
    if bpy.data.objects.get("Cam") is None:
        data = bpy.data.cameras.new("Cam")
        cam = bpy.data.objects.new("Cam", data)
        scene.collection.objects.link(cam)
        world = bpy.data.worlds.new("World")
        scene.world = world
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.58, 0.62, 1)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
        sun = bpy.data.lights.new("Sun", "SUN")
        sun.energy = 3
        sun_obj = bpy.data.objects.new("Sun", sun)
        scene.collection.objects.link(sun_obj)
        sun_obj.rotation_euler = (0.9, 0.2, 0.4)
        fill = bpy.data.lights.new("Fill", "AREA")
        fill.energy = 40
        fill_obj = bpy.data.objects.new("Fill", fill)
        scene.collection.objects.link(fill_obj)
        fill_obj.location = (-0.4, -0.6, 0.5)
    else:
        cam = bpy.data.objects["Cam"]
    cam.data.lens = lens
    look(cam, eye, target)
    scene.camera = cam
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print("WROTE", path)


def export(stem: Path):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.select_set(True)
    stem.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(stem.with_suffix(".blend")))
    bpy.ops.export_scene.gltf(filepath=str(stem.with_suffix(".glb")), export_format="GLB", use_selection=True)
    bpy.ops.export_scene.fbx(filepath=str(stem.with_suffix(".fbx")), use_selection=True)
    try:
        bpy.ops.wm.stl_export(filepath=str(stem.with_suffix(".stl")), export_selected_objects=True)
    except (AttributeError, TypeError):
        bpy.ops.export_mesh.stl(filepath=str(stem.with_suffix(".stl")), use_selection=True)


def before(session: Session, name: str, size, location, eye, target, shot: str):
    session.call("add_box", name=name, size=size, location=location)
    session.call("assign_material", object=name, material="Placeholder", color=(0.65, 0.65, 0.67), roughness=0.6)
    session.call("check", object=name, size=size, tolerance=0.004, material="Placeholder", manifold=True)
    render(OUT / shot, eye, target)
    session.call("delete", object=name)


def lamp(session: Session):
    before(session, "LampBox", (0.16, 0.16, 0.223), (0, 0, 0.1115), (0.35, -0.35, 0.2), (0, 0, 0.1), "lamp-before.png")
    session.call("add_cylinder", name="LampBase", radius=0.055, depth=0.018, location=(0, 0, 0.009), vertices=32)
    session.call("add_cylinder", name="LampStem", radius=0.008, depth=0.12, location=(0, 0, 0.078), vertices=16)
    session.call("add_box", name="LampArm", size=(0.12, 0.012, 0.012), location=(0.05, 0, 0.15))
    session.call("add_cone", name="LampShade", radius=0.045, depth=0.055, location=(0.11, 0, 0.12))
    session.call("add_uv_sphere", name="LampBulb", radius=0.012, location=(0.11, 0, 0.105))
    for obj, mat, color, rough, metal, emission in (
        ("LampBase", "BrushedMetal", (0.55, 0.56, 0.58), 0.35, 0.9, 0),
        ("LampStem", "BrushedMetal", (0.55, 0.56, 0.58), 0.35, 0.9, 0),
        ("LampArm", "BrushedMetal", (0.55, 0.56, 0.58), 0.35, 0.9, 0),
        ("LampShade", "ShadeCloth", (0.85, 0.78, 0.62), 0.7, 0, 0.4),
        ("LampBulb", "Bulb", (1, 0.9, 0.7), 0.2, 0, 4),
    ):
        session.call("assign_material", object=obj, material=mat, color=color, roughness=rough, metallic=metal, emission=emission)
    session.call("subdivide", object="LampShade", levels=1)
    session.call("shade_smooth", object="LampShade")
    session.call("add_armature", name="LampRig", bone="Arm", head=(0, 0, 0.15), tail=(0.12, 0, 0.15), mesh="LampArm")
    session.call("keyframe_bone", armature="LampRig", bone="Arm", frame=1, rotation=(0, 0, 0))
    session.call("keyframe_bone", armature="LampRig", bone="Arm", frame=20, rotation=(0, math.radians(-20), 0))
    session.call("check", object="LampBase", min_vertices=24, manifold=True, material="BrushedMetal")
    session.call("check", object="LampShade", min_vertices=32, material="ShadeCloth")
    render(OUT / "lamp-after.png", (0.35, -0.35, 0.2), (0, 0, 0.1), 55)
    export(OUT / "DeskLamp")


def stool(session: Session):
    before(session, "StoolBox", (0.36, 0.36, 0.434), (0, 0, 0.217), (0.7, -0.7, 0.4), (0, 0, 0.2), "stool-before.png")
    session.call("add_box", name="StoolSeat", size=(0.36, 0.36, 0.022), location=(0, 0, 0.423))
    for index, (x, y) in enumerate(((-0.14, -0.14), (0.14, -0.14), (0.14, 0.14), (-0.14, 0.14))):
        session.call("add_cylinder", name=f"StoolLeg{index}", radius=0.016, depth=0.412, location=(x, y, 0.206), vertices=12)
    session.call("add_box", name="StoolStretcherX", size=(0.28, 0.02, 0.02), location=(0, 0, 0.18))
    session.call("add_box", name="StoolStretcherY", size=(0.02, 0.28, 0.02), location=(0, 0, 0.18))
    for name in ("StoolSeat", "StoolLeg0", "StoolLeg1", "StoolLeg2", "StoolLeg3", "StoolStretcherX", "StoolStretcherY"):
        session.call("assign_material", object=name, material="Oak", color=(0.55, 0.36, 0.2), roughness=0.55, metallic=0)
    session.call("check", object="StoolSeat", size=(0.36, 0.36, 0.022), tolerance=0.004, material="Oak", manifold=True)
    render(OUT / "stool-after.png", (0.7, -0.7, 0.45), (0, 0, 0.22), 45)
    export(OUT / "FourLegStool")


def crate(session: Session):
    before(session, "CrateBox", (1.0, 0.7, 0.55), (0, 0, 0.275), (1.6, -1.4, 0.7), (0, 0, 0.25), "crate-before.png")
    session.call("add_box", name="CrateFloor", size=(0.92, 0.62, 0.02), location=(0, 0, 0.01))
    for index, (x, y) in enumerate(((-0.46, -0.31), (0.46, -0.31), (0.46, 0.31), (-0.46, 0.31))):
        session.call("add_box", name=f"CratePost{index}", size=(0.04, 0.04, 0.55), location=(x, y, 0.275))
    for index, z in enumerate((0.08, 0.22, 0.36, 0.5)):
        session.call("add_box", name=f"CrateSide{index}", size=(0.92, 0.015, 0.08), location=(0, -0.33, z))
        session.call("add_box", name=f"CrateSideB{index}", size=(0.92, 0.015, 0.08), location=(0, 0.33, z))
    session.call("add_box", name="CrateLid", size=(0.96, 0.66, 0.02), location=(0, 0, 0.56))
    names = ["CrateFloor", "CrateLid"] + [f"CratePost{i}" for i in range(4)] + [f"CrateSide{i}" for i in range(4)] + [f"CrateSideB{i}" for i in range(4)]
    for name in names:
        session.call("assign_material", object=name, material="Pine", color=(0.62, 0.45, 0.28), roughness=0.6, metallic=0)
    session.call("check", object="CrateLid", material="Pine", manifold=True, min_vertices=8)
    render(OUT / "crate-after.png", (1.6, -1.4, 0.8), (0, 0, 0.28), 40)
    export(OUT / "Crate")


def main():
    # Each product starts from an empty file so its log and blend stay separate.
    for name, builder in (("lamp", lamp), ("stool", stool), ("crate", crate)):
        session = Session(OUT / f"{name}-ops.json")
        builder(session)
        report = session.scene_report()
        print(name, "objects", len(report["objects"]), "failed", report["failed"])


if __name__ == "__main__":
    main()
