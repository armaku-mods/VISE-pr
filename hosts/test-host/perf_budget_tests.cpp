#include <vise/offline_core.hpp>
#include <vise/perf_budget.hpp>

#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <string>
#include <thread>

namespace {

using vise::PerfBudgetTracker;

#define CHECK(expr)                                                                        \
    do {                                                                                   \
        if (!(expr)) {                                                                     \
            std::fprintf(stderr, "%s:%d: CHECK failed: %s\n", __FILE__, __LINE__, #expr); \
            return false;                                                                  \
        }                                                                                  \
    } while (0)

bool test_empty_name_rejected()
{
    PerfBudgetTracker tracker;
    CHECK(!tracker.record("", 100));
    CHECK(!tracker.record(std::string_view{}, 100));
    const PerfBudgetTracker::Snapshot snap = tracker.snapshot();
    CHECK(snap.slot_count == 0u);
    CHECK(snap.frames == 0u);
    CHECK(snap.last_hitch[0] == '\0');
    return true;
}

bool test_window_avg_p95_max()
{
    PerfBudgetTracker tracker;
    // Samples 0..119. sum = 7140, rounded avg = 60, nearest-rank p95 = 113, max = 119.
    for (std::uint32_t i = 0; i < PerfBudgetTracker::window_size; ++i)
        CHECK(tracker.record("vise-luau", i));

    PerfBudgetTracker::Snapshot snap = tracker.snapshot();
    CHECK(snap.slot_count == 1u);
    CHECK(std::strcmp(snap.scopes[0].name, "vise-luau") == 0);
    CHECK(snap.scopes[0].sample_count == 120u);
    CHECK(snap.scopes[0].avg_us == 60u);
    CHECK(snap.scopes[0].p95_us == 113u);
    CHECK(snap.scopes[0].max_us == 119u);
    CHECK(snap.scopes[0].hitch_count == 0u);
    CHECK(snap.scopes[0].severe_hitch_count == 0u);

    // Drop the oldest (0) and append 5000. Window is 1..119 plus 5000.
    CHECK(tracker.record("vise-luau", 5000));
    snap = tracker.snapshot();
    CHECK(snap.scopes[0].sample_count == 120u);
    CHECK(snap.scopes[0].max_us == 5000u);
    CHECK(snap.scopes[0].avg_us == 101u);
    CHECK(snap.scopes[0].p95_us == 114u);
    CHECK(snap.scopes[0].hitch_count == 1u);
    CHECK(snap.scopes[0].severe_hitch_count == 0u);

    for (std::uint32_t i = 0; i < PerfBudgetTracker::window_size; ++i)
        CHECK(tracker.record("vise-luau", 10));
    snap = tracker.snapshot();
    CHECK(snap.scopes[0].sample_count == 120u);
    CHECK(snap.scopes[0].max_us == 10u);
    CHECK(snap.scopes[0].hitch_count == 0u);
    CHECK(snap.scopes[0].p95_us == 10u);
    CHECK(snap.scopes[0].avg_us == 10u);
    return true;
}

bool test_hitch_thresholds_are_strict()
{
    PerfBudgetTracker tracker;
    CHECK(tracker.record("vise-menu", PerfBudgetTracker::hitch_us));
    CHECK(tracker.record("vise-menu", PerfBudgetTracker::hitch_us + 1u));
    CHECK(tracker.record("vise-menu", PerfBudgetTracker::severe_hitch_us));
    CHECK(tracker.record("vise-menu", PerfBudgetTracker::severe_hitch_us + 1u));
    const PerfBudgetTracker::Snapshot snap = tracker.snapshot();
    CHECK(snap.scopes[0].sample_count == 4u);
    // 4000 is not a hitch. 4001, 16667, and 16668 are. Only 16668 is severe.
    CHECK(snap.scopes[0].hitch_count == 3u);
    CHECK(snap.scopes[0].severe_hitch_count == 1u);
    CHECK(snap.scopes[0].max_us == static_cast<std::uint32_t>(PerfBudgetTracker::severe_hitch_us + 1u));
    return true;
}

bool test_saturated_duration()
{
    PerfBudgetTracker tracker;
    CHECK(tracker.record("vicehook", std::numeric_limits<std::uint64_t>::max()));
    const PerfBudgetTracker::Snapshot snap = tracker.snapshot();
    CHECK(snap.scopes[0].max_us == std::numeric_limits<std::uint32_t>::max());
    CHECK(snap.scopes[0].avg_us == std::numeric_limits<std::uint32_t>::max());
    CHECK(snap.scopes[0].p95_us == std::numeric_limits<std::uint32_t>::max());
    CHECK(snap.scopes[0].severe_hitch_count == 1u);
    return true;
}

bool test_frame_hitch_diagnostic()
{
    PerfBudgetTracker tracker;
    CHECK(tracker.record("vise-vfs", 1000));
    CHECK(tracker.record("script:hud", 1000));
    tracker.end_frame();
    PerfBudgetTracker::Snapshot snap = tracker.snapshot();
    CHECK(snap.frames == 1u);
    CHECK(snap.last_frame_us == 2000u);
    CHECK(snap.frame_hitch_count == 0u);
    CHECK(snap.frame_severe_count == 0u);
    CHECK(snap.last_hitch[0] == '\0');

    CHECK(tracker.record("vise-vfs", 2000));
    CHECK(tracker.record("script:hud", 3000));
    tracker.end_frame();
    snap = tracker.snapshot();
    CHECK(snap.frames == 2u);
    CHECK(snap.last_frame_us == 5000u);
    CHECK(snap.frame_hitch_count == 1u);
    CHECK(snap.frame_severe_count == 0u);
    CHECK(std::strcmp(snap.last_hitch, "hitch 5000us top script:hud 3000us") == 0);

    // A quiet frame keeps the previous diagnostic.
    tracker.end_frame();
    snap = tracker.snapshot();
    CHECK(snap.frames == 3u);
    CHECK(snap.last_frame_us == 0u);
    CHECK(snap.frame_hitch_count == 1u);
    CHECK(std::strcmp(snap.last_hitch, "hitch 5000us top script:hud 3000us") == 0);

    CHECK(tracker.record("vise-luau", 10000));
    CHECK(tracker.record("vise-menu", 8000));
    tracker.end_frame();
    snap = tracker.snapshot();
    CHECK(snap.last_frame_us == 18000u);
    CHECK(snap.frame_hitch_count == 2u);
    CHECK(snap.frame_severe_count == 1u);
    CHECK(std::strcmp(snap.last_hitch, "severe 18000us top vise-luau 10000us") == 0);

    // Exact thresholds do not trip.
    PerfBudgetTracker edge;
    CHECK(edge.record("vise-menu", PerfBudgetTracker::hitch_us));
    edge.end_frame();
    snap = edge.snapshot();
    CHECK(snap.frame_hitch_count == 0u);
    CHECK(edge.record("vise-menu", PerfBudgetTracker::severe_hitch_us));
    edge.end_frame();
    snap = edge.snapshot();
    CHECK(snap.frame_hitch_count == 1u);
    CHECK(snap.frame_severe_count == 0u);
    CHECK(std::strcmp(snap.last_hitch, "hitch 16667us top vise-menu 16667us") == 0);
    return true;
}

bool test_slot_saturation_and_truncation()
{
    PerfBudgetTracker tracker;
    char name[16]{};
    for (std::uint32_t i = 0; i < PerfBudgetTracker::max_slots; ++i) {
        std::snprintf(name, sizeof(name), "s%u", i);
        CHECK(tracker.record(name, 10 + i));
    }
    CHECK(!tracker.record("one-past-the-end", 99999));
    PerfBudgetTracker::Snapshot snap = tracker.snapshot();
    CHECK(snap.slot_count == PerfBudgetTracker::max_slots);
    CHECK(snap.scopes[0].max_us == 10u);
    CHECK(snap.scopes[PerfBudgetTracker::max_slots - 1u].max_us ==
          10u + static_cast<std::uint32_t>(PerfBudgetTracker::max_slots - 1u));

    // Existing names still record after the table is full.
    CHECK(tracker.record("s0", 42));
    snap = tracker.snapshot();
    CHECK(snap.slot_count == PerfBudgetTracker::max_slots);
    CHECK(snap.scopes[0].sample_count == 2u);
    CHECK(snap.scopes[0].max_us == 42u);
    CHECK(snap.scopes[1].sample_count == 1u);

    PerfBudgetTracker clipped;
    const std::string stem(PerfBudgetTracker::name_capacity - 1, 'a');
    CHECK(clipped.record(stem + "X", 5));
    CHECK(clipped.record(stem + "Y", 9));
    snap = clipped.snapshot();
    CHECK(snap.slot_count == 1u);
    CHECK(snap.scopes[0].sample_count == 2u);
    CHECK(snap.scopes[0].max_us == 9u);
    CHECK(std::strlen(snap.scopes[0].name) == PerfBudgetTracker::name_capacity - 1u);
    return true;
}

bool test_reset()
{
    PerfBudgetTracker tracker;
    CHECK(tracker.record("script:perf", 8000));
    tracker.end_frame();
    tracker.reset();
    const PerfBudgetTracker::Snapshot snap = tracker.snapshot();
    CHECK(snap.slot_count == 0u);
    CHECK(snap.frames == 0u);
    CHECK(snap.frame_hitch_count == 0u);
    CHECK(snap.frame_severe_count == 0u);
    CHECK(snap.last_frame_us == 0u);
    CHECK(snap.last_hitch[0] == '\0');
    CHECK(snap.scopes[0].sample_count == 0u);

    CHECK(tracker.record("script:perf", 15));
    const PerfBudgetTracker::Snapshot again = tracker.snapshot();
    CHECK(again.slot_count == 1u);
    CHECK(again.scopes[0].avg_us == 15u);
    CHECK(again.scopes[0].sample_count == 1u);
    return true;
}

bool test_single_sample_percentile()
{
    PerfBudgetTracker tracker;
    CHECK(tracker.record("vise-vfs", 0));
    PerfBudgetTracker::Snapshot snap = tracker.snapshot();
    CHECK(snap.scopes[0].avg_us == 0u);
    CHECK(snap.scopes[0].p95_us == 0u);
    CHECK(snap.scopes[0].max_us == 0u);
    CHECK(snap.scopes[0].hitch_count == 0u);

    CHECK(tracker.record("vise-vfs", 7));
    snap = tracker.snapshot();
    // Values 0 and 7. ceil(0.95 * 2) = 2, so p95 is the larger sample.
    CHECK(snap.scopes[0].sample_count == 2u);
    CHECK(snap.scopes[0].p95_us == 7u);
    CHECK(snap.scopes[0].avg_us == 4u); // (7 + 1) / 2
    CHECK(snap.scopes[0].max_us == 7u);
    return true;
}

bool test_concurrent_record_and_snapshot()
{
    PerfBudgetTracker tracker;
    std::atomic<int> failures{0};
    constexpr int k_per_thread = 400;

    auto worker = [&](const char* name, std::uint32_t us) {
        for (int i = 0; i < k_per_thread; ++i) {
            if (!tracker.record(name, us))
                failures.fetch_add(1);
            if ((i % 40) == 0)
                (void)tracker.snapshot();
        }
    };

    std::thread a(worker, "vise-menu", 100u);
    std::thread b(worker, "vise-luau", 250u);
    std::thread c(worker, "script:worker", 50u);
    a.join();
    b.join();
    c.join();

    CHECK(failures.load() == 0);
    const PerfBudgetTracker::Snapshot snap = tracker.snapshot();
    CHECK(snap.slot_count == 3u);
    auto lookup = [&](const char* target) -> const PerfBudgetTracker::ScopeStats* {
        for (std::uint32_t i = 0; i < snap.slot_count; ++i) {
            if (std::strcmp(snap.scopes[i].name, target) == 0)
                return &snap.scopes[i];
        }
        return nullptr;
    };
    const auto* menu = lookup("vise-menu");
    const auto* luau = lookup("vise-luau");
    const auto* script = lookup("script:worker");
    CHECK(menu != nullptr);
    CHECK(luau != nullptr);
    CHECK(script != nullptr);
    CHECK(menu->sample_count == PerfBudgetTracker::window_size);
    CHECK(menu->max_us == 100u);
    CHECK(luau->sample_count == PerfBudgetTracker::window_size);
    CHECK(luau->avg_us == 250u);
    CHECK(script->sample_count == PerfBudgetTracker::window_size);
    CHECK(script->max_us == 50u);
    return true;
}

void spin_at_least(std::uint32_t us) noexcept
{
    const auto start = std::chrono::steady_clock::now();
    const auto goal = std::chrono::microseconds{us};
    while (std::chrono::steady_clock::now() - start < goal) {
    }
}

struct ScopeTick {
    std::uint32_t spin_us = 0;
    std::uint32_t calls = 0;
};

void VISE_CALL scope_tick(void* user, double) noexcept
{
    auto* tick = static_cast<ScopeTick*>(user);
    ++tick->calls;
    if (tick->spin_us > 0u)
        spin_at_least(tick->spin_us);
}

vise_status_t VISE_CALL scope_entry(const vise_host_api_v1* host, vise_plugin_info_v1* info,
                                    const char* name, std::size_t name_len, ScopeTick* tick) noexcept
{
    info->size = sizeof(*info);
    info->abi_major = VISE_ABI_MAJOR;
    info->abi_minor = VISE_ABI_MINOR;
    info->name = {name, name_len};
    info->version = {"1.0.0", 5};
    vise_handle_t handle{};
    return host->register_tick(host->ctx, scope_tick, tick, &handle);
}

ScopeTick g_fast{};
ScopeTick g_slow{};
ScopeTick g_idle{};

vise_status_t VISE_CALL entry_fast(const vise_host_api_v1* host, vise_plugin_info_v1* info) noexcept
{
    return scope_entry(host, info, "scope-fast", 10, &g_fast);
}

vise_status_t VISE_CALL entry_slow(const vise_host_api_v1* host, vise_plugin_info_v1* info) noexcept
{
    return scope_entry(host, info, "scope-slow", 10, &g_slow);
}

vise_status_t VISE_CALL entry_idle(const vise_host_api_v1* host, vise_plugin_info_v1* info) noexcept
{
    return scope_entry(host, info, "scope-idle", 10, &g_idle);
}

const vise::PerfBudgetTracker::ScopeStats* find_scope(const vise::PerfBudgetTracker::Snapshot& snap,
                                                      const char* name)
{
    for (std::uint32_t i = 0; i < snap.slot_count; ++i) {
        if (std::strcmp(snap.scopes[i].name, name) == 0)
            return &snap.scopes[i];
    }
    return nullptr;
}

bool test_dispatch_populates_perf_budget()
{
    g_fast = ScopeTick{300u, 0u};
    g_slow = ScopeTick{1500u, 0u};
    g_idle = ScopeTick{0u, 0u};

    vise::offline::Core core;
    vise::offline::Core::Plugin fast(core);
    vise::offline::Core::Plugin slow(core);
    vise::offline::Core::Plugin idle(core);
    CHECK(fast.start(entry_fast) == VISE_OK);
    CHECK(slow.start(entry_slow) == VISE_OK);
    CHECK(idle.start(entry_idle) == VISE_OK);

    constexpr int k_frames = 3;
    for (int i = 0; i < k_frames; ++i)
        CHECK(core.dispatch(0.016) == VISE_OK);

    CHECK(g_fast.calls == static_cast<std::uint32_t>(k_frames));
    CHECK(g_slow.calls == static_cast<std::uint32_t>(k_frames));
    CHECK(g_idle.calls == static_cast<std::uint32_t>(k_frames));

    const vise::PerfBudgetTracker::Snapshot snap = core.perf_budget();
    CHECK(snap.frames == static_cast<std::uint64_t>(k_frames));
    CHECK(snap.slot_count >= 2u);
    CHECK(snap.slot_count <= 3u);

    const auto* fast_scope = find_scope(snap, "scope-fast");
    const auto* slow_scope = find_scope(snap, "scope-slow");
    CHECK(fast_scope != nullptr);
    CHECK(slow_scope != nullptr);
    CHECK(fast_scope->sample_count == static_cast<std::uint32_t>(k_frames));
    CHECK(slow_scope->sample_count == static_cast<std::uint32_t>(k_frames));
    CHECK(fast_scope->max_us >= 250u);
    CHECK(slow_scope->max_us >= 1200u);
    CHECK(snap.last_frame_us >= 1700u);

    // A tick that returns without work is zero-cost and must not own a scope
    // when the clock did not move. If the clock ticked on some frames, its
    // sample count stays bounded by the number of dispatched frames.
    if (const auto* idle_scope = find_scope(snap, "scope-idle")) {
        CHECK(idle_scope->sample_count >= 1u);
        CHECK(idle_scope->sample_count <= static_cast<std::uint32_t>(k_frames));
    }

    idle.stop();
    slow.stop();
    fast.stop();
    return true;
}

} // namespace

int main()
{
    const struct {
        const char* name;
        bool (*fn)();
    } tests[] = {
        {"empty_name_rejected", test_empty_name_rejected},
        {"window_avg_p95_max", test_window_avg_p95_max},
        {"hitch_thresholds_are_strict", test_hitch_thresholds_are_strict},
        {"saturated_duration", test_saturated_duration},
        {"frame_hitch_diagnostic", test_frame_hitch_diagnostic},
        {"slot_saturation_and_truncation", test_slot_saturation_and_truncation},
        {"reset", test_reset},
        {"single_sample_percentile", test_single_sample_percentile},
        {"concurrent_record_and_snapshot", test_concurrent_record_and_snapshot},
        {"dispatch_populates_perf_budget", test_dispatch_populates_perf_budget},
    };

    int failed = 0;
    for (const auto& test : tests) {
        if (!test.fn()) {
            std::fprintf(stderr, "FAIL %s\n", test.name);
            ++failed;
        }
    }
    if (failed != 0) {
        std::fprintf(stderr, "%d perf_budget test(s) failed\n", failed);
        return 1;
    }
    std::printf("perf_budget_tests ok (%u)\n", static_cast<unsigned>(sizeof(tests) / sizeof(tests[0])));
    return 0;
}
