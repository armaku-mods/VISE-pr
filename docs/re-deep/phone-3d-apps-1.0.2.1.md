# Native phone apps and the phone render target in Xbox Series 1.0.2.1

VISE uses the game's home-grid list for custom tiles and the game's phone event
queue for their launches. The hooks install independently of the DX12 overlay.
Live RGBA8 drawing on the glass remains unimplemented. The render-target trace
reaches allocation and entity binding. The per-frame write point and its GPU
synchronization remain unresolved.

## Inputs and offset conventions

| Input | SHA-256 |
| --- | --- |
| game_scarlett_master.exe | e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993 |
| data.rpf | e5af629ef458bb7be55cae3dc890c69613c8028060ac765d54a4ccd73991640c |
| Extracted gamemodes.#script | ece274f74d3cdec22d66b61661f7b91d41b5149b18b7354c52a9b04b04557f58 |
| Extracted shared.#script | f139eda90a90ea0461743f892bb3e066fe8467e5fc1d3ce3ef42b87909bdfbae |

OpenRAGE 0.8.0 extracted both scripts from
`pack/story000/story000_script.rpf/entries/000001_6f50e302767e8a04.rpf`
and converted the named RBF assets under `data.rpf/data/ui/ui_content.rpf/entries`
to XML. The standalone resource under `script.rpf/entries/000000_1226fe4ecee1c07e.rpf`
is described in the [Contacts trace](phone-contacts-1.0.2.1.md).

Executable addresses are RVAs from `0x140000000`. Script addresses are offsets
from the bytecode pointer in the resource header at `+0xE8`. In `gamemodes.#script`
it resolves to file `+0x180`. For VM object fields, add `0x8` to the listed offset
to get the offset from the native object's class pointer. The interpreter multiplies
the opcode word by `0x3315` at `0x03DE2601` and decodes operands with an XOR
followed by a byte multiply by `0x6D` at `0x03DE25A0..0x03DE25AD`.
The mask vectors are at `0x06178EE0` and `0x06178EF0`. The opcode names used
to read the resulting instructions come from the [OpenRAGE instruction table](https://github.com/ragetools/openrage/tree/5f5c0d5dd4e38c6938434a289377b9694ededafc/crates/io/or-gta6-script/src/opcode).

## Home, tile and focus bindings

`gamemodes` type `0x0183` is the home object. Its descriptor at resource
`0x2FAD48` carries class hash `0x910D6A0F` at `+0x18`. Type `0x0A6D` slot 10
returns the registration name `UiHomeScreenApp` (`0x5AF9E133`) at `0x015E50`.
`0x016806` calls the object registration native at `0x044CCEE0`.
`0x01681A..0x01682F` creates the grid list and wrapper array.

| Home binding | Hash | VM offset | Bytecode evidence |
| --- | --- | --- | --- |
| `_homeScreenDynamicAppList` | `0x5BB4C195` | `+0x28` | `0x015FC2`, `0x015FEA` |
| `_enableInputs` | `0x719936F2` | `+0x40` | `0x016092`, `0x0160BA` |
| `_appHomeScreenFocusedAppLabel` | `0xD1DDB326` | `+0x44` | `0x016100`, `0x016128` |
| `_appNarrationLabel` | `0xC76B4D6F` | `+0x48` | `0x01616E`, `0x016196` |
| `_wallpaperTiledTextureId` | `0x1DB2724F` | `+0x50` | `0x0161DC`, `0x016204` |
| `_showAppName` | `0xFC9C5015` | `+0x90` | `0x0164D8`, `0x016500` |
| `_focusedIndex` | `0x0992BE21` | `+0x9C` | `0x0166F8`, `0x016720` |

`000878_f1a2138fa194fa06.#mt` (`SCRN_HomeScreen`) binds `WPAN_AppList.Children`
to `_homeScreenDynamicAppList`. The item creator uses
`phone/app_homescreen/controls/app_tile` from `000349_eee9f6b752ffb582.#mt`.
The tile is a 144 by 144 panel with eight units of inset on the icon.
Its focus event binds `HashParameter` to `_cellphoneAppId`. `IMG_App_Icon` binds
`TiledTextureId` to `_appTiledTextureId`, `Alpha` through `_isAppEnabled`,
and `AltText` to the home's `_appNarrationLabel`. The dot uses `_notificationVisible`.
`TXT_AppName` gets its text from the home's focused-label field. Its parent
panel uses `_showAppName` for visibility.

The tile class `0x5E564F80` is type `0x011C`, descriptor `0x2F7690`, with
allocation at `0x047C87` and `0x1196C8`.

| Tile binding | VM offset | Bytecode evidence |
| --- | --- | --- |
| `_cellphoneAppId`, u32 | `+0x00` | `0x010C17` (`0x6F050917`), `0x010C3B` |
| Label value, four bytes | `+0x04` | `0x010CA3`, boxed at `0x010CB3` |
| `_appTiledTextureId`, u64 | `+0x08` | `0x010CF3` (`0xB650AEA9`), `0x010D1B` |
| `_notificationVisible`, u8 | `+0x10` | `0x010D61` (`0xF43EB017`), `0x010D89` |
| `_isAppEnabled`, u8 | `+0x11` | `0x010DCF` (`0xEA3508CA`), `0x010DF7` |
| `_triggerPulseAnimation`, u8 | `+0x12` | `0x010E3D` (`0x5FEF3696`), `0x010E65` |

The Settings key `0x6FC7906F07CE87BA` is pushed at `0x119524`.
VISE templates the VM item and wrapper layout and writes the caller's
explicit icon key into each tile. A missing key fails registration.
The Lua facade accepts a mod PNG via `icon_path` or a 64-bit `icon_key`.
The allocation window begins at the grid clear (`0x016925..0x016928`,
native `0x044CC860`). It ends at the card-count text call `0x0491BC`,
native `0x037589B0`, with hash `0xA7853678` from `0x049181`. The script
picks that hash for two or more notifications; one gives `0xB779D600`
("1 Notification") and none gives `0xCC808DDD` ("No Notifications").
All three end the window. App count
is bounded by the title list's capacity. Re-registration keeps the same ID
and applies new tile fields at the next grid rebuild.

## Launch dispatch

The Home screen sends `LaunchFocusedApp` on `rage__fwuiInputMessageAccept`
and `TEMP_EXIT_SCREEN` on `rage__fwuiInputMessageBack`. The corresponding
folded hashes used by the script are `0xE15DE0A1` and `0xDE4D21CB`.

- `0x0233A700` builds the focus record. `0x0233A72E` tests the focus
  tag `0x984750E7`. `0x0233A78C..0x0233A792` copies the tile's bound hash,
  and `0x0233A7BC..0x0233A7BF` enqueues it on the bound channel. Focus loss
  uses tag `0xDA4D50F6`. `0x02325920` builds the select record with tag
  `0xB841988C`. The record setters at `0x01B96570`, `0x04035020`,
  `0x011CF120` and `0x04035030` write the type at `+0x00`, index at `+0x04`,
  hash at `+0x08` and an additional value at `+0x10`.
- At bytecode `0x19F8DD..0x19F8E6` the phone reads channel `0xC44A10D7`
  through native `0x044CCBA0`. This native holds the UI lock when it calls
  `0x044D1130` at `0x044CCBC7`. The helper tail-jumps to `0x04035E90`.
  `0x04035F5D..0x04035F6B` copies 24 bytes from the queue to the script.
  The script dispatches on type at `0x19F5A0`. The default branch at
  `0x19F5DD` leads to `0x19F8CF`, and `0x19F8D5` calls pop native
  `0x044CCC00`.
- `0x24A630..0x24A636` stores the launch parameter in controller `+0xC8`.
  `0x24A823` installs the focus delegate and `0x24A86D` installs the
  selection delegate at `0x1D6FD1`. `0x1D7211..0x1D721E` compares the
  event hash to that launch parameter and reads the stock focused ID
  from controller `+0xB8`. The stock name setter writes the display and
  narration values at `0x0169BC..0x0169C4` and the visibility at `0x0169A8`.

VISE detours `0x044D1130` over six whole bytes, `56 57 48 83 EC 28`.
For custom tile focus and launch, it zeroes the type in the caller's copy.
The script still pops its own queue entry. VISE publishes the custom label
and restores prior values on focus change or Back. Stock events continue
into the title's handlers. The append-only `phone_app_poll` entry consumes
pending launches, and `GameUI.update()` calls `on_open` on the Luau tick.
Removing a tile or rebuilding the home discards pending launches for it.

## Path A — engine pictures and the wallpaper layer

Home `IMG_Wallpaper` binds to `_wallpaperTiledTextureId` through a stretched
`UIImage`. The status indicator, grid and menu panels are separate siblings
above it. Changing the key alone leaves those elements in the composition.
The full-size wallpaper override guard remains active.

| Executable location | Verified operation |
| --- | --- |
| `0x0034BEB0`, `0x02478140` | Create a texture with a 14-byte description. Width and height are u16 at `+0x0/+0x2`, mip count is u16 at `+0x4`, and format is a byte at `+0x7`. |
| `0x0034BFFC` → `0x0193DE10` | Passes parameter 5, the source record, to initialization. The linear input path reads `source+0x0` and calls `0x016F7100`. A separate direct-storage path reads `source+0x10`, `+0x18` and `+0x20`. |
| `0x0164E5D..0x0164E69`, `0x04036F5F..0x04036F64` | Texture description starts at `+0x38`. Width and height are at `+0x38/+0x3A`, with a reference counter at `+0x46`. |
| `0x0193E01A..0x0193E026`, `0x0193DFD0..0x0193DFF8` | One branch stores backing memory at texture `+0x18` and clears `+0x20`. Another passes the output at `+0x20` and the `ID3D12Resource` IID at `0x063FA690` to device vtable slot `+0x428`. |
| `0x0034C063..0x0034C0B4` | Loads the texture companion from `+0x28`, sets its `+0x08` back-reference and calls initialization at `0x0501F530`. |
| `0x01D5A370`, `0x05C061F0`, `0x01D5A3E0` | Build a dictionary, add the texture by hash, then register the dictionary by 64-bit key. |
| `0x04037A10`, `0x04037A60..0x04037A8B` | Stock resolver reads renderer at context `+0x18`, image flags at data `+0x10` and a 16-byte rectangle from argument 4. |
| `0x01A2FED0`, `0x01A2FFF8` | Dictionary resolver reads an aligned rectangle and calls `0x04036F20` itself. Its result is an image reference. A second wrap reads texture fields through this reference. |
| `0x013B8A20`, `0x013B88D7..0x013B88DF` | Gate reads the key at reference `+0x08` and returns a boolean in `AL`. Its caller maps true to load state 4. |
| `0x015BE960`, `0x015BE9B7..0x015BE9C2` | Natural size writes two floats at output `+0/+4`. The caller at `0x015BE764` uses that pair immediately. |

The fixed picture path calls the dictionary resolver once, preserves image
flags and supplies the readiness and size contracts for images up to 512 by
512. The constructor establishes initial pixel upload. A recurring update
still needs a resource-specific upload and synchronization path.

### Single pictures of the UI texture packs

The pictures in `data/ttdb/ui/*.ttpf` belong to no dictionary. Static findings:

| Executable location | Verified operation |
| --- | --- |
| `0x04F66960` | Looks a 64-bit key up in the texture packs; null when none has it. The stock resolver `0x04037A10` and `TXD::_DOES_TEXTURE_DICT_EXIST` call it. |
| `0x044F14C0` | `TXD::_REQUEST_TEXTURE_DICTS_ASYNC`: looks up every key of a script array (count `+0x08`, element size `+0x10`, first key `+0x28`), builds a script resource of type 7 (constructor `0x029E8E30`, vtable `0x063098D0`), hands it to the script's list and returns an async result of the type in argument 3. |
| `0x044F9770` | Group id for an array of keys. The group's name is a hash over the sorted keys, for one key the key itself. Adds one reference in the table at `0x09E24908`; a new group takes one of 100 ids, `-1` when none is free. The resource keeps the id at `+0x10`. |
| `0x029E8E20` → `0x044FA790` | Resource slot 5: gives the reference back by group id. The group goes with its last reference. |
| `0x044F1730` | Whether the group with this name is loaded (`TXD::_HAS_TEXTURE_DICT_LOADED`). |
| `0x03C345D0` | `GRAPHICS::_DRAW_SPRITE_WITH_UV`(picture key, group name, ...): returns without drawing while the group is not loaded. |

| Date | Checked in game | How |
| --- | --- | --- |
| 2026-12-17 | Single pictures held through `0x029E8E30` by VISE: a phone wallpaper 512x1024, area lettering 512x128, photos 512x256, a map 1024x1024; 32 held at once | Drawn by a script with `_DRAW_SPRITE_WITH_UV` and seen on the screen and on the phone's render target; each reported loaded 0.02 to 0.03 s after the request and given back through `0x029E8E20`. The wallpaper stayed loaded and drawn through a save load. |

## Path B — the phone's render target

`000182_214c9fc2a86332b5.#mt` defines `MV_Phone` with predicate `Cellphone`.
Its logical dimensions are 864 by 1536 under `VB_PhoneScaler`.
`uiRenderTargetModelBehavior` clears each frame and binds `RenderTargetId`
to `UiCellphoneApplicationBase._renderTargetId`. The executable metadata
holds the behavior and property hashes (`0xB1B0768B`, `0xF03FAB38`)
at `0x06864EC8` and `0x06864C29`.

- `gamemodes` registers `UiCellphoneApplicationBase` (`0xDBC891B6`) at
  `0x21B448` and `0x23B216`. It pushes the binding hash `0x25925CD0` at
  `0x21B3E0` and `0x23B1AE`. The allocation result is stored at the
  binding object's VM `+0x08` and notified at `0x21B471` and `0x23B23F`.
- The calls at `0x21B459` and `0x23B227` are slot 2 of `0x7A60`. The
  `shared` import range starts at `0x185A`, so the type resolves to
  `0x6206`. Its descriptor is at resource `0xD13A00`, and slot 2 points
  to bytecode `0x5151F2`. That helper allocates **512 by 512 RGBA8 UNORM**
  (format `0x1C`) through native `0x03C052D0` at `0x515200`.
- Slot 5 binds an allocated ID to the entity through native `0x03C17F90`
  at `shared` bytecode `0x51525F`. `gamemodes` call `0x21B4FA` passes
  the binding object's ID. Slot 4 releases it through `0x03C06EF0` at
  `0x515232` and writes the `-1` sentinel.
- x64 allocation reaches `0x02615F50` via `0x03C37740`. `0x026160A7`
  calls `0x0260F1A0`, which writes the key at `0x0260F1F5` into a table
  with `0x890`-byte buckets, `0x88`-byte entries and bucket offset `+0x10`.
  The generic texture lookup at `0x0260C980` tries two pools via
  `0x006C0E90` and returns record `+0x58` when its mask at `+0x75` permits.
- Entity association reaches `0x01A01960` via `0x03C21A80` and
  `0x026175A0`. It takes the entity lock at `0x01A0199B`. The lookup at
  `0x02617600` uses `0xF10`-byte buckets and `0xF0`-byte entries keyed by
  entity. `0x026176C2` loads a value from bucket/entry base `+0x28` with
  a `0x38` stride for selector `0..3`.

Path B reaches the full glass target and avoids changing individual Home
layers. A per-frame copy would have to run after the movie clear and draw
and before the entity shader samples the target. Allocation and binding do
not pin that point, the target's resource state, or the fence that lets the
mod reuse an upload. A native surface and its in-app input routing remain
unavailable. The offline tests cover tile and launch behavior. Icon
rendering, controller selection, and repeated Back with
`enable_overlay=false` still need an in-game run.
