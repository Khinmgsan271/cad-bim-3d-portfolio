"""Run one checked Blender operation, then read the scene back.

Inspired by the public description of MifBlender
(https://github.com/mifsopo1/mifblender): validate first, read back after,
and record the call. This module is our own and runs inside
``blender -b --python``. It does not import MifBlender.
"""

from __future__ import annotations

import json
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

from blender_ops.validate import OpError, clean


def _mesh_facts(obj) -> dict:
    mesh = obj.data
    counts = {"vertices": len(mesh.vertices), "faces": len(mesh.polygons)}
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.edges.ensure_lookup_table()
    open_edges = sum(1 for edge in bm.edges if len(edge.link_faces) != 2)
    bm.free()
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [corner.x for corner in corners]
    ys = [corner.y for corner in corners]
    zs = [corner.z for corner in corners]
    size = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    scale = tuple(float(part) for part in obj.scale)
    material = obj.material_slots[0].name if obj.material_slots and obj.material_slots[0].material else None
    return {
        "exists": True,
        "type": obj.type,
        "vertices": counts["vertices"],
        "faces": counts["faces"],
        "size": [round(part, 5) for part in size],
        "scale": [round(part, 5) for part in scale],
        "scale_applied": all(abs(part - 1.0) < 1e-4 for part in scale),
        "manifold": open_edges == 0 and counts["faces"] > 0,
        "open_edges": open_edges,
        "material": material,
    }


def _facts(name: str) -> dict:
    obj = bpy.data.objects.get(name)
    if obj is None:
        return {"exists": False, "name": name}
    if obj.type != "MESH":
        bones = list(obj.data.bones) if obj.type == "ARMATURE" else []
        return {"exists": True, "name": name, "type": obj.type, "bones": [bone.name for bone in bones]}
    facts = _mesh_facts(obj)
    facts["name"] = name
    return facts


class Session:
    def __init__(self, log_path: Path):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.entries: list[dict] = []
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def call(self, op: str, **raw):
        try:
            args = clean(op, raw)
        except OpError as exc:
            self._write({"op": op, "ok": False, "stage": "validate", "error": str(exc), "arguments": _safe(raw)})
            raise
        try:
            self._run(op, args)
            bpy.ops.ed.undo_push(message=op)
            undo = True
        except RuntimeError as exc:
            undo = False
            if "undo" not in str(exc).lower():
                self._write({"op": op, "ok": False, "stage": "run", "error": str(exc)})
                raise
        read = _facts(args.get("object") or args.get("name") or args.get("armature"))
        problems = _expect(args, read) if op == "check" else []
        entry = {"op": op, "ok": not problems, "undo_step": undo, "arguments": args, "read_back": read, "problems": problems}
        self._write(entry)
        if problems:
            raise OpError("; ".join(problems))
        return read

    def _run(self, op: str, args: dict) -> None:
        if op == "add_box":
            bpy.ops.mesh.primitive_cube_add(size=1, location=args["location"])
            obj = bpy.context.object
            obj.name = args["name"]
            _fit(obj, args["size"])
        elif op == "add_cylinder":
            bpy.ops.mesh.primitive_cylinder_add(
                radius=args["radius"], depth=args["depth"], vertices=args["vertices"], location=args["location"]
            )
            bpy.context.object.name = args["name"]
        elif op == "add_uv_sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(radius=args["radius"], location=args["location"])
            bpy.context.object.name = args["name"]
        elif op == "add_cone":
            bpy.ops.mesh.primitive_cone_add(radius1=args["radius"], radius2=args["radius"] * 0.72, depth=args["depth"], location=args["location"])
            bpy.context.object.name = args["name"]
        elif op == "assign_material":
            obj = _need(args["object"])
            mat = bpy.data.materials.get(args["material"]) or bpy.data.materials.new(args["material"])
            mat.use_nodes = True
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Base Color"].default_value = (*args["color"], 1)
            bsdf.inputs["Roughness"].default_value = args["roughness"]
            bsdf.inputs["Metallic"].default_value = args["metallic"]
            if args["emission"] and "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (*args["color"], 1)
                bsdf.inputs["Emission Strength"].default_value = args["emission"]
            if obj.data.materials:
                obj.data.materials[0] = mat
            else:
                obj.data.materials.append(mat)
        elif op == "shade_smooth":
            _need(args["object"]).data.polygons.foreach_set("use_smooth", [True] * len(_need(args["object"]).data.polygons))
        elif op == "apply_scale":
            obj = _need(args["object"])
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        elif op == "subdivide":
            obj = _need(args["object"])
            mod = obj.modifiers.new("Subsurf", "SUBSURF")
            mod.levels = args["levels"]
            mod.render_levels = args["levels"]
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
        elif op == "delete":
            obj = _need(args["object"])
            bpy.data.objects.remove(obj, do_unlink=True)
        elif op == "add_armature":
            bpy.ops.object.armature_add(location=(0, 0, 0))
            arm = bpy.context.object
            arm.name = args["name"]
            bpy.ops.object.mode_set(mode="EDIT")
            bone = arm.data.edit_bones[0]
            bone.name = args["bone"]
            bone.head = args["head"]
            bone.tail = args["tail"]
            bpy.ops.object.mode_set(mode="OBJECT")
            mesh = _need(args["mesh"])
            world = mesh.matrix_world.copy()
            mesh.parent = arm
            mesh.parent_type = "BONE"
            mesh.parent_bone = args["bone"]
            bpy.context.view_layer.update()
            mesh.matrix_world = world
        elif op == "keyframe_bone":
            arm = _need(args["armature"])
            pose = arm.pose.bones[args["bone"]]
            pose.rotation_mode = "XYZ"
            pose.rotation_euler = args["rotation"]
            pose.keyframe_insert(data_path="rotation_euler", frame=args["frame"])
        elif op == "check":
            _need(args["object"])
        else:
            raise OpError(f"no runner for {op}")

    def scene_report(self) -> dict:
        objects = []
        for obj in bpy.data.objects:
            if obj.type == "MESH":
                facts = _mesh_facts(obj)
                facts["name"] = obj.name
                objects.append(facts)
            else:
                objects.append({"name": obj.name, "type": obj.type, "exists": True})
        report = {"objects": objects, "operations": len(self.entries), "failed": sum(1 for entry in self.entries if not entry["ok"])}
        self.log_path.with_name(self.log_path.stem + "-scene.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return report

    def _write(self, entry: dict) -> None:
        self.entries.append(entry)
        self.log_path.write_text(json.dumps(self.entries, indent=2) + "\n", encoding="utf-8")


def _need(name: str):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise OpError(f"{name} is not in the scene")
    return obj


def _fit(obj, size) -> None:
    """Set a cube's world size to ``size`` and apply that scale."""
    obj.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    facts = _mesh_facts(obj)
    current = facts["size"]
    obj.scale = tuple(wanted / max(have, 1e-9) for wanted, have in zip(size, current))
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.select_set(False)


def _expect(args: dict, read: dict) -> list[str]:
    problems = []
    if not read.get("exists"):
        return [f"{args['object']} is missing"]
    if "min_vertices" in args and read.get("vertices", 0) < args["min_vertices"]:
        problems.append(f"vertices {read.get('vertices')} < {args['min_vertices']}")
    if args.get("manifold") and not read.get("manifold"):
        problems.append("mesh is not manifold")
    if "material" in args and read.get("material") != args["material"]:
        problems.append(f"material is {read.get('material')}")
    if "size" in args:
        for index, (got, wanted) in enumerate(zip(read.get("size", (0, 0, 0)), args["size"])):
            if abs(got - wanted) > args["tolerance"]:
                problems.append(f"axis {index} is {got}, expected {wanted}")
    if read.get("type") == "MESH" and not read.get("scale_applied"):
        problems.append(f"scale is {read.get('scale')}")
    return problems


def _safe(raw: dict) -> dict:
    out = {}
    for key, value in raw.items():
        if isinstance(value, tuple):
            out[key] = list(value)
        else:
            out[key] = value
    return out
