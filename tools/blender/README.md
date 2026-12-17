# VISE Blender animation export

One-file add-on (`vise_zcd_export.py`) for Blender 3.6 through 4.x. It samples the active armature and writes a [VISE `.vanim.json`](../../docs/custom-animations.md) spec or a GTA VI 1.0.2.1 `.zcd` (RSC8 clip dictionary, 64-bit hash buckets).

Bone names are JOAAT32 (ASCII A-Z folded), same as `scripts/stream-anim/zcd_write.py`. Rotation keys are unit quaternions in `x, y, z, w` with `w >= 0`. Neighboring samples stay in one hemisphere when that does not break the `w >= 0` rule the clip compiler rebuilds.

The conversion functions do not need Blender. `sample_bone_curves_to_vanim` builds the spec. `export_vanim_to_zcd` calls `zcd_write.compile_spec`.

## Install

1. Blender: Edit -> Preferences -> Add-ons -> Install, pick `tools/blender/vise_zcd_export.py`.
2. Enable **VISE GTA VI Animation**.
3. The add-on loads `zcd_write.py` from `scripts/stream-anim` two directories above this file (the VISE repo layout). Copying only the add-on into Blender's add-ons folder still works if that relative path reaches the repo. Otherwise run the CLI from a checkout.

## Export

Select an armature. File -> Export -> **VISE GTA VI Animation (.zcd / .vanim.json)**.

| Option | Meaning |
| :-- | :-- |
| Dictionary | Streaming stem. `custom@wave.zcd` is requested as `custom@wave`. |
| Clip | Clip name passed to `vise.anim.play`. |
| FPS | Samples per second. Duration is `(frames - 1) / fps`. |
| Scene Frame Range | Use the scene start and end. Turn off to type a range. |
| Mixamo/Rigify Bone Names | `mixamorig:RightArm` and `DEF-upper_arm.R` become `skel_r_upperarm`. Off keeps the Blender name. |
| Hash Buckets | `11` matches shipping dictionaries. `1` puts every clip in bucket 0. |

A path ending in `.vanim.json` writes the spec. Any other path writes `.zcd`. Local bone channels are parent-relative: rotation always, translation when it leaves the origin, scale when it leaves 1.

Drop the file in `<runner>/mods/stream/addon/` and play it as described in `docs/custom-animations.md`.

## Headless

```text
py -3 -I tools/blender/vise_zcd_export.py --spec clip.vanim.json --out clip.zcd --buckets 11
py -3 -I scripts/test-blender-zcd-export.py
```

`scripts/test-blender-zcd-export.py` checks the Mixamo and Rigify map, quaternion sign, and a `.vanim.json` round-trip through `compile_spec` that `zcd_inspect.inspect_bytes` accepts.
