#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 letilav0
"""Export a Blender armature clip to a VISE .vanim.json spec or a GTA VI .zcd.

Conversion helpers do not import bpy. Inside Blender the same module registers
File -> Export -> VISE GTA VI Animation (.zcd / .vanim.json).

    py -3 -I tools/blender/vise_zcd_export.py --spec clip.vanim.json --out clip.zcd
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

try:
    import bpy
    from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty
    from bpy_extras.io_utils import ExportHelper
except ImportError:  # headless tests and CLI
    bpy = None

_COMPONENTS = {
    "boneRotation": 4,
    "boneTranslation": 3,
    "boneScale": 3,
    "genericControl": 1,
}

# Mixamo / Rigify names folded to lowercase, prefixes stripped, mapped onto
# the GTA VI skeleton names hashed by scripts/stream-anim/zcd_write.py.
_BONE_ALIASES = {
    "hips": "skel_pelvis",
    "pelvis": "skel_pelvis",
    "root": "skel_root",
    "spine": "skel_spine0",
    "spine1": "skel_spine1",
    "spine2": "skel_spine2",
    "spine3": "skel_spine3",
    "neck": "skel_neck",
    "head": "skel_head",
    "leftshoulder": "skel_l_clavicle",
    "rightshoulder": "skel_r_clavicle",
    "leftarm": "skel_l_upperarm",
    "rightarm": "skel_r_upperarm",
    "leftforearm": "skel_l_forearm",
    "rightforearm": "skel_r_forearm",
    "lefthand": "skel_l_hand",
    "righthand": "skel_r_hand",
    "leftupleg": "skel_l_thigh",
    "rightupleg": "skel_r_thigh",
    "leftleg": "skel_l_calf",
    "rightleg": "skel_r_calf",
    "leftfoot": "skel_l_foot",
    "rightfoot": "skel_r_foot",
    "lefttoebase": "skel_l_toe",
    "righttoebase": "skel_r_toe",
    "lefttoe": "skel_l_toe",
    "righttoe": "skel_r_toe",
    # Rigify DEF- / ORG- tokens after the side suffix is normalized to _l/_r.
    "spine_01": "skel_spine0",
    "spine_02": "skel_spine1",
    "spine_03": "skel_spine2",
    "upper_arm_l": "skel_l_upperarm",
    "upper_arm_r": "skel_r_upperarm",
    "forearm_l": "skel_l_forearm",
    "forearm_r": "skel_r_forearm",
    "hand_l": "skel_l_hand",
    "hand_r": "skel_r_hand",
    "thigh_l": "skel_l_thigh",
    "thigh_r": "skel_r_thigh",
    "shin_l": "skel_l_calf",
    "shin_r": "skel_r_calf",
    "foot_l": "skel_l_foot",
    "foot_r": "skel_r_foot",
    "toe_l": "skel_l_toe",
    "toe_r": "skel_r_toe",
    "shoulder_l": "skel_l_clavicle",
    "shoulder_r": "skel_r_clavicle",
    "clavicle_l": "skel_l_clavicle",
    "clavicle_r": "skel_r_clavicle",
}


def _finite(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"non-finite sample {value!r}")
    return number


def canonicalize_quat(xyzw, previous=None):
    """Unit quaternion with w >= 0. Flip to stay in the previous sample's hemisphere when that still leaves w >= 0."""
    if len(xyzw) < 4:
        raise ValueError("boneRotation sample needs x, y, z, w")
    x, y, z, w = (_finite(v) for v in xyzw[:4])
    norm = math.sqrt(x * x + y * y + z * z + w * w)
    if norm == 0.0:
        x, y, z, w = 0.0, 0.0, 0.0, 1.0
    else:
        x, y, z, w = x / norm, y / norm, z / norm, w / norm
    if previous is not None and (x * previous[0] + y * previous[1] + z * previous[2] + w * previous[3]) < 0.0:
        x, y, z, w = -x, -y, -z, -w
    if w < 0.0 or (w == 0.0 and (x < 0.0 or (x == 0.0 and (y < 0.0 or (y == 0.0 and z < 0.0))))):
        x, y, z, w = -x, -y, -z, -w
    return (x, y, z, w)


def canonicalize_quat_series(samples):
    """Walk samples in order so neighboring rotations do not flip sign."""
    out = []
    previous = None
    for sample in samples:
        quat = canonicalize_quat(sample, previous)
        out.append(quat)
        previous = quat
    return out


def _fold_bone_key(name):
    text = str(name).strip().replace(" ", "_")
    if "|" in text:
        text = text.split("|")[-1]
    lower = text.lower()
    for prefix in ("mixamorig:", "mixamorig_", "mixamo:", "def-", "org-", "mch-"):
        if lower.startswith(prefix):
            lower = lower[len(prefix):]
            break
    lower = lower.replace(".", "_")
    if lower.endswith("_l") or lower.endswith("_r"):
        return lower
    # Rigify "upper_arm.R" already became upper_arm_r. Mixamo "RightArm" stays rightarm.
    if len(lower) > 2 and lower[-2] == "_" and lower[-1] in ("l", "r"):
        return lower
    return lower


def map_bone_name(name, remap=True):
    """Return a GTA VI bone name. Hashes and already-skel names pass through."""
    if isinstance(name, bool) or name is None:
        raise ValueError("bone name is missing")
    if isinstance(name, int):
        return name & 0xFFFFFFFF
    text = str(name).strip()
    if not text:
        raise ValueError("bone name is empty")
    if text.lower().startswith("0x") or text.isdigit():
        return text
    folded = text.lower()
    if folded.startswith("skel_"):
        return folded
    if not remap:
        return text
    key = _fold_bone_key(text)
    mapped = _BONE_ALIASES.get(key)
    if mapped:
        return mapped
    # "RightArm" -> rightarm is in the table. "DEF-upper_arm.R" -> upper_arm_r.
    return text


def _components(kind, raw, previous_quat):
    expect = _COMPONENTS[kind]
    if kind == "genericControl" and isinstance(raw, (int, float)):
        return (_finite(raw),)
    if not isinstance(raw, (list, tuple)) or len(raw) < expect:
        raise ValueError(f"{kind} sample needs {expect} numbers")
    if kind == "boneRotation":
        quat = canonicalize_quat(raw, previous_quat)
        return quat
    return tuple(_finite(v) for v in raw[:expect])


def _iter_samples(samples, frame_start, frame_end):
    """Yield (frame, value) inside the inclusive range. A bare list is one value per frame."""
    if isinstance(samples, dict):
        pairs = samples.items()
    else:
        pairs = None
        values = list(samples)
    if pairs is not None:
        for frame, value in pairs:
            frame_i = int(frame)
            if frame_start <= frame_i <= frame_end:
                yield frame_i, value
        return
    for index, value in enumerate(values):
        if isinstance(value, (list, tuple)) and value and isinstance(value[0], (int, float)) and not isinstance(value[0], bool):
            # Either (frame, components) or a raw component tuple.
            if len(value) == 2 and isinstance(value[1], (list, tuple)):
                frame_i = int(value[0])
                if frame_start <= frame_i <= frame_end:
                    yield frame_i, value[1]
                continue
        frame_i = frame_start + index
        if frame_i > frame_end:
            break
        if frame_i >= frame_start:
            yield frame_i, value


def sample_bone_curves_to_vanim(
    curves,
    dict_name,
    clip_name,
    fps=30.0,
    frame_start=1,
    frame_end=None,
    remap_bones=True,
):
    """Build a .vanim.json object from per-bone samples. No Blender dependency.

    Each curve is ``{"bone", "kind", "samples"}``. ``samples`` is a list of
    component tuples (one per frame from ``frame_start``), a list of
    ``(frame, components)`` pairs, or a dict keyed by frame.
    """
    if not isinstance(dict_name, str) or not dict_name.strip():
        raise ValueError("dict name is empty")
    if not isinstance(clip_name, str) or not clip_name.strip():
        raise ValueError("clip name is empty")
    fps_value = float(fps)
    if not math.isfinite(fps_value) or fps_value <= 0.0:
        raise ValueError("fps must be above 0")
    start = int(frame_start)
    if frame_end is None:
        end = start
        for curve in curves or []:
            samples = curve.get("samples") if isinstance(curve, dict) else None
            if isinstance(samples, dict) and samples:
                end = max(end, max(int(k) for k in samples))
            elif isinstance(samples, (list, tuple)) and samples:
                end = max(end, start + len(samples) - 1)
    else:
        end = int(frame_end)
    if end < start:
        raise ValueError(f"frame range {start}..{end} is inverted")
    if not curves:
        raise ValueError("no bone curves")

    frame_count = end - start + 1
    tracks = []
    for curve in curves:
        if not isinstance(curve, dict):
            raise ValueError("curve must be an object")
        kind = curve.get("kind") or "boneRotation"
        if kind not in _COMPONENTS:
            raise ValueError(f"unknown track kind {kind!r}")
        bone = map_bone_name(curve.get("bone"), remap=remap_bones)
        by_frame = {}
        for frame_i, value in _iter_samples(curve.get("samples") or [], start, end):
            by_frame[frame_i] = value
        if not by_frame:
            raise ValueError(f"{bone}: no samples inside {start}..{end}")
        keys = []
        previous = None
        last = None
        for frame_i in range(start, end + 1):
            if frame_i in by_frame:
                last = by_frame[frame_i]
            if last is None:
                raise ValueError(f"{bone}: frame {frame_i} has no sample")
            comps = _components(kind, last, previous)
            if kind == "boneRotation":
                previous = comps
            keys.append([float(v) for v in comps])
        if len(keys) != frame_count:
            raise ValueError(f"{bone}: expected {frame_count} keys")
        tracks.append({"bone": bone, "kind": kind, "keyframes": keys})

    return {
        "dict": dict_name.strip(),
        "fps": fps_value,
        "clips": [{
            "name": clip_name.strip(),
            "frames": frame_count,
            "tracks": tracks,
        }],
    }


def _import_zcd_write():
    try:
        import zcd_write
        return zcd_write
    except ImportError:
        root = Path(__file__).resolve().parents[2]
        sys.path.insert(0, str(root / "scripts" / "stream-anim"))
        import zcd_write
        return zcd_write


def export_vanim_to_zcd(spec, bucket_count=11):
    """Compile a .vanim.json object to GTA VI 1.0.2.1 RSC8 .zcd bytes."""
    if not isinstance(spec, dict):
        raise ValueError("spec must be an object")
    if bucket_count not in (1, 11):
        raise ValueError("bucket count must be 1 or 11")
    writer = _import_zcd_write()
    blob, _name, _clips = writer.compile_spec(spec, bucket_count=bucket_count)
    if not blob.startswith(b"RSC8"):
        raise RuntimeError("zcd writer did not emit an RSC8 dictionary")
    return blob


def write_vanim(spec, path):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(spec, indent=2)
    target.write_text(text + "\n", encoding="utf-8", newline="\n")
    return target


def write_zcd(spec, path, bucket_count=11):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(export_vanim_to_zcd(spec, bucket_count=bucket_count))
    return target


def _armature_curves(obj, frame_start, frame_end):
    """Sample local pose channels. Blender quaternions are wxyz; clips store xyzw."""
    scene = bpy.context.scene
    saved = scene.frame_current
    curves = {}
    try:
        for frame in range(frame_start, frame_end + 1):
            scene.frame_set(frame)
            for pose_bone in obj.pose.bones:
                parent = pose_bone.parent.matrix if pose_bone.parent else None
                local = pose_bone.matrix
                if parent is not None:
                    local = parent.inverted_safe() @ local
                loc, rot, scale = local.decompose()
                slot = curves.setdefault(pose_bone.name, {
                    "bone": pose_bone.name,
                    "rotation": {},
                    "translation": {},
                    "scale": {},
                })
                slot["rotation"][frame] = (rot.x, rot.y, rot.z, rot.w)
                slot["translation"][frame] = (loc.x, loc.y, loc.z)
                slot["scale"][frame] = (scale.x, scale.y, scale.z)
    finally:
        scene.frame_set(saved)

    out = []
    for slot in curves.values():
        out.append({"bone": slot["bone"], "kind": "boneRotation", "samples": slot["rotation"]})
        translations = list(slot["translation"].values())
        if any(abs(c) > 1e-6 for sample in translations for c in sample):
            out.append({"bone": slot["bone"], "kind": "boneTranslation", "samples": slot["translation"]})
        scales = list(slot["scale"].values())
        if any(abs(c - 1.0) > 1e-6 for sample in scales for c in sample):
            out.append({"bone": slot["bone"], "kind": "boneScale", "samples": slot["scale"]})
    return out


def _export_path(filepath, spec, bucket_count):
    path = Path(filepath)
    suffix = "".join(path.suffixes).lower()
    if suffix.endswith(".vanim.json") or path.name.lower().endswith(".vanim.json"):
        write_vanim(spec, path)
        return
    write_zcd(spec, path if path.suffix.lower() == ".zcd" else path.with_suffix(".zcd"), bucket_count)


def _cli(argv):
    parser = argparse.ArgumentParser(description="Compile a .vanim.json spec to a .zcd clip dictionary.")
    parser.add_argument("--spec", required=True, help="input .vanim.json")
    parser.add_argument("--out", required=True, help="output .zcd path")
    parser.add_argument("--buckets", type=int, default=11, choices=(1, 11))
    args = parser.parse_args(argv)
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8-sig"))
    target = write_zcd(spec, args.out, bucket_count=args.buckets)
    print(f"{target}: {target.stat().st_size} bytes")
    return 0


if bpy is not None:
    class VISE_OT_export_zcd(bpy.types.Operator, ExportHelper):
        """Export the active armature to a VISE clip dictionary."""

        bl_idname = "export_scene.vise_zcd"
        bl_label = "VISE GTA VI Animation (.zcd / .vanim.json)"
        bl_options = {"PRESET"}
        filename_ext = ".zcd"
        filter_glob: StringProperty(default="*.zcd;*.vanim.json", options={"HIDDEN"})

        dict_name: StringProperty(name="Dictionary", description="Clip dictionary stem", default="custom@clip")
        clip_name: StringProperty(name="Clip", description="Clip name inside the dictionary", default="clip")
        fps: IntProperty(name="FPS", description="Sample rate", default=30, min=1, max=240)
        frame_start: IntProperty(name="Start Frame", default=1)
        frame_end: IntProperty(name="End Frame", default=250)
        use_scene_range: BoolProperty(name="Scene Frame Range", default=True)
        remap_bones: BoolProperty(
            name="Mixamo/Rigify Bone Names",
            description="Rename Mixamo and Rigify bones to skel_* GTA VI names",
            default=True,
        )
        buckets: EnumProperty(
            name="Hash Buckets",
            items=(
                ("11", "11 (shipping)", "hash % 11, matching shipping dictionaries"),
                ("1", "1 (single)", "every clip in bucket 0"),
            ),
            default="11",
        )

        def invoke(self, context, event):
            if context.scene:
                self.fps = context.scene.render.fps or 30
                self.frame_start = context.scene.frame_start
                self.frame_end = context.scene.frame_end
            return super().invoke(context, event)

        def execute(self, context):
            obj = context.view_layer.objects.active if context.view_layer else None
            if obj is None or obj.type != "ARMATURE":
                self.report({"ERROR"}, "Select an armature")
                return {"CANCELLED"}
            start = context.scene.frame_start if self.use_scene_range else self.frame_start
            end = context.scene.frame_end if self.use_scene_range else self.frame_end
            try:
                curves = _armature_curves(obj, int(start), int(end))
                spec = sample_bone_curves_to_vanim(
                    curves,
                    self.dict_name,
                    self.clip_name,
                    fps=self.fps,
                    frame_start=int(start),
                    frame_end=int(end),
                    remap_bones=self.remap_bones,
                )
                _export_path(self.filepath, spec, int(self.buckets))
            except (OSError, ValueError, RuntimeError) as exc:
                self.report({"ERROR"}, str(exc))
                return {"CANCELLED"}
            self.report({"INFO"}, f"Wrote {self.filepath}")
            return {"FINISHED"}

    _CLASSES = (VISE_OT_export_zcd,)

    def menu_export(self, context):
        self.layout.operator(VISE_OT_export_zcd.bl_idname, text=VISE_OT_export_zcd.bl_label)

    def register():
        for cls in _CLASSES:
            bpy.utils.register_class(cls)
        bpy.types.TOPBAR_MT_file_export.append(menu_export)

    def unregister():
        bpy.types.TOPBAR_MT_file_export.remove(menu_export)
        for cls in reversed(_CLASSES):
            bpy.utils.unregister_class(cls)


bl_info = {
    "name": "VISE GTA VI Animation",
    "author": "letilav0",
    "version": (1, 0, 0),
    "blender": (3, 6, 0),
    "location": "File > Export > VISE GTA VI Animation (.zcd / .vanim.json)",
    "description": "Sample an armature to a VISE .vanim.json spec or a GTA VI 1.0.2.1 .zcd clip dictionary",
    "category": "Import-Export",
}


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
