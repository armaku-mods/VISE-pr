#ifndef VISE_COMPAT_VICEHOOK_V010_H
#define VISE_COMPAT_VICEHOOK_V010_H

/*
 * VISE clean-room MIT compatibility header: ViceHook v0.10.0 / v0.10.1 C ABI additions.
 */

#include <vicehook/main.h>

/* Text translation for virtual-key presses in the calling thread's keyboard layout. */
VH_API int keyToText(DWORD vk, char* out, int cap);

/* Width of drawText (font 0) as a fraction of window width, trailing spaces included. */
VH_API float getTextWidth(const char* utf8, float size);

/* Map markers (blips), script thread only. */
#define VH_MARKER_WAYPOINT  0x85C4987Bu
#define VH_MARKER_FRIENDLY  0xFAAB68A9u
#define VH_MARKER_OBJECTIVE 0x1857A152u
#define VH_MARKER_SAFEHOUSE 0xFA79D23Fu

VH_API int mapMarkerAdd(Vector3 pos, uint32_t style);
VH_API int mapMarkerAddForEntity(Entity entity, uint32_t style);
VH_API BOOL mapMarkerMove(int id, Vector3 pos);
VH_API BOOL mapMarkerRemove(int id);
VH_API BOOL mapMarkerName(int id, uint32_t label);

/* Story flow state and control (build 1.0.2.1, script fiber only). */
typedef struct VhFlow {
    BOOL running;
    BOOL ticking;
    BOOL busy;
    int activeNodes;
} VhFlow;

VH_API BOOL getFlowState(VhFlow* out);
VH_API BOOL setFlowRunning(BOOL run);
VH_API int getFlowActiveNodes(uint32_t* out, int cap);

/* Premultiplied BGRA (uint32 0xAARRGGBB, row-major). The buffer is copied.
   Any thread. The id is drawn with drawImage. -1 on reject.
   setTexturePixels returns FALSE unless the id came from createTextureFromPixels. */
VH_API int createTextureFromPixels(const uint32_t* bgra, int width, int height);
VH_API BOOL setTexturePixels(int texture, const uint32_t* bgra, int width, int height);

/* Game-script native call observation (script fiber only). */
typedef void (*NativeWatcher)(uint64_t id, const uint64_t* args, int argc, const uint64_t* ret);
VH_API BOOL nativeWatch(uint64_t id, NativeWatcher watcher);

/* In-game phone home-screen app tiles (script fiber only). */
VH_API BOOL phoneAppAdd(uint32_t id, uint64_t icon);
VH_API BOOL phoneAppRemove(uint32_t id);
VH_API int phoneAppShown(uint32_t id);

/* Plugin unload callback registered for a loaded module. */
VH_API void unloadHandlerRegister(HMODULE module, void (*handler)(void));

#endif /* VISE_COMPAT_VICEHOOK_V010_H */
