#!/usr/bin/env python3
"""Inspect loose .zmap/.zbn files and stage them into a runner mods/stream tree.

    py -I scripts/stream-map/zmap_patch.py inspect tile.zmap --expect-hash 0xF7FE3C8F0050D615
    py -I scripts/stream-map/zmap_patch.py stage tile.zbn --runner D:/VISE --dry-run
    py -I scripts/stream-map/zmap_patch.py stage tile.zmap --runner D:/VISE --into warehouse

Copies a validated loose RSC8 into <runner>/mods/stream/. Never opens or writes
a game .rpf. --dry-run checks the source, the stem hash, and the destination
path, then exits without creating directories or files.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from zmap_inspect import Invalid, format_human, inspect_path, mm3_64, parse_expect_hash

STREAM_DIR = Path("mods") / "stream"


def _reject_rpf(path: Path, what: str) -> None:
    for part in path.parts:
        if part.lower().endswith(".rpf"):
            raise Invalid(f"{what} is inside an .rpf ({path}); this tool never touches game archives")


def stage(
    source: Path,
    runner: Path,
    into: str | None,
    expect_hash: int | None,
    dry_run: bool,
    force: bool,
) -> dict:
    _reject_rpf(source.resolve() if source.exists() else source, "source")
    report = inspect_path(source, expect_hash)
    if not runner or str(runner) in (".", ""):
        raise Invalid("runner directory is required")
    runner_abs = runner if runner.is_absolute() else runner.resolve()
    _reject_rpf(runner_abs, "runner")
    rel = Path(into) if into else Path()
    if rel.is_absolute() or any(part == ".." for part in rel.parts):
        raise Invalid("--into must be a relative path inside mods/stream")
    dest_dir = runner_abs / STREAM_DIR / rel
    _reject_rpf(dest_dir, "destination")
    dest = dest_dir / source.name
    if dest.suffix.lower() not in (".zmap", ".zbn"):
        raise Invalid("destination extension is not .zmap or .zbn")
    if dest.stem != source.stem:
        raise Invalid("destination stem differs from the source stem")
    dest_hash = mm3_64(dest.stem)
    if dest_hash != report["hash64_u64"]:
        raise Invalid("staged filename stem hash does not match the validated source stem")
    try:
        dest_dir_resolved = dest_dir.resolve()
        stream_root = (runner_abs / STREAM_DIR).resolve()
    except OSError as exc:
        raise Invalid(f"cannot resolve destination: {exc}") from exc
    if stream_root != dest_dir_resolved and stream_root not in dest_dir_resolved.parents:
        raise Invalid("destination escaped mods/stream")
    if dest.exists() and not force and not dry_run:
        raise Invalid(f"destination exists: {dest} (pass --force to replace the loose file)")
    action = "would copy" if dry_run else "copied"
    if not dry_run:
        if not runner_abs.is_dir():
            raise Invalid(f"runner is not a directory: {runner_abs}")
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
        staged = inspect_path(dest, expect_hash)
        if staged["hash64_u64"] != report["hash64_u64"]:
            dest.unlink(missing_ok=True)
            raise Invalid("staged file stem hash changed during copy")
        if staged["sys_size"] != report["sys_size"] or staged["gfx_size"] != report["gfx_size"]:
            dest.unlink(missing_ok=True)
            raise Invalid("staged file pages do not match the source")
    return {
        "ok": True,
        "action": action,
        "dry_run": dry_run,
        "source": str(source),
        "dest": str(dest),
        "stem": report["stem"],
        "hash64": report["hash64"],
        "ext": report["ext"],
        "version_nibble": report["version_nibble"],
        "sys_size": report["sys_size"],
        "gfx_size": report["gfx_size"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate and stage loose .zmap/.zbn overrides.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    inspect_p = sub.add_parser("inspect", help="validate one loose file")
    inspect_p.add_argument("file", type=Path)
    inspect_p.add_argument("--json", action="store_true")
    inspect_p.add_argument("--expect-hash")

    stage_p = sub.add_parser("stage", help="copy a validated file into <runner>/mods/stream")
    stage_p.add_argument("file", type=Path)
    stage_p.add_argument("--runner", type=Path, required=True)
    stage_p.add_argument("--into", help="relative subdirectory under mods/stream")
    stage_p.add_argument("--expect-hash")
    stage_p.add_argument("--dry-run", action="store_true")
    stage_p.add_argument("--force", action="store_true")
    stage_p.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        expect = parse_expect_hash(args.expect_hash) if args.expect_hash else None
        if args.cmd == "inspect":
            report = inspect_path(args.file, expect)
            public = {k: v for k, v in report.items() if k != "hash64_u64"}
            if args.json:
                print(json.dumps(public, sort_keys=True))
            else:
                print(format_human(report))
            return 0
        result = stage(args.file, args.runner, args.into, expect, args.dry_run, args.force)
    except Invalid as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        print(f"{result['action']} {result['source']} -> {result['dest']}")
        print(f"  stem {result['stem']}  hash64 {result['hash64']}  nibble 0x{result['version_nibble']:02X}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
