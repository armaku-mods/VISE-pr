--!strict
local T = require("vise_test")
local AnimGraph = require("anim_graph")

local FAKE_PED = "0123456789abcdef"

T.test("anim_graph runs param/trigger transitions, priority, timed events, and destroy cleanup", function()
    local played: { string } = {}
    local stopped = 0
    local events_hit: { string } = {}
    local log_order: { string } = {}

    AnimGraph.hooks = {
        play = function(_ped: any, dict: any, clip: any, _opts: any)
            table.insert(played, tostring(dict) .. "/" .. tostring(clip))
            return true
        end,
        stop = function(_ped: any)
            stopped += 1
            return true
        end,
        is_playing = function()
            return true
        end,
    }

    local g = AnimGraph.new({
        name = "test_graph",
        params = {
            go = { type = "trigger" },
            alert = { type = "boolean", default = false },
            speed = { type = "number", default = 0 },
        },
        default = "idle",
        states = {
            idle = {
                dict = "smoke",
                clip = "static_pose",
                loop = true,
                duration = 1.0,
                on_enter = function()
                    table.insert(log_order, "enter:idle")
                end,
                on_exit = function()
                    table.insert(log_order, "exit:idle")
                end,
            },
            wave = {
                dict = "smoke",
                clip = "wave_test",
                loop = false,
                duration = 1.0,
                on_enter = function()
                    table.insert(log_order, "enter:wave")
                end,
                on_exit = function()
                    table.insert(log_order, "exit:wave")
                end,
                events = {
                    {
                        t = 0.5,
                        name = "mid",
                        fn = function(_graph: any, info: any)
                            table.insert(events_hit, info.name .. "@" .. info.state)
                        end,
                    },
                },
            },
            sprint = {
                dict = "smoke",
                clip = "sprint_clip",
                loop = true,
                duration = 1.0,
                on_enter = function()
                    table.insert(log_order, "enter:sprint")
                end,
            },
        },
        transitions = {
            {
                from = "idle",
                to = "wave",
                when = { { param = "go" } },
                priority = 5,
            },
            {
                from = "wave",
                to = "idle",
                has_exit_time = true,
                exit_time = 0.9,
            },
            {
                from = "*",
                to = "sprint",
                when = {
                    { param = "alert", op = "==", value = true },
                    { param = "speed", op = ">", value = 2.0 },
                },
                priority = 20,
            },
        },
    })

    T.expect(g:start(FAKE_PED)):to_equal(true)
    T.expect(g:state()):to_equal("idle")
    T.expect(#played):to_equal(1)

    -- Trigger moves idle -> wave and consumes trigger.
    g:trigger("go")
    g:tick(0.1)
    T.expect(g:state()):to_equal("wave")

    -- Advancing past t=0.5 fires timed event once.
    g:tick(0.5)
    T.expect(#events_hit):to_equal(1)
    T.expect(events_hit[1]):to_equal("mid@wave")

    -- Advancing past exit_time=0.9 returns wave -> idle.
    g:tick(0.45)
    T.expect(g:state()):to_equal("idle")

    -- Higher-priority wildcard transition activates sprint when both conditions match.
    g:set_bool("alert", true)
    g:set_float("speed", 3.5)
    g:tick(0.1)
    T.expect(g:state()):to_equal("sprint")

    -- Destroy stops playback and ignores later ticks.
    g:destroy()
    T.expect(stopped >= 1):to_equal(true)
    g:tick(0.5)
    T.expect(g:state()):to_equal(nil)

    AnimGraph.hooks = {}
end)
