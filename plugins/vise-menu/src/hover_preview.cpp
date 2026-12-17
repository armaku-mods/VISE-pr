#include "hover_preview.hpp"

#include "trainer.hpp"
#include "wardrobe_catalog_data.hpp"
#include "wardrobe_logic.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>
#include <optional>
#include <vector>

namespace vise_menu {
namespace {

constexpr uint32_t kNoCollection = 0xFFFFu;
constexpr float kTurnRate = 25.0f * std::numbers::pi_v<float> / 180.0f;
constexpr double kModelTimeout = 4.0;
constexpr double kSubmitRetryTimeout = 3.0;

struct PreviewPose {
    vise::Vec3 position;
    float heading;
};

bool finite(vise::Vec3 vec) noexcept {
    return std::isfinite(vec.x) && std::isfinite(vec.y) && std::isfinite(vec.z);
}

bool exists(const natives::Invoker& inv, vise::NativeHandle entity) noexcept {
    return Trainer::entity_guid_callable(entity) &&
           inv.call<bool>(natives::hash::DOES_ENTITY_EXIST, entity);
}

bool same_ped(vise::NativeHandle a, vise::NativeHandle b) noexcept {
    return a.lo == b.lo && a.hi == b.hi;
}

bool inactive(const natives::Invoker& inv, uint64_t native) noexcept {
    vise::NativeCall call{};
    return inv.call_raw(native, call) && !call.return_bool();
}

double debounce(HoverPreviewKind kind) noexcept {
    switch (kind) {
    case HoverPreviewKind::Vehicle: return 0.220;
    case HoverPreviewKind::Weapon: return 0.180;
    case HoverPreviewKind::Wardrobe: return 0.150;
    default: return 0.0;
    }
}

std::optional<PreviewPose> preview_pose(const natives::Invoker& inv, vise::NativeHandle ped,
                                        HoverPreviewTarget target) {
    const auto cam = inv.call<vise::Vec3>(natives::hash::GET_GAMEPLAY_CAM_COORD);
    const auto rot = inv.call<vise::Vec3>(natives::hash::GET_GAMEPLAY_CAM_ROT, int32_t{2});
    const auto player = inv.call<vise::Vec3>(natives::hash::GET_ENTITY_COORDS, ped, true);
    if (!finite(cam) || !finite(rot) || !finite(player)) {
        return std::nullopt;
    }
    const float x = -std::sin(rot.z);
    const float y = std::cos(rot.z);
    if (target.kind == HoverPreviewKind::Weapon) {
        const float reach = 1.8f * std::cos(rot.x);
        vise::Vec3 pos{cam.x + x * reach, cam.y + y * reach, cam.z + 1.8f * std::sin(rot.x)};
        if (std::hypot(pos.x - player.x, pos.y - player.y, pos.z - (player.z + 0.9f)) < 0.75f) {
            pos.x += y * 0.8f;
            pos.y -= x * 0.8f;
        }
        return PreviewPose{pos, rot.z};
    }

    natives::AlignedVec3 min_bounds{}, max_bounds{};
    inv.call<void>(natives::hash::GET_MODEL_DIMENSIONS, target.hash, &min_bounds, &max_bounds);
    const float radius = std::hypot(std::max(std::abs(min_bounds.x), std::abs(max_bounds.x)),
                                    std::max(std::abs(min_bounds.y), std::abs(max_bounds.y)));
    if (!std::isfinite(radius) || radius > 30.0f || !std::isfinite(min_bounds.z)) {
        return std::nullopt;
    }
    const float distance = std::max(6.5f, radius + 2.0f);
    const vise::Vec3 probe{player.x + x * distance, player.y + y * distance, player.z + 2.5f};
    float ground = 0.0f;
    natives::AlignedVec3 normal{};
    if (!inv.call<bool>(natives::hash::GET_GROUND_Z_AND_NORMAL, probe, &ground, &normal) ||
        !std::isfinite(ground) || ground < player.z - 5.0f || ground > probe.z) {
        return std::nullopt;
    }
    return PreviewPose{{probe.x, probe.y, ground + std::max(0.0f, -min_bounds.z) + 0.12f}, rot.z};
}

bool submit_preview_entity(const natives::Invoker& inv, HoverPreviewTarget target,
                           vise::Vec3 pos, float heading, scarlett::AsyncEntityTask& task,
                           bool& transient_retry) noexcept {
    transient_retry = false;
    if (target.kind == HoverPreviewKind::Vehicle) {
        std::string reason;
        if (scarlett::submit_vehicle_create_task(inv, target.hash, pos, heading, task, &reason)) {
            return true;
        }
        transient_retry = scarlett::is_transient_task_token_reason(reason);
        return false;
    }
    if (scarlett::submit_weapon_object_task(inv, static_cast<uint32_t>(target.hash), pos, heading, task)) {
        return true;
    }
    transient_retry = scarlett::async_task_spawner_ready();
    return false;
}

} // namespace

bool gameplay_ped_ready(const natives::Invoker& inv, vise::NativeHandle ped) noexcept {
    return exists(inv, ped) &&
           inactive(inv, vise::natives::ANIMSCENE::_IS_CUTSCENE_PLAYING) &&
           inactive(inv, natives::hash::IS_PLAYER_SWITCH_IN_PROGRESS);
}

uint32_t capture_ped_appearance(const natives::Invoker& inv, vise::NativeHandle ped) noexcept {
    vise::NativeCall request{};
    if (!inv.call_raw(natives::hash::REQUEST_OUTFIT_COLLECTION, request) || request.ctx.return_count == 0u) {
        return kNoCollection;
    }
    const uint32_t collection = request.return_u32();
    if (!natives::is_valid_outfit_collection(collection)) {
        return kNoCollection;
    }
    if (inv.call<bool>(natives::hash::COPY_APPEARANCE_OF_PED_TO_COLL, ped, collection) ||
        inv.call<bool>(natives::hash::COPY_PED_OUTFIT_TO_COLLECTION, ped, collection)) {
        return collection;
    }
    inv.call<void>(natives::hash::RELEASE_OUTFIT_COLLECTION, collection);
    return kNoCollection;
}

bool apply_ped_appearance(const natives::Invoker& inv, vise::NativeHandle ped, uint32_t collection) noexcept {
    return inv.call<bool>(natives::hash::FORCE_APPLY_OUTFIT_AND_OV_FROM_COLL,
                          collection, uint64_t{0}, ped, uint64_t{0}, uint64_t{0}, uint32_t{0}) ||
           inv.call<bool>(natives::hash::FORCE_APPLY_OUTFIT_FROM_COLL,
                          collection, uint64_t{0}, ped, uint32_t{0});
}

HoverPreview::HoverPreview() noexcept
    : HoverPreview({&submit_preview_entity, &scarlett::poll_async_entity_task}) {}

void HoverPreview::release_model(const natives::Invoker& inv) {
    if (requested_model_ != 0u) {
        inv.call<void>(natives::hash::SET_MODEL_AS_NO_LONGER_NEEDED, requested_model_);
        requested_model_ = 0u;
    }
}

void HoverPreview::delete_entity(const natives::Invoker& inv, HoverPreviewKind kind,
                                 vise::NativeHandle entity) {
    if (!exists(inv, entity)) {
        return;
    }
    inv.call<void>(natives::hash::SET_ENTITY_AS_MISSION_ENTITY, entity, true, true);
    if (kind == HoverPreviewKind::Vehicle) {
        natives::delete_vehicle_safe(inv, entity);
    } else {
        natives::delete_entity_safe(inv, entity);
    }
}

void HoverPreview::clear_entity(const natives::Invoker& inv) {
    delete_entity(inv, selection_.target.kind, entity_);
    entity_ = {};
    release_model(inv);
    // Keep ownership of any submitted task until the result can be deleted.
    phase_ = Phase::Debounce;
    debounce_started_ = false;
    elapsed_ = 0.0;
}

bool HoverPreview::restore_appearance(const natives::Invoker& inv) {
    bool restored_now = false;
    if (appearance_changed_) {
        if (exists(inv, owner_)) {
            if (!apply_ped_appearance(inv, owner_, appearance_)) {
                return false;
            }
            restored_now = true;
        }
        appearance_changed_ = false;
    }
    if (release_appearance_after_restore_) {
        if (restored_now && natives::is_valid_outfit_collection(appearance_)) {
            defer_collection_release(inv, appearance_);
            appearance_ = kNoCollection;
            appearance_changed_ = false;
            release_appearance_after_restore_ = false;
        } else {
            release_appearance(inv);
        }
    }
    return true;
}

void HoverPreview::defer_collection_release(const natives::Invoker& inv, uint32_t handle) {
    enqueue_deferred_outfit_collection(deferred_collections_, handle, [&](uint32_t ready) {
        inv.call<void>(natives::hash::RELEASE_OUTFIT_COLLECTION, ready);
    });
}

void HoverPreview::poll_deferred_collections(const natives::Invoker& inv, double dt) {
    poll_deferred_outfit_collections(deferred_collections_, dt, [&](uint32_t ready) {
        inv.call<void>(natives::hash::RELEASE_OUTFIT_COLLECTION, ready);
    });
}

void HoverPreview::flush_deferred_collections(const natives::Invoker& inv) {
    flush_deferred_outfit_collections(deferred_collections_, [&](uint32_t ready) {
        inv.call<void>(natives::hash::RELEASE_OUTFIT_COLLECTION, ready);
    });
}

void HoverPreview::release_appearance(const natives::Invoker& inv) {
    if (natives::is_valid_outfit_collection(appearance_)) {
        inv.call<void>(natives::hash::RELEASE_OUTFIT_COLLECTION, appearance_);
    }
    appearance_ = kNoCollection;
    appearance_changed_ = false;
    release_appearance_after_restore_ = false;
}

void HoverPreview::select(const natives::Invoker& inv, HoverPreviewSelection selection) {
    if (selection == selection_) {
        return;
    }
    clear_entity(inv);
    release_appearance_after_restore_ = release_appearance_after_restore_ ||
                                        selection.target.kind != HoverPreviewKind::Wardrobe ||
                                        selection.page_revision != selection_.page_revision;
    (void)restore_appearance(inv);
    selection_ = selection;
    activated_ = false;
}

void HoverPreview::activate(const natives::Invoker& inv, HoverPreviewKind kind,
                            vise::NativeHandle ped, HoverPreviewTarget commit) {
    if (selection_.target.kind != kind) {
        return;
    }
    activated_ = true;
    clear_entity(inv);
    if (appearance_changed_ && commit == selection_.target && same_ped(owner_, ped) &&
        gameplay_ped_ready(inv, ped) && !release_appearance_after_restore_) {
        release_appearance(inv);
    } else {
        release_appearance_after_restore_ = true;
        (void)restore_appearance(inv);
    }
}

void HoverPreview::preview_appearance(const natives::Invoker& inv, vise::NativeHandle ped) {
    const auto target = selection_.target;
    const auto item = static_cast<uint32_t>(target.hash);
    const uint32_t character = scarlett::resolve_ped_perschar_hash(inv, ped);
    const auto* catalog = wardrobe_catalog::find_wardrobe_item(item);
    if (character == 0u || wardrobe_logic::is_wardrobe_body_item(item) ||
        (catalog && !wardrobe_catalog::item_matches_gender(
            *catalog, character == scarlett::kPersCharJason, false))) {
        return;
    }
    if (!natives::is_valid_outfit_collection(appearance_)) {
        appearance_ = capture_ped_appearance(inv, ped);
    }
    if (!natives::is_valid_outfit_collection(appearance_)) {
        return;
    }
    appearance_changed_ = true;
    bool applied = false;
    if (target.variant == 0u && scarlett::game_image_base() != 0u) {
        applied = scarlett::dress_ped_live_items(inv, ped, &item, 1u);
        if (applied && catalog) {
            std::vector<uint32_t> conflicting;
            wardrobe_logic::append_conflicting_other_metaped_categories(catalog->category_idx, conflicting);
            if (!conflicting.empty() && scarlett::remove_ped_metaped_categories(
                    inv, ped, conflicting.data(), conflicting.size())) {
                applied = scarlett::dress_ped_live_items(inv, ped, &item, 1u);
            }
        }
    } else {
        const auto working = capture_ped_appearance(inv, ped);
        if (natives::is_valid_outfit_collection(working)) {
            const auto pair = natives::pack_outfit_item_pair(item, target.variant);
            applied = inv.call<bool>(natives::hash::INSERT_OUTFIT_COLLECTION_ITEM, working, pair) &&
                      apply_ped_appearance(inv, ped, working);
            if (applied) {
                defer_collection_release(inv, working);
            } else {
                inv.call<void>(natives::hash::RELEASE_OUTFIT_COLLECTION, working);
            }
        }
    }
    phase_ = applied ? Phase::Visible : Phase::Finished;
    if (!applied) {
        release_appearance_after_restore_ = true;
        (void)restore_appearance(inv);
    }
}

void HoverPreview::poll_entity(const natives::Invoker& inv) {
    if (!task_.active) {
        return;
    }
    vise::NativeHandle entity{};
    bool refused = false;
    const auto result = tasks_.poll(task_, entity, refused);
    if (result == 0) {
        return;
    }
    if (phase_ != Phase::Creating) {
        delete_entity(inv, task_kind_, entity);
        return;
    }
    release_model(inv);
    if (result < 0 || !exists(inv, entity)) {
        phase_ = Phase::Finished;
        return;
    }
    entity_ = entity;
    phase_ = Phase::Visible;
    inv.call<void>(natives::hash::SET_ENTITY_AS_MISSION_ENTITY, entity_, true, true);
    inv.call<void>(natives::hash::FREEZE_ENTITY_POSITION, entity_, true);
    inv.call<void>(natives::hash::SET_ENTITY_COLLISION, entity_, false, false, false);
    inv.call<void>(natives::hash::SET_ENTITY_INVINCIBLE, entity_, true);
    if (task_kind_ == HoverPreviewKind::Vehicle) {
        inv.call<void>(natives::hash::SET_VEHICLE_GRAVITY, entity_, false);
        inv.call<void>(natives::hash::SET_VEHICLE_DOORS_LOCKED, entity_, int32_t{2});
        inv.call<void>(natives::hash::SET_ENTITY_ALPHA, entity_, int32_t{200}, false);
    }
    inv.call<void>(natives::hash::SET_ENTITY_VISIBLE, entity_, true);
}

void HoverPreview::tick(const natives::Invoker& inv, vise::NativeHandle ped, double dt, bool blocked) {
    poll_deferred_collections(inv, dt);
    const auto target = selection_.target;
    const bool ready = !activated_ && !blocked && target.kind != HoverPreviewKind::None &&
                       gameplay_ped_ready(inv, ped);
    if (!ready || !same_ped(ped, owner_)) {
        clear_entity(inv);
        release_appearance_after_restore_ = true;
        if (!restore_appearance(inv)) {
            poll_entity(inv);
            return;
        }
        owner_ = ready ? ped : vise::NativeHandle{};
    }

    poll_entity(inv);
    if (!ready || task_.active ||
        (phase_ != Phase::Visible && !restore_appearance(inv))) {
        return;
    }
    if (phase_ == Phase::Debounce && !debounce_started_) {
        debounce_started_ = true;
        return;
    }
    if (phase_ == Phase::Visible) {
        if (entity_.valid()) {
            if (exists(inv, entity_)) {
                heading_ = std::remainder(heading_ + kTurnRate * static_cast<float>(dt),
                                          2.0f * std::numbers::pi_v<float>);
                inv.call<void>(natives::hash::SET_ENTITY_HEADING, entity_, heading_);
            } else {
                entity_ = {};
                phase_ = Phase::Finished;
            }
        }
        return;
    }

    elapsed_ += dt;
    if (phase_ == Phase::Debounce && elapsed_ >= debounce(target.kind)) {
        phase_ = Phase::Finished;
        if (target.kind == HoverPreviewKind::Wardrobe) {
            preview_appearance(inv, ped);
        } else if (target.kind == HoverPreviewKind::Weapon) {
            if (inv.call<bool>(natives::hash::IS_WEAPON_VALID, static_cast<uint32_t>(target.hash))) {
                const auto pose = preview_pose(inv, ped, target);
                bool transient_retry = false;
                if (pose && tasks_.submit(inv, target, pose->position, pose->heading, task_, transient_retry)) {
                    task_kind_ = target.kind;
                    heading_ = pose->heading;
                    phase_ = Phase::Creating;
                } else if (pose && transient_retry) {
                    elapsed_ = 0.0;
                    phase_ = Phase::Submitting;
                }
            }
        } else if (inv.call<bool>(natives::hash::IS_MODEL_VALID, target.hash) &&
                   inv.call<bool>(natives::hash::IS_MODEL_A_VEHICLE, target.hash)) {
            requested_model_ = target.hash;
            inv.call<void>(natives::hash::REQUEST_MODEL, requested_model_);
            elapsed_ = 0.0;
            phase_ = Phase::LoadingModel;
        }
    } else if (phase_ == Phase::LoadingModel) {
        if (elapsed_ >= kModelTimeout) {
            release_model(inv);
            phase_ = Phase::Finished;
        } else if (inv.call<bool>(natives::hash::HAS_MODEL_LOADED, requested_model_)) {
            const auto pose = preview_pose(inv, ped, target);
            bool transient_retry = false;
            if (pose && tasks_.submit(inv, target, pose->position, pose->heading, task_, transient_retry)) {
                task_kind_ = target.kind;
                heading_ = pose->heading;
                phase_ = Phase::Creating;
            } else if (pose && transient_retry) {
                elapsed_ = 0.0;
                phase_ = Phase::Submitting;
            } else {
                release_model(inv);
                phase_ = Phase::Finished;
            }
        }
    } else if (phase_ == Phase::Submitting) {
        if (elapsed_ >= kSubmitRetryTimeout) {
            release_model(inv);
            phase_ = Phase::Finished;
        } else {
            const auto pose = preview_pose(inv, ped, target);
            bool transient_retry = false;
            if (pose && tasks_.submit(inv, target, pose->position, pose->heading, task_, transient_retry)) {
                task_kind_ = target.kind;
                heading_ = pose->heading;
                phase_ = Phase::Creating;
            } else if (!pose || !transient_retry) {
                release_model(inv);
                phase_ = Phase::Finished;
            }
        }
    }
}

void HoverPreview::shutdown(const natives::Invoker& inv) {
    select(inv, {});
    // The host currently ends script-tick native access before live plugin
    // shutdown. Drain a completed task when the host still permits cleanup.
    poll_entity(inv);
    (void)restore_appearance(inv);
    release_appearance(inv);
    flush_deferred_collections(inv);
    (void)scarlett::retire_async_entity_task(task_);
}

} // namespace vise_menu
