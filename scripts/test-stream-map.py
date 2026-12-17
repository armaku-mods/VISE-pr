#!/usr/bin/env python3
"""Unit tests for scripts/stream-map. Synthetic bytes only; no game files."""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import struct
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts" / "stream-map"))
sys.path.insert(0, str(REPO_ROOT / "scripts" / "stream-prop"))

import rhash  # noqa: E402
import zmap_inspect  # noqa: E402
import zmap_patch  # noqa: E402

RSC8_MAGIC = 0x38435352
VERSION = 0x2F


def loose(sys_size: int, gfx_size: int, version_low: int = VERSION, sys_extra: int = 0, gfx_extra: int = 0) -> bytes:
    sys_flags = (sys_size & zmap_inspect.SYSTEM_SIZE_MASK) | ((version_low >> 4) & 0xF) | sys_extra
    gfx_flags = (gfx_size & zmap_inspect.GRAPHICS_SIZE_MASK) | (version_low & 0xF) | gfx_extra
    version = 0x1F00 | version_low
    system = bytes(sys_size)
    graphics = bytes(gfx_size)
    return struct.pack("<4I", RSC8_MAGIC, version, sys_flags, gfx_flags) + system + graphics


class HashTests(unittest.TestCase):
    def test_stems_match_rhash_and_re_notes(self):
        for name, expect in (
            ("tw10_06_hd_11_68_100", 0xF7FE3C8F0050D615),
            ("tw10_06_11", 0xE2825A36A66DA1F0),
            ("prop_am_camera_action_01a", 0x450F449E3D93F610),
        ):
            self.assertEqual(zmap_inspect.mm3_64(name), expect)
            self.assertEqual(zmap_inspect.mm3_64(name), rhash.mm3_64(name))
        self.assertEqual(zmap_inspect.mm3_64("TW10_06_11"), zmap_inspect.mm3_64("tw10_06_11"))
        self.assertEqual(zmap_inspect.mm3_64("a\\b"), zmap_inspect.mm3_64("a/b"))
        self.assertNotEqual(zmap_inspect.mm3_64("tw10_06_11"), 0)


class InspectTests(unittest.TestCase):
    def test_valid_zmap_and_zbn(self):
        for ext, type_id, store in (("zmap", 0x49, "CMapDataStore"), ("zbn", 0x06, "StaticBoundsStore")):
            report = zmap_inspect.inspect_bytes(loose(0x100, 0x20), ext, "tw10_06_11")
            self.assertTrue(report["ok"])
            self.assertEqual(report["file_type_id"], type_id)
            self.assertEqual(report["store"], store)
            self.assertEqual(report["version_nibble"], VERSION)
            self.assertEqual(report["sys_size"], 0x100)
            self.assertEqual(report["gfx_size"], 0x20)
            self.assertEqual(report["hash64_u64"], 0xE2825A36A66DA1F0)

    def test_large_page_must_be_64k_aligned_and_present(self):
        blob = loose(0x20000, 0)
        report = zmap_inspect.inspect_bytes(blob, "zmap", "tile")
        self.assertEqual(report["sys_size"], 0x20000)
        with self.assertRaises(zmap_inspect.Invalid):
            zmap_inspect.inspect_bytes(loose(0x10010, 0), "zmap", "tile")

    def test_bad_magic(self):
        blob = bytearray(loose(0x40, 0))
        blob[0:4] = b"XXXX"
        with self.assertRaises(zmap_inspect.Invalid) as caught:
            zmap_inspect.inspect_bytes(bytes(blob), "zmap", "tile")
        self.assertIn("magic", str(caught.exception))

    def test_bad_version_nibble(self):
        blob = loose(0x40, 0, version_low=0x2E)
        with self.assertRaises(zmap_inspect.Invalid) as caught:
            zmap_inspect.inspect_bytes(blob, "zbn", "tile")
        self.assertIn("nibble", str(caught.exception))

    def test_bad_version_dword(self):
        blob = bytearray(loose(0x40, 0))
        struct.pack_into("<I", blob, 4, 0x1F00)
        with self.assertRaises(zmap_inspect.Invalid) as caught:
            zmap_inspect.inspect_bytes(bytes(blob), "zmap", "tile")
        self.assertIn("+0x04", str(caught.exception))

    def test_truncated_page(self):
        blob = loose(0x100, 0x10)[:-8]
        with self.assertRaises(zmap_inspect.Invalid) as caught:
            zmap_inspect.inspect_bytes(blob, "zbn", "tile")
        self.assertIn("pages", str(caught.exception))

    def test_empty_system_page(self):
        with self.assertRaises(zmap_inspect.Invalid):
            zmap_inspect.inspect_bytes(loose(0, 0), "zmap", "tile")

    def test_stem_hash_verification(self):
        blob = loose(0x30, 0)
        report = zmap_inspect.inspect_bytes(blob, "zmap", "tw10_06_hd_11_68_100", 0xF7FE3C8F0050D615)
        self.assertEqual(report["hash64"], "0xF7FE3C8F0050D615")
        with self.assertRaises(zmap_inspect.Invalid) as caught:
            zmap_inspect.inspect_bytes(blob, "zmap", "tw10_06_hd_11_68_100", 0xE2825A36A66DA1F0)
        self.assertIn("does not match", str(caught.exception))

    def test_cli_json_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            good = root / "tw10_06_11.zbn"
            good.write_bytes(loose(0x40, 0))
            code = zmap_inspect.main([str(good), "--json", "--expect-hash", "0xE2825A36A66DA1F0"])
            self.assertEqual(code, 0)
            bad = root / "nope.zmap"
            bad.write_bytes(b"RSC7" + bytes(32))
            self.assertEqual(zmap_inspect.main([str(bad), "--json"]), 1)
            short = root / "short.zmap"
            short.write_bytes(loose(0x80, 0)[:20])
            self.assertEqual(zmap_inspect.main([str(short)]), 1)


class StageTests(unittest.TestCase):
    def test_dry_run_does_not_write_and_stage_verifies_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            src = root / "tw10_06_11.zbn"
            src.write_bytes(loose(0x40, 0x10))
            runner = root / "runner"
            runner.mkdir()
            planned = zmap_patch.stage(src, runner, "warehouse", 0xE2825A36A66DA1F0, True, False)
            self.assertTrue(planned["dry_run"])
            self.assertFalse((runner / "mods").exists())
            done = zmap_patch.stage(src, runner, "warehouse", 0xE2825A36A66DA1F0, False, False)
            dest = runner / "mods" / "stream" / "warehouse" / "tw10_06_11.zbn"
            self.assertTrue(dest.is_file())
            self.assertEqual(dest.read_bytes(), src.read_bytes())
            self.assertEqual(done["hash64"], "0xE2825A36A66DA1F0")
            with self.assertRaises(zmap_patch.Invalid):
                zmap_patch.stage(src, runner, "warehouse", 0xE2825A36A66DA1F0, False, False)
            with self.assertRaises(zmap_patch.Invalid):
                zmap_patch.stage(src, runner, "warehouse", 0x1, False, True)

    def test_refuses_rpf_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            src = root / "tile.zmap"
            src.write_bytes(loose(0x20, 0))
            with self.assertRaises(zmap_patch.Invalid) as caught:
                zmap_patch.stage(src, root / "game.rpf", None, None, True, False)
            self.assertIn(".rpf", str(caught.exception))

    def test_cli_dry_run_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            src = root / "tile.zmap"
            src.write_bytes(loose(0x20, 0))
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = zmap_patch.main(["stage", str(src), "--runner", str(root / "runner"), "--dry-run", "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertTrue(payload["dry_run"])
            self.assertTrue(payload["dest"].replace("\\", "/").endswith("mods/stream/tile.zmap"))
            self.assertFalse((root / "runner" / "mods").exists())


if __name__ == "__main__":
    unittest.main()
