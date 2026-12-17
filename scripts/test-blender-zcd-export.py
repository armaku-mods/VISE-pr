#!/usr/bin/env python3
"""Offline tests for tools/blender/vise_zcd_export.py. No Blender process."""

from __future__ import annotations

import json
import math
import pathlib
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools" / "blender"))
sys.path.insert(0, str(REPO_ROOT / "scripts" / "stream-anim"))

import vise_zcd_export as export  # noqa: E402
import zcd_inspect  # noqa: E402
import zcd_write  # noqa: E402


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


class BoneMapTests(unittest.TestCase):
    def test_mixamo_right_arm(self):
        self.assertEqual(export.map_bone_name("mixamorig:RightArm"), "skel_r_upperarm")
        self.assertEqual(export.map_bone_name("mixamorig:RightForeArm"), "skel_r_forearm")
        self.assertEqual(export.map_bone_name("mixamorig:LeftUpLeg"), "skel_l_thigh")
        self.assertEqual(export.map_bone_name("mixamorig:Hips"), "skel_pelvis")

    def test_rigify_upper_arm(self):
        self.assertEqual(export.map_bone_name("DEF-upper_arm.R"), "skel_r_upperarm")
        self.assertEqual(export.map_bone_name("ORG-shoulder.L"), "skel_l_clavicle")
        self.assertEqual(export.map_bone_name("DEF-shin.L"), "skel_l_calf")

    def test_remap_off_and_passthrough(self):
        self.assertEqual(export.map_bone_name("mixamorig:RightArm", remap=False), "mixamorig:RightArm")
        self.assertEqual(export.map_bone_name("SKEL_R_UpperArm"), "skel_r_upperarm")
        self.assertEqual(export.map_bone_name(0xC090AFAD), 0xC090AFAD)
        self.assertEqual(export.map_bone_name("0xC090AFAD"), "0xC090AFAD")

    def test_rejects_empty_bone(self):
        with self.assertRaises(ValueError):
            export.map_bone_name("  ")
        with self.assertRaises(ValueError):
            export.map_bone_name(None)


class QuaternionTests(unittest.TestCase):
    def test_negative_w_flips_and_stays_continuous(self):
        # Same arc stored with alternating signs. Canonical w >= 0 keeps the dot positive.
        raw = [
            (0.0, 0.0, 0.10, -0.994987437),
            (0.0, 0.0, -0.20, -0.979795897),
            (0.0, 0.0, 0.30, -0.953939201),
        ]
        series = export.canonicalize_quat_series(raw)
        for quat in series:
            self.assertGreaterEqual(quat[3], 0.0)
            length = math.sqrt(sum(c * c for c in quat))
            self.assertAlmostEqual(length, 1.0, places=6)
        self.assertGreater(_dot(series[0], series[1]), 0.0)
        self.assertGreater(_dot(series[1], series[2]), 0.0)
        # Independent of storage sign.
        flipped = [tuple(-c for c in sample) for sample in raw]
        self.assertEqual(export.canonicalize_quat_series(flipped), series)

    def test_zero_quat_becomes_identity(self):
        self.assertEqual(export.canonicalize_quat((0, 0, 0, 0)), (0.0, 0.0, 0.0, 1.0))

    def test_non_finite_rejected(self):
        with self.assertRaises(ValueError):
            export.canonicalize_quat((0.0, float("nan"), 0.0, 1.0))


class SpecRoundtripTests(unittest.TestCase):
    def _wave(self):
        frames = list(range(1, 9))
        samples = []
        for i in frames:
            ang = math.sin(i / 4.0) * 0.8
            half = ang * 0.5
            # Deliberate sign flip on odd frames. The exporter must undo it.
            sign = -1.0 if i % 2 else 1.0
            samples.append((i, [0.0, math.sin(half) * sign, 0.0, math.cos(half) * sign]))
        curves = [
            {"bone": "mixamorig:RightArm", "kind": "boneRotation", "samples": samples},
            {"bone": "DEF-upper_arm.R", "kind": "boneRotation", "samples": samples},
            {
                "bone": "skel_r_hand",
                "kind": "boneTranslation",
                "samples": [(frame, [0.0, 0.0, frame * 0.01]) for frame in frames],
            },
        ]
        spec = export.sample_bone_curves_to_vanim(
            curves,
            dict_name="custom@wave",
            clip_name="wave_hi",
            fps=30,
            frame_start=1,
            frame_end=8,
            remap_bones=True,
        )
        return spec

    def test_vanim_compiles_and_inspects(self):
        spec = self._wave()
        self.assertEqual(spec["dict"], "custom@wave")
        self.assertEqual(spec["clips"][0]["frames"], 8)
        bones = [track["bone"] for track in spec["clips"][0]["tracks"]]
        self.assertEqual(bones, ["skel_r_upperarm", "skel_r_upperarm", "skel_r_hand"])
        for track in spec["clips"][0]["tracks"]:
            if track["kind"] != "boneRotation":
                continue
            prev = None
            for key in track["keyframes"]:
                self.assertGreaterEqual(key[3], 0.0)
                if prev is not None:
                    self.assertGreater(_dot(prev, key), 0.0)
                prev = key

        blob, name, clips = zcd_write.compile_spec(spec, bucket_count=11)
        self.assertEqual(name, "custom@wave")
        self.assertEqual(clips, ["wave_hi"])
        self.assertTrue(blob.startswith(b"RSC8"))
        report = zcd_inspect.inspect_bytes(blob)
        self.assertTrue(report["valid"], report.get("errors"))
        self.assertEqual(report["dict_name"], "custom@wave")
        self.assertEqual(report["bucket_count"], 11)
        self.assertEqual(report["dict_hash"], zcd_write.joaat("custom@wave"))
        found = [c for c in report["clips"] if c["hash"] == zcd_write.joaat("wave_hi")]
        self.assertEqual(len(found), 1)
        anim = found[0]["anims"][0]
        self.assertEqual(anim["frames"], 8)
        self.assertEqual(
            sum(block["frames"] for block in anim["blocks"]),
            anim["frames"] + len(anim["blocks"]) - 1,
        )

        again = export.export_vanim_to_zcd(spec, bucket_count=11)
        self.assertEqual(again, blob)

    def test_json_file_roundtrip(self):
        spec = self._wave()
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp)
            vanim = folder / "wave.vanim.json"
            zcd = folder / "custom@wave.zcd"
            export.write_vanim(spec, vanim)
            loaded = json.loads(vanim.read_text(encoding="utf-8"))
            export.write_zcd(loaded, zcd, bucket_count=1)
            report = zcd_inspect.inspect_bytes(zcd.read_bytes())
            self.assertTrue(report["valid"], report.get("errors"))
            self.assertEqual(report["bucket_count"], 1)

    def test_failure_paths(self):
        good = {"bone": "skel_root", "kind": "boneRotation", "samples": [(0, 0, 0, 1)]}
        with self.assertRaises(ValueError):
            export.sample_bone_curves_to_vanim([], "custom@wave", "clip", frame_start=1, frame_end=2)
        with self.assertRaises(ValueError):
            export.sample_bone_curves_to_vanim([good], "", "clip")
        with self.assertRaises(ValueError):
            export.sample_bone_curves_to_vanim([good], "custom@wave", "clip", fps=0)
        with self.assertRaises(ValueError):
            export.sample_bone_curves_to_vanim([good], "custom@wave", "clip", frame_start=5, frame_end=1)
        with self.assertRaises(ValueError):
            export.sample_bone_curves_to_vanim(
                [{"bone": "skel_root", "kind": "mover", "samples": [(0, 0, 0, 1)]}],
                "custom@wave",
                "clip",
            )
        with self.assertRaises(ValueError):
            export.sample_bone_curves_to_vanim(
                [{"bone": "skel_root", "kind": "boneRotation", "samples": []}],
                "custom@wave",
                "clip",
                frame_start=1,
                frame_end=2,
            )
        with self.assertRaises(ValueError):
            export.export_vanim_to_zcd({"dict": "custom@wave"}, bucket_count=3)
        with self.assertRaises(SystemExit):
            export.export_vanim_to_zcd({"dict": "", "clips": []})


if __name__ == "__main__":
    unittest.main()
