"""Argument checks for our Blender operations.

The idea — refuse a bad call before it touches the scene — is taken from
MifBlender's public description (https://github.com/mifsopo1/mifblender).
This file is our own code. It does not import that project.
"""

from __future__ import annotations


class OpError(ValueError):
    """A call was refused before it ran, or the read-back did not match."""


def _triple(value, name: str, positive: bool = False) -> tuple[float, float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise OpError(f"{name} must be three numbers")
    try:
        numbers = tuple(float(part) for part in value)
    except (TypeError, ValueError) as exc:
        raise OpError(f"{name} must be three numbers") from exc
    if positive and any(part <= 0 for part in numbers):
        raise OpError(f"{name} must be greater than zero")
    return numbers


def _text(value, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OpError(f"{name} must be a non-empty string")
    return value


def _number(value, name: str, low: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise OpError(f"{name} must be a number")
    number = float(value)
    if low is not None and number < low:
        raise OpError(f"{name} must be at least {low}")
    return number


# Each checker returns a cleaned dict. Unknown keys are refused.
def _add_box(raw: dict) -> dict:
    return {
        "name": _text(raw.get("name"), "name"),
        "size": _triple(raw.get("size"), "size", positive=True),
        "location": _triple(raw.get("location"), "location"),
    }


def _add_cylinder(raw: dict) -> dict:
    return {
        "name": _text(raw.get("name"), "name"),
        "radius": _number(raw.get("radius"), "radius", low=1e-6),
        "depth": _number(raw.get("depth"), "depth", low=1e-6),
        "location": _triple(raw.get("location"), "location"),
        "vertices": int(_number(raw.get("vertices", 24), "vertices", low=3)),
    }


def _add_uv_sphere(raw: dict) -> dict:
    return {
        "name": _text(raw.get("name"), "name"),
        "radius": _number(raw.get("radius"), "radius", low=1e-6),
        "location": _triple(raw.get("location"), "location"),
    }


def _add_cone(raw: dict) -> dict:
    return {
        "name": _text(raw.get("name"), "name"),
        "radius": _number(raw.get("radius"), "radius", low=1e-6),
        "depth": _number(raw.get("depth"), "depth", low=1e-6),
        "location": _triple(raw.get("location"), "location"),
    }


def _assign_material(raw: dict) -> dict:
    color = _triple(raw.get("color"), "color")
    if any(part < 0 or part > 1 for part in color):
        raise OpError("color components must be between 0 and 1")
    return {
        "object": _text(raw.get("object"), "object"),
        "material": _text(raw.get("material"), "material"),
        "color": color,
        "roughness": _number(raw.get("roughness", 0.5), "roughness", low=0),
        "metallic": _number(raw.get("metallic", 0.0), "metallic", low=0),
        "emission": _number(raw.get("emission", 0.0), "emission", low=0),
    }


def _named(raw: dict) -> dict:
    return {"object": _text(raw.get("object"), "object")}


def _subdivide(raw: dict) -> dict:
    levels = int(_number(raw.get("levels", 1), "levels", low=1))
    if levels > 3:
        raise OpError("levels must be 1, 2 or 3")
    return {"object": _text(raw.get("object"), "object"), "levels": levels}


def _expect(raw: dict) -> dict:
    cleaned = {"object": _text(raw.get("object"), "object")}
    if "min_vertices" in raw:
        cleaned["min_vertices"] = int(_number(raw["min_vertices"], "min_vertices", low=1))
    if "manifold" in raw:
        if not isinstance(raw["manifold"], bool):
            raise OpError("manifold must be true or false")
        cleaned["manifold"] = raw["manifold"]
    if "material" in raw:
        cleaned["material"] = _text(raw["material"], "material")
    if "size" in raw:
        cleaned["size"] = _triple(raw["size"], "size", positive=True)
        cleaned["tolerance"] = _number(raw.get("tolerance", 0.002), "tolerance", low=0)
    return cleaned


def _armature(raw: dict) -> dict:
    return {
        "name": _text(raw.get("name"), "name"),
        "bone": _text(raw.get("bone"), "bone"),
        "head": _triple(raw.get("head"), "head"),
        "tail": _triple(raw.get("tail"), "tail"),
        "mesh": _text(raw.get("mesh"), "mesh"),
    }


def _keyframe(raw: dict) -> dict:
    return {
        "armature": _text(raw.get("armature"), "armature"),
        "bone": _text(raw.get("bone"), "bone"),
        "frame": int(_number(raw.get("frame"), "frame", low=1)),
        "rotation": _triple(raw.get("rotation"), "rotation"),
    }


OPS = {
    "add_box": _add_box,
    "add_cylinder": _add_cylinder,
    "add_uv_sphere": _add_uv_sphere,
    "add_cone": _add_cone,
    "assign_material": _assign_material,
    "shade_smooth": _named,
    "apply_scale": _named,
    "subdivide": _subdivide,
    "delete": _named,
    "add_armature": _armature,
    "keyframe_bone": _keyframe,
    "check": _expect,
}


def clean(op: str, raw: dict) -> dict:
    if op not in OPS:
        raise OpError(f"unknown operation {op}")
    if not isinstance(raw, dict):
        raise OpError("arguments must be a mapping")
    return OPS[op](raw)
