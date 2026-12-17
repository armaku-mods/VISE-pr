#!/usr/bin/env python3
"""Validate a loose GTA VI 1.0.2.1 map or static-bounds RSC8 (.zmap / .zbn).

    py -I scripts/stream-map/zmap_inspect.py tile.zmap
    py -I scripts/stream-map/zmap_inspect.py tile.zbn --json
    py -I scripts/stream-map/zmap_inspect.py tile.zmap --expect-hash 0xF7FE3C8F0050D615

vise-vfs accepts a mount override only when the loose file is RSC8, its
two-nibble resource version matches the stock asset, and the 64-bit name is
the MM3-64 of the filename stem. StaticBoundsStore (type 0x06) and the
map-override tests expect version nibble 0x2F. Page lengths are the system
and graphics flag words with the version nibble cleared, which is how loose
resources from scripts/stream-prop/rsc8.py are sized. Exit status is 0 when
the file passes and non-zero when it does not.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

RSC8_MAGIC = 0x38435352
HEADER_SIZE = 16
# RegisterStreamingFile: ((sys_flags & 0xF) << 4) | (gfx_flags & 0xF).
# StaticBoundsStore stores 0x2F at the streaming module +0x2C. The map
# override tests use the same nibble for CMapDataStore (type 0x49).
VERSION_NIBBLE = 0x2F
SYSTEM_SIZE_MASK = 0x7FFFFFF0
GRAPHICS_SIZE_MASK = 0xFFFFFFF0
PAGE_SIZE = 0x10000
MAX_FILE_BYTES = 512 * 1024 * 1024

FILE_TYPES = {
    "zmap": (0x49, "CMapDataStore"),
    "zbn": (0x06, "StaticBoundsStore"),
}

M = (1 << 64) - 1


class Invalid(Exception):
    pass


def mm3_64(name: str) -> int:
    """MM3 x64-128 seed 0, low 64 bits. A-Z folded, '\\' read as '/'."""
    data = bytes(c + 32 if 65 <= c <= 90 else c for c in name.encode("utf-8"))
    data = data.replace(b"\\", b"/")
    c1, c2 = 0x87C37B91114253D5, 0x4CF5AD432745937F
    h1 = h2 = 0
    blocks = len(data) // 16
    for i in range(blocks):
        k1 = int.from_bytes(data[i * 16:i * 16 + 8], "little")
        k2 = int.from_bytes(data[i * 16 + 8:i * 16 + 16], "little")
        k1 = (k1 * c1) & M
        k1 = ((k1 << 31) | (k1 >> 33)) & M
        k1 = (k1 * c2) & M
        h1 ^= k1
        h1 = ((h1 << 27) | (h1 >> 37)) & M
        h1 = (h1 + h2) & M
        h1 = (h1 * 5 + 0x52DCE729) & M
        k2 = (k2 * c2) & M
        k2 = ((k2 << 33) | (k2 >> 31)) & M
        k2 = (k2 * c1) & M
        h2 ^= k2
        h2 = ((h2 << 31) | (h2 >> 33)) & M
        h2 = (h2 + h1) & M
        h2 = (h2 * 5 + 0x38495AB5) & M
    tail = data[blocks * 16:]
    k1 = int.from_bytes(tail[:8], "little") if tail else 0
    k2 = int.from_bytes(tail[8:16], "little") if len(tail) > 8 else 0
    if len(tail) > 8:
        k2 = (k2 * c2) & M
        k2 = ((k2 << 33) | (k2 >> 31)) & M
        k2 = (k2 * c1) & M
        h2 ^= k2
    if tail:
        k1 = (k1 * c1) & M
        k1 = ((k1 << 31) | (k1 >> 33)) & M
        k1 = (k1 * c2) & M
        h1 ^= k1
    h1 ^= len(data)
    h2 ^= len(data)
    h1 = (h1 + h2) & M
    h2 = (h2 + h1) & M

    def fmix(k: int) -> int:
        k ^= k >> 33
        k = (k * 0xFF51AFD7ED558CCD) & M
        k ^= k >> 33
        k = (k * 0xC4CEB9FE1A85EC53) & M
        return k ^ (k >> 33)

    h1 = fmix(h1)
    h2 = fmix(h2)
    return (h1 + h2) & M


def parse_expect_hash(text: str) -> int:
    raw = text.strip().lower()
    if raw.startswith("0x"):
        raw = raw[2:]
    if not raw or any(c not in "0123456789abcdef" for c in raw):
        raise Invalid(f"expect-hash {text!r} is not a hex u64")
    value = int(raw, 16)
    if value <= 0 or value > M:
        raise Invalid("expect-hash must be a non-zero u64")
    return value


def _page_length(flags: int, mask: int, label: str) -> int:
    size = flags & mask
    if size > mask:
        raise Invalid(f"{label} page 0x{size:X} exceeds the RSC8 size field")
    if size > PAGE_SIZE and (size % PAGE_SIZE) != 0:
        raise Invalid(
            f"{label} page 0x{size:X} is larger than 64 KiB and is not a whole 64 KiB block"
        )
    return size


def inspect_bytes(data: bytes, ext: str, stem: str, expect_hash: int | None = None) -> dict:
    kind = ext.lower()
    if kind not in FILE_TYPES:
        raise Invalid(f"extension .{kind or '?'} is not .zmap or .zbn")
    if not stem or stem in (".", ".."):
        raise Invalid("filename stem is empty")
    if len(data) < HEADER_SIZE:
        raise Invalid(f"file is {len(data)} bytes; an RSC8 header is {HEADER_SIZE}")
    if len(data) > MAX_FILE_BYTES:
        raise Invalid(f"file is {len(data)} bytes; refusing above {MAX_FILE_BYTES}")
    magic, version, sys_flags, gfx_flags = struct.unpack_from("<4I", data, 0)
    if magic != RSC8_MAGIC:
        raise Invalid(f"RSC8 magic is 0x{magic:08X}")
    nibble = ((sys_flags & 0xF) << 4) | (gfx_flags & 0xF)
    if nibble != VERSION_NIBBLE:
        raise Invalid(
            f"resource version nibble is 0x{nibble:02X}; vise-vfs map overrides expect 0x{VERSION_NIBBLE:02X}"
        )
    if (version & 0xFF) != VERSION_NIBBLE:
        raise Invalid(
            f"dword at +0x04 is 0x{version:08X}; low byte must be 0x{VERSION_NIBBLE:02X}"
        )
    sys_size = _page_length(sys_flags, SYSTEM_SIZE_MASK, "system")
    gfx_size = _page_length(gfx_flags, GRAPHICS_SIZE_MASK, "graphics")
    if sys_size == 0:
        raise Invalid("system page is empty; vise-vfs treats that as a non-resource")
    need = HEADER_SIZE + sys_size + gfx_size
    if len(data) < need:
        raise Invalid(f"file is {len(data)} bytes; header pages ask for {need}")
    stem_hash = mm3_64(stem)
    if stem_hash == 0:
        raise Invalid("filename stem MM3-64 is zero")
    if expect_hash is not None and stem_hash != expect_hash:
        raise Invalid(
            f"stem MM3-64 0x{stem_hash:016X} does not match expected 0x{expect_hash:016X}"
        )
    type_id, store = FILE_TYPES[kind]
    return {
        "ok": True,
        "ext": kind,
        "store": store,
        "file_type_id": type_id,
        "stem": stem,
        "hash64": f"0x{stem_hash:016X}",
        "hash64_u64": stem_hash,
        "magic": "RSC8",
        "version": version,
        "version_nibble": nibble,
        "sys_flags": sys_flags,
        "gfx_flags": gfx_flags,
        "sys_size": sys_size,
        "gfx_size": gfx_size,
        "file_size": len(data),
        "pages_bytes": need,
    }


def inspect_path(path: Path, expect_hash: int | None = None) -> dict:
    if not path.is_file():
        raise Invalid(f"not a file: {path}")
    ext = path.suffix.lower().lstrip(".")
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise Invalid(f"unreadable: {path}: {exc}") from exc
    report = inspect_bytes(data, ext, path.stem, expect_hash)
    report["path"] = str(path)
    return report


def format_human(report: dict) -> str:
    return (
        f"{report['ext']} {report.get('path', report['stem'])}\n"
        f"  magic {report['magic']}  version 0x{report['version']:08X}  "
        f"nibble 0x{report['version_nibble']:02X}  "
        f"{report['store']} (0x{report['file_type_id']:02X})\n"
        f"  stem {report['stem']}  hash64 {report['hash64']}\n"
        f"  system 0x{report['sys_size']:X}  graphics 0x{report['gfx_size']:X}  "
        f"file {report['file_size']} bytes\n"
        f"  ok"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a loose .zmap or .zbn RSC8 file.")
    parser.add_argument("file", type=Path)
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument("--expect-hash", help="required MM3-64 of the filename stem")
    args = parser.parse_args(argv)
    try:
        expect = parse_expect_hash(args.expect_hash) if args.expect_hash else None
        report = inspect_path(args.file, expect)
    except Invalid as exc:
        payload = {"ok": False, "error": str(exc), "path": str(args.file)}
        if args.json:
            print(json.dumps(payload, sort_keys=True))
        else:
            print(f"invalid: {exc}", file=sys.stderr)
        return 1
    public = {k: v for k, v in report.items() if k != "hash64_u64"}
    if args.json:
        print(json.dumps(public, sort_keys=True))
    else:
        print(format_human(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
