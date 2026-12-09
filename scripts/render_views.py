"""Eevee stills of a real GLB, plus portable exports of that same import.

    blender --background --python scripts/render_views.py -- spec.json

spec.json keys: glb, blend, obj, gltf, views [{name, eye, target, lens, size}],
optional palette {object name: [r, g, b]}, optional explode [{name, offset}].
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def mesh_objects():
    return [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]


def _transmission_input(bsdf):
    for name in ("Transmission Weight", "Transmission"):
        if name in bsdf.inputs:
            return bsdf.inputs[name]
    return None


def apply_materials(palette):
    """Colour by discipline, or by the GLB vertex colours.

    On the massing mesh the window boxes are the only vertices with blue
    above red. Those faces transmit so a room is not a sealed box.
    """
    for obj in mesh_objects():
        mat = bpy.data.materials.new(obj.name + "-mat")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Roughness"].default_value = 0.55
        colour = None if palette is None else palette.get(obj.name)
        if colour is not None:
            bsdf.inputs["Base Color"].default_value = (colour[0], colour[1], colour[2], 1)
        elif obj.data.color_attributes:
            nt = mat.node_tree
            vertex = nt.nodes.new("ShaderNodeVertexColor")
            vertex.layer_name = obj.data.color_attributes[0].name
            nt.links.new(vertex.outputs["Color"], bsdf.inputs["Base Color"])
            separate = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(vertex.outputs["Color"], separate.inputs["Color"])
            blue_over_red = nt.nodes.new("ShaderNodeMath")
            blue_over_red.operation = "SUBTRACT"
            nt.links.new(separate.outputs["Blue"], blue_over_red.inputs[0])
            nt.links.new(separate.outputs["Red"], blue_over_red.inputs[1])
            is_glass = nt.nodes.new("ShaderNodeMath")
            is_glass.operation = "GREATER_THAN"
            is_glass.inputs[1].default_value = 0.04
            nt.links.new(blue_over_red.outputs[0], is_glass.inputs[0])
            scaled = nt.nodes.new("ShaderNodeMath")
            scaled.operation = "MULTIPLY"
            scaled.inputs[1].default_value = 0.9
            nt.links.new(is_glass.outputs[0], scaled.inputs[0])
            socket = _transmission_input(bsdf)
            if socket is not None:
                nt.links.new(scaled.outputs[0], socket)
                mat.use_screen_refraction = True
                mat.blend_method = "HASHED"
                mat.shadow_method = "HASHED"
        else:
            bsdf.inputs["Base Color"].default_value = (0.78, 0.75, 0.68, 1)
        obj.data.materials.clear()
        obj.data.materials.append(mat)


def look_at(cam, eye, target):
    cam.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def export_meshes(obj_path, gltf_path):
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    meshes = mesh_objects()
    if meshes:
        bpy.context.view_layer.objects.active = meshes[0]
    if obj_path:
        bpy.ops.wm.obj_export(
            filepath=obj_path,
            export_selected_objects=True,
            export_materials=False,
        )
    if gltf_path:
        bpy.ops.export_scene.gltf(
            filepath=gltf_path,
            export_format="GLTF_SEPARATE",
            use_selection=True,
        )


def main():
    spec = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=spec["glb"])
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 16
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True
            scene.eevee.gtao_distance = 2.5
            scene.eevee.gtao_factor = 1.4
        if hasattr(scene.eevee, "use_ssr_refraction"):
            scene.eevee.use_ssr = True
            scene.eevee.use_ssr_refraction = True

    world = bpy.data.worlds.new("studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.93, 0.91, 0.87, 1)
    bg.inputs[1].default_value = 0.45

    apply_materials(spec.get("palette"))
    names = [obj.name for obj in mesh_objects()]
    print("MESHES", names)

    points = []
    for obj in mesh_objects():
        for corner in obj.bound_box:
            points.append(obj.matrix_world @ Vector(corner))
    centre = sum(points, Vector()) / len(points)

    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 4.5
    sun = bpy.data.objects.new("sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (0.9, 0.15, 0.7)

    area_data = bpy.data.lights.new("fill", "AREA")
    area_data.energy = 25
    area_data.size = 16
    area = bpy.data.objects.new("fill", area_data)
    scene.collection.objects.link(area)
    area.location = centre + Vector((0, 8, 6))
    area.rotation_euler = (0.6, 0, 0.4)

    # Small lights in the rooms. The massing glass is a solid box, so a sun
    # outside does not reach an interior camera on its own.
    # Blender's glTF import is Z-up: (plan X, plan Y, height), in metres.
    for name, loc, energy in (
        ("room-living", (2.5, 4.0, 2.2), 30),
        ("room-stair", (7.6, 10.4, 2.2), 24),
        ("room-gallery", (5.8, 6.4, 5.2), 18),
        ("room-court", (8.6, 6.4, 6.0), 30),
    ):
        data = bpy.data.lights.new(name, "POINT")
        data.energy = energy
        data.shadow_soft_size = 0.4
        lamp = bpy.data.objects.new(name, data)
        scene.collection.objects.link(lamp)
        lamp.location = Vector(loc)

    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.clip_start = 0.05
    cam_data.clip_end = 80

    blend = spec.get("blend")
    if blend:
        Path(blend).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
    export_meshes(spec.get("obj"), spec.get("gltf"))

    def render(view):
        w, h = view["size"]
        scene.render.resolution_x = int(w)
        scene.render.resolution_y = int(h)
        cam_data.lens = float(view.get("lens", 35))
        look_at(cam, view["eye"], view["target"])
        dest = Path(view["path"])
        dest.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(dest)
        bpy.ops.render.render(write_still=True)
        print("WROTE", dest)

    for view in spec["views"]:
        render(view)

    for shot in spec.get("explode", []):
        shifted = []
        for item in shot["offsets"]:
            obj = scene.objects.get(item["name"])
            if obj is None:
                raise SystemExit(f"missing mesh {item['name']} in {names}")
            delta = Vector(item["offset"])
            obj.location = obj.location + delta
            shifted.append((obj, delta))
        render(shot["view"])
        for obj, delta in shifted:
            obj.location = obj.location - delta


if __name__ == "__main__":
    main()
