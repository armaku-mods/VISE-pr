# Custom animations

A clip dictionary the game can stream is a loose `.zcd` (RSC8, ClipStore version
`0x41`). A MoVE graph is a raw `.mrf` (NetworkDefStore, not RSC8). Bone masks
are `.zfd`. Drop add-on files here:

```text
<runner>/mods/stream/addon/<dict>.zcd
<runner>/mods/stream/addon/<graph>.mrf
<runner>/mods/stream/addon/<filter>.zfd
```

`vise-vfs` registers each file with the same streaming store the game uses for
that extension. The dictionary name is the file stem (`custom@wave.zcd` is
requested as `custom@wave`). Nothing from the game is shipped with these tools.
Do not commit extracted `.mrf`, `.#cd`, or other game files.

## Author a clip

Write a `.vanim.json` spec. Bone values are names (hashed with Jenkins
one-at-a-time, ASCII A-Z folded) or hashes (`0xC090AFAD`, or a decimal
integer). Keyframes are one sample per frame. A single sample is held. A
shorter list than `frames` is resampled across the clip.

```json
{
  "dict": "custom@wave",
  "fps": 30,
  "clips": [
    {
      "name": "wave_hi",
      "tracks": [
        {
          "bone": "skel_r_upperarm",
          "kind": "boneRotation",
          "keyframes": [[0, 0, 0, 1], [0, 0, 0.5, 0.866]]
        }
      ]
    }
  ]
}
```

Track kinds. `format` is the third dword of each track record (bone hash,
track-kind hash, format). It is the DOF format, separate from the channel kind
that stores samples.

| kind | format | components | static channel | moving channel |
| :-- | :-- | :-- | :-- | :-- |
| `boneRotation` | `0` | quaternion x, y, z, w | kind 0, three floats, `w` rebuilt so it stays `>= 0` | kind 4 for x, y, z + kind 7 derived `w` |
| `boneTranslation` | `2` | vec3 | kind 2, one float per component | kind 4 |
| `boneScale` | `2` | vec3 | kind 2 | kind 4 |
| `genericControl` | `4` | one float | kind 2 | kind 4 |

`genericControl` (track-kind hash `0x2DEEFADD`) requires format `4`. That is
the stock DOF layout the game reads for a single float control.

A constant track is stored static. A track whose values change uses 12-bit
kind 4 (`value = bits * quantum + offset`). Kinds 3, 6, and 9 are not written.
Duration is `(frames - 1) / fps`, so two frames at 30 fps last `1/30` second.
Several blocks repeat the last frame of block N as frame 0 of block N+1
(`sum(block.frames) == anim.frames + blockCount - 1`). One dictionary stays on
the simple RSC8 page (`<= 0xFFF0` system bytes).

`--buckets 11` (the default) matches the bucket count of the shipping
dictionaries. Each clip node is filed at the verified 64-bit slot

```text
((dict_hash << 32) | clip_hash) % bucket_count
```

`dict_hash` is the Jenkins hash of the dictionary stem. `clip_hash` is the
Jenkins hash of the clip name. Both fold ASCII A-Z. A node filed from
`clip_hash` alone can land on another chain. `GetClip` then returns null, the
game reports `Anim did not start`, and the ped stays in the A-pose. `--buckets 1`
puts every clip in bucket 0, which still matches the formula. Animation
dictionary nodes on the `dict-0` side store `0` in the high half, so their
slot is `anim_hash % bucket_count`.

Tracks are sorted ascending by bone hash within each track kind. Every emitted
`.zcd` requires a `pgBasePageMap` at dictionary `+0x08` (one virtual page, the
placeholder is `0x20` bytes). `pgBase::Place` skips the map when that pointer
is null, and `ClipStore` then dereferences null on `REMOVE_ANIM_DICT` while
unloading the dictionary.

## Compile and check

From the repo:

```text
py -I scripts/stream-anim/zcd_write.py --spec wave.vanim.json --out <runner>/mods/stream --buckets 1 --emit-luau <runner>/scripts/wave.luau
py -I scripts/stream-anim/zcd_inspect.py <runner>/mods/stream/addon/custom@wave.zcd
py -I scripts/stream-anim/mrf_inspect.py <runner>/mods/stream/addon/graph.mrf
```

`--smoke` writes `addon/vise_anim_smoke.zcd`: `static_pose` (identity on
`skel_root`) and `wave_test` (a kind-4 + kind-7 arm wave on `skel_r_clavicle`,
`skel_r_upperarm`, `skel_r_forearm`, and `skel_r_hand`). `zcd_inspect.py` checks
the RSC8 version nibble `0x41`, a non-null `pgBasePageMap` at `+0x08`, virtual
pointers, bucket lists (each clip node must sit at
`((dict_hash << 32) | clip_hash) % bucket_count`), and the one-frame block
overlap. `mrf_inspect.py`
accepts only raw `MoVE` version 19 and requires the parse to end with
`leftover == 0`. Either tool prints `--json` and returns a non-zero status on
a bad file. `--raw` on `zcd_inspect.py` reads a decoded `.#cd` system image.

The `.zcd` header is 16 bytes: `RSC8`, dword `0x00001F41`, system size with low
nibble `0x4`, graphics dword `0x00000001`. That is the version
`RegisterStreamingFile` and `CreateClipDictFromRsc8` both accept.

## Play it

`--emit-luau` writes a script that waits until the dictionary is registered,
then plays each clip:

```lua
vise.events.on("vise.vfs.anim_registered", function(name)
    if name ~= "custom@wave" then
        return
    end
    vise.anim.play("custom@wave", "wave_hi")
end)
```

`vise.anim.list_custom()` returns the add-on dictionaries currently registered.
`vise.anim.play(dict, clip)` plays one clip on the local ped.

In `vise-menu`, the animation player takes the same dictionary and clip. Type
the dictionary stem (`custom@wave`, or its `0x` hash) and the clip name. The
menu requests the dict and plays it with `TASK::PLAY_ENTITY_SCRIPTED_ANIM`.
The clip has to be registered before that request returns, so keep the `.zcd`
under `mods/stream/addon/` and start the script above (or play from the menu
after the file has streamed).
