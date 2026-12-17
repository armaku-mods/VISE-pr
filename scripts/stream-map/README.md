# Loose `.zmap` / `.zbn` inspector

Tools for stock map and static-bounds overrides that `vise-vfs` swaps in at archive mount. They check a loose RSC8 file and can copy it into `<runner>/mods/stream/`. They do not open or write game `.rpf` archives.

GTA VI 1.0.2.1 stores map placements in `CMapDataStore` (file type `0x49`, extension `.zmap`) and collision in `StaticBoundsStore` (file type `0x06`, extension `.zbn`). `StaticBoundsStore` expects resource version `0x2F`. `vise-vfs` derives that version as `((system_flags & 0xF) << 4) | (graphics_flags & 0xF)` and requires the loose file's nibble to match the stock asset. These tools require nibble `0x2F`, and the same value in the low byte of the dword at `+0x04`.

The 64-bit asset name is MM3-64 (x64-128, seed 0, low 64 bits) of the filename stem. Only `A`-`Z` are lowercased, and `\` is read as `/`. `tw10_06_hd_11_68_100` is `0xF7FE3C8F0050D615`. `tw10_06_11` is `0xE2825A36A66DA1F0`.

Page lengths are the flag words with the version nibble cleared (`system & 0x7FFFFFF0`, `graphics & 0xFFFFFFF0`), matching `scripts/stream-prop/rsc8.py`. A system page of 0 is rejected. A page larger than 64 KiB must be a whole 64 KiB block. The file must contain the 16-byte header plus both pages.

```
py -3 -I scripts/stream-map/zmap_inspect.py mods/stream/warehouse/tw10_06_hd_11_68_100.zmap --expect-hash 0xF7FE3C8F0050D615
py -3 -I scripts/stream-map/zmap_patch.py stage tw10_06_11.zbn --runner D:/VISE --into warehouse --dry-run
py -3 -I scripts/stream-map/zmap_patch.py stage tw10_06_11.zbn --runner D:/VISE --into warehouse --expect-hash 0xE2825A36A66DA1F0
```

`--dry-run` validates and prints the destination without creating directories or files. A real stage refuses to replace an existing loose file unless `--force` is set. Restart the runner after changing either file. `vise-vfs` only substitutes these types when the stock archive entry registers; it does not register them as add-ons.
