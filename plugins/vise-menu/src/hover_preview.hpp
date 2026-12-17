#pragma once

#include "hover_preview_target.hpp"
#include "scarlett_runtime.hpp"

#include <cmath>
#include <cstdint>
#include <vector>

namespace vise_menu {

// GTA VI cancels FORCE_APPLY_* when RELEASE_OUTFIT_COLLECTION runs on the same tick.
inline constexpr double kOutfitCollectionReleaseDelay = 2.0;
inline constexpr std::size_t kMaxDeferredOutfitCollections = 8u;

struct DeferredOutfitCollection {
    uint32_t handle = 0xFFFFu;
    double remaining_seconds = 0.0;
};

template <typename ReleaseFn>
void enqueue_deferred_outfit_collection(std::vector<DeferredOutfitCollection>& queue,
                                        uint32_t handle,
                                        ReleaseFn&& release_now) {
    if (!natives::is_valid_outfit_collection(handle)) {
        return;
    }
    if (queue.size() >= kMaxDeferredOutfitCollections) {
        const uint32_t oldest = queue.front().handle;
        queue.erase(queue.begin());
        if (natives::is_valid_outfit_collection(oldest)) {
            release_now(oldest);
        }
    }
    queue.push_back(DeferredOutfitCollection{handle, kOutfitCollectionReleaseDelay});
}

template <typename ReleaseFn>
void poll_deferred_outfit_collections(std::vector<DeferredOutfitCollection>& queue,
                                      double dt,
                                      ReleaseFn&& release_now) {
    const double step = (std::isfinite(dt) && dt > 0.0) ? dt : 0.0;
    for (auto it = queue.begin(); it != queue.end();) {
        it->remaining_seconds -= step;
        if (it->remaining_seconds <= 0.0) {
            if (natives::is_valid_outfit_collection(it->handle)) {
                release_now(it->handle);
            }
            it = queue.erase(it);
        } else {
            ++it;
        }
    }
}

template <typename ReleaseFn>
void flush_deferred_outfit_collections(std::vector<DeferredOutfitCollection>& queue,
                                       ReleaseFn&& release_now) {
    for (const DeferredOutfitCollection& entry : queue) {
        if (natives::is_valid_outfit_collection(entry.handle)) {
            release_now(entry.handle);
        }
    }
    queue.clear();
}

[[nodiscard]] bool gameplay_ped_ready(const natives::Invoker& inv, vise::NativeHandle ped) noexcept;
[[nodiscard]] uint32_t capture_ped_appearance(const natives::Invoker& inv, vise::NativeHandle ped) noexcept;
[[nodiscard]] bool apply_ped_appearance(const natives::Invoker& inv, vise::NativeHandle ped,
                                       uint32_t collection) noexcept;

class HoverPreview {
public:
    struct EntityTasks {
        bool (*submit)(const natives::Invoker&, HoverPreviewTarget, vise::Vec3, float,
                       scarlett::AsyncEntityTask&, bool& transient_retry) noexcept;
        int (*poll)(scarlett::AsyncEntityTask&, vise::NativeHandle&, bool&) noexcept;
    };

    HoverPreview() noexcept;
    explicit HoverPreview(EntityTasks tasks) noexcept : tasks_(tasks) {}

    void select(const natives::Invoker& inv, HoverPreviewSelection selection);
    void tick(const natives::Invoker& inv, vise::NativeHandle ped, double dt, bool blocked);
    void activate(const natives::Invoker& inv, HoverPreviewKind kind, vise::NativeHandle ped = {},
                  HoverPreviewTarget commit = {});
    void shutdown(const natives::Invoker& inv);

private:
    enum class Phase { Debounce, LoadingModel, Submitting, Creating, Visible, Finished };

    static constexpr uint32_t kNoCollection = 0xFFFFu;

    void release_model(const natives::Invoker& inv);
    void delete_entity(const natives::Invoker& inv, HoverPreviewKind kind, vise::NativeHandle entity);
    void clear_entity(const natives::Invoker& inv);
    bool restore_appearance(const natives::Invoker& inv);
    void release_appearance(const natives::Invoker& inv);
    void defer_collection_release(const natives::Invoker& inv, uint32_t handle);
    void poll_deferred_collections(const natives::Invoker& inv, double dt);
    void flush_deferred_collections(const natives::Invoker& inv);
    void preview_appearance(const natives::Invoker& inv, vise::NativeHandle ped);
    void poll_entity(const natives::Invoker& inv);

    EntityTasks tasks_;
    HoverPreviewSelection selection_{};
    Phase phase_ = Phase::Debounce;
    bool debounce_started_ = false;
    bool activated_ = false;
    double elapsed_ = 0.0;
    uint64_t requested_model_ = 0u;
    scarlett::AsyncEntityTask task_{};
    HoverPreviewKind task_kind_ = HoverPreviewKind::None;
    vise::NativeHandle entity_{};
    vise::NativeHandle owner_{};
    float heading_ = 0.0f;
    uint32_t appearance_ = kNoCollection;
    bool appearance_changed_ = false;
    bool release_appearance_after_restore_ = false;
    std::vector<DeferredOutfitCollection> deferred_collections_{};
};

} // namespace vise_menu
