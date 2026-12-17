--!strict
-- VISE AnimGraph (`scripts/lib/anim_graph.luau`)
--
-- Clean-room MIT clip state machine for GTA VI 1.0.2.1 (VISE C ABI 1.1), in the
-- style of a Unity Animator Controller / Godot AnimationNodeStateMachine:
--   * Declarative params (number, boolean, trigger), states, transitions, and layers
--   * One transition per layer per tick, chosen in a fixed order
--   * Normalized clip time, exit-time windows, and timed clip events
--   * `vise.anim.play` / `stop` / `is_playing`, released on stop, destroy, and unload
--
-- Transition order (baked at build, first match wins):
--   1. Higher `priority` (default 0)
--   2. A specific `from` before a wildcard `"*"`
--   3. Declaration order
-- A transition whose `to` is the state already playing is ignored.
-- `when` is a condition table, an array of condition tables (AND), or a predicate.
-- `has_exit_time` is AND with `when`. `exit_time` defaults to 1. On a loop the
-- window stays open until the clip wraps; a tick that passes the threshold counts.
--
-- Clip events fire when time crosses `t` in (previous, landed]. `t == 0` fires on
-- enter and on each loop wrap. Callbacks are `pcall`d. One failure does not skip
-- later events or the transition.
--
-- `dt` that is not a positive finite number does not advance time. `dt` is capped
-- at 1 second, and at most 8 loop wraps are simulated per tick.
--
-- Threading: call `:start`, `:tick`, `:stop`, and `:destroy` from `vise.on_tick`
-- when a ped is bound. Param setters and `:state` are safe from a HUD callback.
--
-- `AnimGraph.hooks.play` / `stop` / `is_playing`, when any of them is set, replace
-- `vise.anim` for that call so offline tests stay deterministic.

local AnimGraph = {}

local ZERO_HANDLE = string.rep("\0", 16)
local MAX_DT = 1
local MAX_WRAPS = 8
local MAX_RATE = 8

export type ParamKind = "number" | "boolean" | "trigger"

export type ParamDef = {
    type: ParamKind?,
    default: (number | boolean)?,
}

export type ClipEventInfo = {
    name: string,
    t: number,
    state: string,
    layer: string,
}

export type ClipEventDef = {
    t: number?,
    name: string?,
    fn: ((graph: any, info: ClipEventInfo) -> ())?,
}

export type StateDef = {
    dict: (string | number)?,
    clip: (string | number)?,
    loop: boolean?,
    rate: number?,
    duration: number?,
    blend_in: number?,
    blend_out: number?,
    upper_body: boolean?,
    secondary: boolean?,
    on_enter: ((graph: any, state: string) -> ())?,
    on_exit: ((graph: any, state: string) -> ())?,
    events: { ClipEventDef }?,
}

export type CondDef = {
    param: string,
    op: string?,
    value: (number | boolean)?,
}

export type TransitionDef = {
    from: string,
    to: string,
    when: ({ CondDef } | (graph: any) -> boolean)?,
    priority: number?,
    has_exit_time: boolean?,
    exit_time: number?,
}

export type LayerDef = {
    name: string?,
    default: string?,
    entry: string?,
    upper_body: boolean?,
    states: { [string]: StateDef }?,
    transitions: { TransitionDef }?,
}

export type GraphDef = {
    name: string?,
    params: { [string]: (ParamDef | ParamKind) }?,
    states: { [string]: StateDef }?,
    transitions: { TransitionDef }?,
    layers: { LayerDef }?,
    default: string?,
    entry: string?,
    on_event: ((graph: any, info: ClipEventInfo) -> ())?,
    on_error: ((where: string, err: string) -> ())?,
    auto_cleanup_on_unload: boolean?,
}

type CondRec = {
    param: string,
    op: string,
    has_value: boolean,
    value: any,
}

type EventRec = {
    t: number,
    name: string,
    fn: ((any, any) -> ())?,
    index: number,
}

type StateRec = {
    name: string,
    dict: any,
    clip: any,
    loop: boolean,
    rate: number,
    duration: number,
    blend_in: number,
    blend_out: number,
    upper_body: boolean,
    secondary: boolean,
    on_enter: ((any, string) -> ())?,
    on_exit: ((any, string) -> ())?,
    events: { EventRec },
}

type TransRec = {
    from: string,
    to: string,
    wild: boolean,
    priority: number,
    index: number,
    has_exit_time: boolean,
    exit_time: number,
    unconditional: boolean,
    when_fn: ((any) -> any)?,
    conds: { CondRec },
    broken: boolean,
}

type LayerRec = {
    name: string,
    upper_body: boolean,
    default_state: string,
    states: { [string]: StateRec },
    transitions: { TransRec },
    current: string?,
    phase: number,
    prev_phase: number,
    applied: number,
    fired: { [number]: boolean },
    active_dict: any,
    active_clip: any,
    active_blend_out: number,
    play_status: string?,
}

type ParamRec = {
    kind: ParamKind,
    number_value: number,
    bool_value: boolean,
    trigger_value: boolean,
}

-- Optional test/host hooks. Any set hook replaces vise.anim for every graph.
AnimGraph.hooks = {
    play = nil :: ((entity: any, dict: any, clip: any, opts: any) -> any)?,
    stop = nil :: ((entity: any, dict: any?, clip: any?, blend_out: number?) -> any)?,
    is_playing = nil :: ((entity: any, dict: any, clip: any) -> any)?,
}

local live: { any } = {}
local unload_registered = false

local function is_finite(v: any): boolean
    return type(v) == "number" and v == v and v ~= math.huge and v ~= -math.huge
end

local function clamp(v: number, lo: number, hi: number): number
    if v < lo then
        return lo
    end
    if v > hi then
        return hi
    end
    return v
end

local function safe_log(msg: string)
    if type(vise) == "table" and type(vise.log) == "function" then
        pcall(vise.log, msg)
    end
end

local function copy_list(src: { any }): { any }
    local out = {}
    for i, v in ipairs(src) do
        out[i] = v
    end
    return out
end

local function lex_first(map: { [string]: any }): string?
    local best: string? = nil
    for name in pairs(map) do
        if best == nil or name < (best :: string) then
            best = name
        end
    end
    return best
end

local function asset_id(v: any): any
    if type(v) == "string" and #v > 0 then
        return v
    end
    if type(v) == "number" and is_finite(v) then
        return v
    end
    return nil
end

local function normalize_ped(ped: any): (any, boolean)
    if ped == nil then
        return nil, false
    end
    if type(ped) == "number" then
        if is_finite(ped) and ped ~= 0 then
            return ped, false
        end
        return nil, true
    end
    if type(ped) == "string" then
        if #ped == 0 or ped == ZERO_HANDLE then
            return nil, true
        end
        return ped, false
    end
    return nil, true
end

local function hooks_active(): boolean
    local h = AnimGraph.hooks
    return h.play ~= nil or h.stop ~= nil or h.is_playing ~= nil
end

local function anim_root(): any
    if type(vise) == "table" and type(vise.anim) == "table" then
        return vise.anim
    end
    return nil
end

local function anim_play(entity: any, dict: any, clip: any, opts: any): (any, any)
    if hooks_active() then
        local hook = AnimGraph.hooks.play
        if hook == nil then
            return nil, nil
        end
        local ok, result = pcall(hook, entity, dict, clip, opts)
        if not ok then
            return nil, result
        end
        return result, nil
    end
    local api = anim_root()
    if api == nil or type(api.play) ~= "function" then
        return { status = "unavailable" }, nil
    end
    local ok, result = pcall(api.play, entity, dict, clip, opts)
    if not ok then
        return nil, result
    end
    return result, nil
end

local function anim_stop(entity: any, dict: any?, clip: any?, blend_out: number?): any
    if hooks_active() then
        local hook = AnimGraph.hooks.stop
        if hook == nil then
            return nil
        end
        local ok, err = pcall(hook, entity, dict, clip, blend_out)
        if not ok then
            return err
        end
        return nil
    end
    local api = anim_root()
    if api == nil or type(api.stop) ~= "function" then
        return nil
    end
    local ok, err = pcall(api.stop, entity, dict, clip, blend_out)
    if not ok then
        return err
    end
    return nil
end

local function anim_is_playing(entity: any, dict: any, clip: any): boolean?
    if hooks_active() then
        local hook = AnimGraph.hooks.is_playing
        if hook == nil then
            return nil
        end
        local ok, result = pcall(hook, entity, dict, clip)
        if ok and type(result) == "boolean" then
            return result
        end
        return nil
    end
    local api = anim_root()
    if api == nil or type(api.is_playing) ~= "function" then
        return nil
    end
    local ok, result = pcall(api.is_playing, entity, dict, clip)
    if ok and type(result) == "boolean" then
        return result
    end
    return nil
end

local function status_of(result: any): string?
    if type(result) == "table" and type((result :: any).status) == "string" then
        return (result :: any).status
    end
    return nil
end

local function compile_param(name: string, raw: any, warnings: { string }): ParamRec?
    local kind: any = raw
    local default_value: any = nil
    if type(raw) == "table" then
        kind = raw.type
        default_value = raw.default
    end
    if kind ~= "number" and kind ~= "boolean" and kind ~= "trigger" then
        table.insert(warnings, "param '" .. name .. "' has unknown type")
        return nil
    end
    local rec: ParamRec = {
        kind = kind,
        number_value = 0,
        bool_value = false,
        trigger_value = false,
    }
    if kind == "number" then
        if default_value ~= nil then
            if is_finite(default_value) then
                rec.number_value = default_value
            else
                table.insert(warnings, "param '" .. name .. "' default is not a finite number")
            end
        end
    elseif kind == "boolean" then
        if default_value ~= nil then
            if type(default_value) == "boolean" then
                rec.bool_value = default_value
            else
                table.insert(warnings, "param '" .. name .. "' default is not a boolean")
            end
        end
    elseif default_value ~= nil then
        table.insert(warnings, "param '" .. name .. "' is a trigger and ignores default")
    end
    return rec
end

local function compile_events(raw: any, warnings: { string }, state_name: string): { EventRec }
    local events: { EventRec } = {}
    if raw == nil then
        return events
    end
    if type(raw) ~= "table" then
        table.insert(warnings, "state '" .. state_name .. "' events must be a list")
        return events
    end
    for index, item in ipairs(raw) do
        if type(item) ~= "table" or not is_finite(item.t) then
            table.insert(warnings, "state '" .. state_name .. "' skipped event " .. tostring(index))
        else
            local fn = item.fn
            if fn ~= nil and type(fn) ~= "function" then
                table.insert(warnings, "state '" .. state_name .. "' event callback is not a function")
                fn = nil
            end
            table.insert(events, {
                t = clamp(item.t, 0, 1),
                name = if type(item.name) == "string" then item.name else "",
                fn = fn,
                index = index,
            })
        end
    end
    table.sort(events, function(a: EventRec, b: EventRec): boolean
        if a.t ~= b.t then
            return a.t < b.t
        end
        return a.index < b.index
    end)
    return events
end

local function compile_state(name: string, raw: any, warnings: { string }): StateRec?
    if type(raw) ~= "table" then
        table.insert(warnings, "state '" .. name .. "' is not a table")
        return nil
    end
    local rate = 1
    if raw.rate ~= nil then
        if is_finite(raw.rate) then
            local clamped = clamp(raw.rate, 0, MAX_RATE)
            if clamped ~= raw.rate then
                table.insert(warnings, "state '" .. name .. "' rate clamped to [0, 8]")
            end
            rate = clamped
        else
            table.insert(warnings, "state '" .. name .. "' rate is not finite")
        end
    end
    local duration = 1
    if raw.duration ~= nil then
        if is_finite(raw.duration) and raw.duration > 0 then
            duration = raw.duration
        else
            table.insert(warnings, "state '" .. name .. "' duration must be > 0")
        end
    end
    local function blend_of(field: string, fallback: number): number
        local v = raw[field]
        if v == nil then
            return fallback
        end
        if is_finite(v) then
            return v
        end
        table.insert(warnings, "state '" .. name .. "' " .. field .. " is not finite")
        return fallback
    end
    local function callback(field: string): any
        local fn = raw[field]
        if fn == nil then
            return nil
        end
        if type(fn) == "function" then
            return fn
        end
        table.insert(warnings, "state '" .. name .. "' " .. field .. " is not a function")
        return nil
    end
    return {
        name = name,
        dict = asset_id(raw.dict),
        clip = asset_id(raw.clip),
        loop = raw.loop == true,
        rate = rate,
        duration = duration,
        blend_in = blend_of("blend_in", 4),
        blend_out = blend_of("blend_out", 4),
        upper_body = raw.upper_body == true,
        secondary = raw.secondary == true,
        on_enter = callback("on_enter"),
        on_exit = callback("on_exit"),
        events = compile_events(raw.events, warnings, name),
    }
end

local function compile_states(raw: any, warnings: { string }): { [string]: StateRec }
    local states: { [string]: StateRec } = {}
    if raw == nil then
        return states
    end
    if type(raw) ~= "table" then
        table.insert(warnings, "states must be a dictionary")
        return states
    end
    for name, def in pairs(raw) do
        if type(name) ~= "string" or #name == 0 then
            table.insert(warnings, "ignored a state with a non-string name")
        else
            local rec = compile_state(name, def, warnings)
            if rec ~= nil then
                states[name] = rec
            end
        end
    end
    return states
end

local function compile_cond(raw: any): CondRec?
    if type(raw) ~= "table" or type(raw.param) ~= "string" or #raw.param == 0 then
        return nil
    end
    local has_value = raw.value ~= nil
    local op = raw.op
    if type(op) ~= "string" or op == "" then
        op = if has_value then "==" else ""
    end
    return {
        param = raw.param,
        op = op,
        has_value = has_value,
        value = raw.value,
    }
end

-- unconditional, conds, predicate, broken (broken never matches)
local function compile_when(raw: any): (boolean, { CondRec }, ((any) -> any)?, boolean)
    if raw == nil then
        return true, {}, nil, false
    end
    if type(raw) == "function" then
        return false, {}, raw, false
    end
    if type(raw) ~= "table" then
        return false, {}, nil, true
    end
    if type(raw.param) == "string" then
        local cond = compile_cond(raw)
        if cond == nil then
            return false, {}, nil, true
        end
        return false, { cond }, nil, false
    end
    local conds: { CondRec } = {}
    local saw_item = false
    for _, item in ipairs(raw) do
        saw_item = true
        local cond = compile_cond(item)
        if cond ~= nil then
            table.insert(conds, cond)
        end
    end
    if not saw_item or #conds == 0 then
        return false, {}, nil, true
    end
    return false, conds, nil, false
end

local function compile_transitions(raw: any, states: { [string]: StateRec }, warnings: { string }): { TransRec }
    local list: { TransRec } = {}
    if raw == nil then
        return list
    end
    if type(raw) ~= "table" then
        table.insert(warnings, "transitions must be a list")
        return list
    end
    for index, item in ipairs(raw) do
        if type(item) ~= "table" then
            table.insert(warnings, "skipped transition " .. tostring(index))
        else
            local from = item.from
            local to = item.to
            local wild = from == "*"
            if type(from) ~= "string" or (not wild and states[from] == nil) then
                table.insert(warnings, "transition from unknown state '" .. tostring(from) .. "'")
            elseif type(to) ~= "string" or states[to] == nil then
                table.insert(warnings, "transition to unknown state '" .. tostring(to) .. "'")
            else
                local priority = 0
                if item.priority ~= nil then
                    if is_finite(item.priority) then
                        priority = item.priority
                    else
                        table.insert(warnings, "transition " .. tostring(index) .. " priority is not finite")
                    end
                end
                local has_exit = item.has_exit_time == true
                local exit_time = 1
                if has_exit then
                    if item.exit_time == nil then
                        exit_time = 1
                    elseif is_finite(item.exit_time) then
                        exit_time = clamp(item.exit_time, 0, 1)
                    else
                        table.insert(warnings, "transition " .. tostring(index) .. " exit_time is not finite")
                    end
                end
                local unconditional, conds, when_fn, broken = compile_when(item.when)
                if broken then
                    table.insert(warnings, "transition " .. tostring(index) .. " has an unreadable when")
                end
                table.insert(list, {
                    from = from,
                    to = to,
                    wild = wild,
                    priority = priority,
                    index = index,
                    has_exit_time = has_exit,
                    exit_time = exit_time,
                    unconditional = unconditional,
                    when_fn = when_fn,
                    conds = conds,
                    broken = broken,
                })
            end
        end
    end
    table.sort(list, function(a: TransRec, b: TransRec): boolean
        if a.priority ~= b.priority then
            return a.priority > b.priority
        end
        if a.wild ~= b.wild then
            return not a.wild
        end
        return a.index < b.index
    end)
    return list
end

local function compile_layer(
    name: string,
    upper: boolean,
    state_src: any,
    trans_src: any,
    default_name: any,
    warnings: { string }
): LayerRec?
    local states = compile_states(state_src, warnings)
    if next(states) == nil then
        return nil
    end
    local chosen: string? = nil
    if type(default_name) == "string" and states[default_name] ~= nil then
        chosen = default_name
    else
        if default_name ~= nil then
            table.insert(warnings, "layer '" .. name .. "' default '" .. tostring(default_name) .. "' is missing")
        end
        chosen = lex_first(states)
    end
    if chosen == nil then
        return nil
    end
    return {
        name = name,
        upper_body = upper,
        default_state = chosen,
        states = states,
        transitions = compile_transitions(trans_src, states, warnings),
        current = nil,
        phase = 0,
        prev_phase = 0,
        applied = 0,
        fired = {},
        active_dict = nil,
        active_clip = nil,
        active_blend_out = 4,
        play_status = nil,
    }
end

local function build_layers(def: any, warnings: { string }): { LayerRec }
    local layers: { LayerRec } = {}
    local seen: { [string]: boolean } = {}
    local function unique_name(base: string): string
        if not seen[base] then
            seen[base] = true
            return base
        end
        local n = 2
        local name = base .. "_" .. tostring(n)
        while seen[name] do
            n += 1
            name = base .. "_" .. tostring(n)
        end
        seen[name] = true
        table.insert(warnings, "duplicate layer name '" .. base .. "' renamed to '" .. name .. "'")
        return name
    end

    local authored = def.layers
    if type(authored) == "table" and #authored > 0 then
        for index, layer_def in ipairs(authored) do
            if type(layer_def) ~= "table" then
                table.insert(warnings, "skipped layer " .. tostring(index))
            else
                local inherited_states = layer_def.states
                if inherited_states == nil then
                    inherited_states = def.states
                end
                local inherited_trans = layer_def.transitions
                if inherited_trans == nil then
                    inherited_trans = def.transitions
                end
                local default_name = layer_def.default
                if default_name == nil then
                    default_name = layer_def.entry
                end
                if default_name == nil and layer_def.states == nil then
                    default_name = if def.default ~= nil then def.default else def.entry
                end
                local base_name = if type(layer_def.name) == "string" and #layer_def.name > 0
                    then layer_def.name
                    else "layer_" .. tostring(index)
                local rec = compile_layer(
                    unique_name(base_name),
                    layer_def.upper_body == true,
                    inherited_states,
                    inherited_trans,
                    default_name,
                    warnings
                )
                if rec ~= nil then
                    table.insert(layers, rec)
                end
            end
        end
        return layers
    end

    local rec = compile_layer(
        unique_name("base"),
        false,
        def.states,
        def.transitions,
        if def.default ~= nil then def.default else def.entry,
        warnings
    )
    if rec ~= nil then
        table.insert(layers, rec)
    end
    return layers
end

local function pick_base(layers: { LayerRec }): LayerRec?
    for _, layer in ipairs(layers) do
        if layer.name == "base" then
            return layer
        end
    end
    for _, layer in ipairs(layers) do
        if not layer.upper_body then
            return layer
        end
    end
    return layers[1]
end

local function remove_live(target: any)
    for i = #live, 1, -1 do
        if live[i] == target then
            table.remove(live, i)
        end
    end
end

local Graph = {}
Graph.__index = Graph

function Graph:_report(where: string, err: any)
    local msg = tostring(err)
    if self._on_error ~= nil then
        local ok, hook_err = pcall(self._on_error, where, msg)
        if not ok then
            safe_log(string.format("anim_graph[%s]: error handler failed: %s", self._name, tostring(hook_err)))
        end
    else
        safe_log(string.format("anim_graph[%s]: %s: %s", self._name, where, msg))
    end
end

function Graph:_invoke(where: string, fn: any, ...: any): boolean
    if fn == nil then
        return true
    end
    local ok, err = pcall(fn, ...)
    if not ok then
        self:_report(where, err)
        return false
    end
    return true
end

function Graph:_layer(name: string?): LayerRec?
    if name == nil then
        return self._base
    end
    if type(name) ~= "string" then
        return nil
    end
    for _, layer in ipairs(self._layers) do
        local rec: LayerRec = layer
        if rec.name == name then
            return rec
        end
    end
    return nil
end

function Graph:_emit(layer: LayerRec, state: StateRec, state_name: string, ev: EventRec)
    layer.fired[ev.index] = true
    local info: ClipEventInfo = {
        name = ev.name,
        t = ev.t,
        state = state_name,
        layer = layer.name,
    }
    if ev.fn ~= nil then
        self:_invoke(state_name .. ".event", ev.fn, self, info)
    end
    if self._on_event ~= nil then
        self:_invoke(state_name .. ".on_event", self._on_event, self, info)
    end
end

function Graph:_emit_range(layer: LayerRec, state: StateRec, state_name: string, lo: number, hi: number)
    for _, ev in ipairs(state.events) do
        if ev.t > lo and ev.t <= hi and layer.fired[ev.index] ~= true then
            self:_emit(layer, state, state_name, ev)
        end
    end
end

function Graph:_emit_zero(layer: LayerRec, state: StateRec, state_name: string)
    for _, ev in ipairs(state.events) do
        if ev.t <= 0 and layer.fired[ev.index] ~= true then
            self:_emit(layer, state, state_name, ev)
        end
    end
end

function Graph:_stop_layer_clip(layer: LayerRec, ped: any)
    if ped == nil or layer.active_dict == nil or layer.active_clip == nil then
        layer.active_dict = nil
        layer.active_clip = nil
        layer.play_status = nil
        return
    end
    local dict = layer.active_dict
    local clip = layer.active_clip
    local blend = layer.active_blend_out
    layer.active_dict = nil
    layer.active_clip = nil
    layer.play_status = nil
    local err = anim_stop(ped, dict, clip, blend)
    if err ~= nil then
        self:_report("stop", err)
    end
end

function Graph:_play(layer: LayerRec, state: StateRec)
    layer.active_dict = nil
    layer.active_clip = nil
    layer.play_status = nil
    layer.active_blend_out = state.blend_out
    if self._ped == nil or state.dict == nil or state.clip == nil then
        return
    end
    local upper = state.upper_body or layer.upper_body
    local secondary = layer.upper_body or state.secondary
    local opts = {
        loop = state.loop,
        rate = state.rate,
        blend_in = state.blend_in,
        blend_out = state.blend_out,
        upper_body = upper,
        secondary = secondary,
    }
    local result, err = anim_play(self._ped, state.dict, state.clip, opts)
    if err ~= nil then
        self:_report("play", err)
        return
    end
    layer.active_dict = state.dict
    layer.active_clip = state.clip
    layer.play_status = status_of(result)
end

function Graph:_enter(layer: LayerRec, name: string): boolean
    local state = layer.states[name]
    if state == nil then
        self:_report("enter", "unknown state '" .. name .. "'")
        return false
    end
    if layer.current == name then
        return true
    end
    local prev = layer.current
    if prev ~= nil then
        local prev_state = layer.states[prev]
        if prev_state ~= nil and prev_state.on_exit ~= nil then
            self:_invoke(prev .. ".on_exit", prev_state.on_exit, self, prev)
        end
        if not self._running or self._dead then
            return false
        end
        self:_stop_layer_clip(layer, self._ped)
    end
    layer.current = name
    layer.phase = 0
    layer.prev_phase = 0
    layer.applied = 0
    layer.fired = {}
    self:_play(layer, state)
    if state.on_enter ~= nil then
        self:_invoke(name .. ".on_enter", state.on_enter, self, name)
    end
    if not self._running or self._dead then
        return false
    end
    self:_emit_zero(layer, state, name)
    return self._running == true and not self._dead
end

function Graph:_advance(layer: LayerRec, state: StateRec, travel: number)
    local phase = layer.phase
    local applied = 0
    if travel > MAX_WRAPS then
        travel = MAX_WRAPS
    end
    if travel <= 0 or layer.current == nil then
        layer.applied = 0
        return
    end
    local state_name = layer.current :: string
    if not state.loop then
        local next_phase = phase + travel
        if next_phase > 1 then
            next_phase = 1
        end
        local used = next_phase - phase
        if used > 0 then
            self:_emit_range(layer, state, state_name, phase, next_phase)
        end
        if self._running and not self._dead then
            layer.phase = next_phase
            layer.applied = used
        end
        return
    end

    local wraps = 0
    while travel > 0 and wraps <= MAX_WRAPS and self._running and not self._dead do
        if phase >= 1 then
            phase = 0
            layer.fired = {}
            layer.phase = 0
            self:_emit_zero(layer, state, state_name)
            if not self._running or self._dead then
                break
            end
        end
        local room = 1 - phase
        if room < 0 then
            room = 0
        end
        if travel < room then
            local next_phase = phase + travel
            self:_emit_range(layer, state, state_name, phase, next_phase)
            applied += travel
            phase = next_phase
            travel = 0
        else
            if room > 0 then
                self:_emit_range(layer, state, state_name, phase, 1)
                applied += room
                travel -= room
            end
            phase = 0
            layer.fired = {}
            layer.phase = 0
            self:_emit_zero(layer, state, state_name)
            wraps += 1
            if wraps >= MAX_WRAPS and travel > 0 and self._running and not self._dead then
                local leftover = travel % 1
                if leftover > 0 then
                    self:_emit_range(layer, state, state_name, 0, leftover)
                end
                applied += travel
                phase = leftover
                travel = 0
            end
        end
    end
    if self._running and not self._dead then
        layer.phase = phase
        layer.applied = applied
    end
end

function Graph:_prepare_advance(layer: LayerRec, state: StateRec, dt: number)
    local prev = layer.phase
    layer.prev_phase = prev
    layer.applied = 0
    if layer.play_status == "queued" and self._ped ~= nil and layer.active_dict ~= nil and layer.active_clip ~= nil then
        if anim_is_playing(self._ped, layer.active_dict, layer.active_clip) == true then
            layer.play_status = "playing"
        end
    end
    local travel = 0
    if dt > 0 and state.duration > 0 then
        travel = dt * state.rate / state.duration
    end
    self:_advance(layer, state, travel)
    if not self._running or self._dead then
        return
    end
    layer.prev_phase = prev
    if not state.loop and layer.play_status == "playing" and layer.phase < 1 and self._ped ~= nil then
        if layer.active_dict ~= nil and layer.active_clip ~= nil then
            if anim_is_playing(self._ped, layer.active_dict, layer.active_clip) == false then
                local name = layer.current
                if name ~= nil then
                    self:_emit_range(layer, state, name, layer.phase, 1)
                end
                if self._running and not self._dead then
                    layer.phase = 1
                end
            end
        end
    end
end

local function exit_ready(layer: LayerRec, state: StateRec, exit_time: number): boolean
    if exit_time <= 0 then
        return true
    end
    local prev = layer.prev_phase
    local landed = layer.phase
    local applied = layer.applied
    if prev >= exit_time and prev < 1 then
        return true
    end
    if not state.loop then
        return landed >= exit_time
    end
    local needed = exit_time - prev
    if needed < 0 then
        needed = 0
    end
    if applied >= needed then
        return true
    end
    return landed >= exit_time
end

local function trigger_expects_set(cond: CondRec): boolean
    local op = cond.op
    if op == "not" then
        return false
    end
    if op == "~=" or op == "!=" then
        if cond.has_value and type(cond.value) == "boolean" then
            return cond.value == false
        end
        return false
    end
    if cond.has_value and type(cond.value) == "boolean" then
        return cond.value == true
    end
    return true
end

local function compare_num(op: string, left: number, right: number): boolean
    if op == "==" then
        return left == right
    end
    if op == "~=" or op == "!=" then
        return left ~= right
    end
    if op == ">" then
        return left > right
    end
    if op == ">=" then
        return left >= right
    end
    if op == "<" then
        return left < right
    end
    if op == "<=" then
        return left <= right
    end
    return false
end

function Graph:_eval_cond(cond: CondRec): (boolean, string?)
    local param: ParamRec? = self._params[cond.param]
    if param == nil then
        return false, nil
    end
    if param.kind == "trigger" then
        local latched = param.trigger_value == true
        local expects = trigger_expects_set(cond)
        if latched ~= expects then
            return false, nil
        end
        if latched then
            return true, cond.param
        end
        return true, nil
    end
    if param.kind == "boolean" then
        if cond.op == "" then
            return param.bool_value == true, nil
        end
        if type(cond.value) ~= "boolean" then
            return false, nil
        end
        if cond.op == "==" then
            return param.bool_value == cond.value, nil
        end
        if cond.op == "~=" or cond.op == "!=" then
            return param.bool_value ~= cond.value, nil
        end
        return false, nil
    end
    if cond.op == "" then
        return param.number_value > 0, nil
    end
    if not cond.has_value or not is_finite(cond.value) then
        return false, nil
    end
    return compare_num(cond.op, param.number_value, cond.value), nil
end

function Graph:_match(layer: LayerRec, trans: TransRec): (boolean, { [string]: boolean }?)
    if trans.broken then
        return false, nil
    end
    local state_name = layer.current
    if state_name == nil or trans.to == state_name then
        return false, nil
    end
    if not trans.wild and trans.from ~= state_name then
        return false, nil
    end
    local state = layer.states[state_name]
    if trans.has_exit_time then
        if state == nil or not exit_ready(layer, state, trans.exit_time) then
            return false, nil
        end
    end
    if trans.unconditional then
        return true, {}
    end
    if trans.when_fn ~= nil then
        local previous = self._observe
        self._observe = {}
        local ok, result = pcall(trans.when_fn, self)
        local observed = self._observe
        self._observe = previous
        if not ok then
            self:_report(state_name .. ".when", result)
            return false, nil
        end
        if result ~= true then
            return false, nil
        end
        return true, observed
    end
    local consume: { [string]: boolean } = {}
    for _, cond in ipairs(trans.conds) do
        local passed, trig = self:_eval_cond(cond)
        if not passed then
            return false, nil
        end
        if trig ~= nil then
            consume[trig] = true
        end
    end
    return true, consume
end

function Graph:_clear_triggers(names: { [string]: boolean }?)
    if names == nil then
        return
    end
    for name in pairs(names) do
        local param: ParamRec? = self._params[name]
        if param ~= nil and param.kind == "trigger" then
            param.trigger_value = false
        end
    end
end

function Graph:_clear_all_triggers()
    for _, param in pairs(self._params) do
        local rec: ParamRec = param
        if rec.kind == "trigger" then
            rec.trigger_value = false
        end
    end
end

function Graph:_shutdown(allow_anims: boolean)
    if self._shutting then
        return
    end
    local busy = self._running == true or self._ped ~= nil
    if not busy then
        for _, layer in ipairs(self._layers) do
            local rec: LayerRec = layer
            if rec.current ~= nil or rec.active_dict ~= nil then
                busy = true
                break
            end
        end
    end
    if not busy then
        return
    end
    self._shutting = true
    local ped = self._ped
    local clips: { { dict: any, clip: any, blend: number } } = {}
    local exits: { { name: string, fn: any } } = {}
    for _, layer in ipairs(self._layers) do
        local rec: LayerRec = layer
        if rec.active_dict ~= nil and rec.active_clip ~= nil then
            table.insert(clips, {
                dict = rec.active_dict,
                clip = rec.active_clip,
                blend = rec.active_blend_out,
            })
        end
        rec.active_dict = nil
        rec.active_clip = nil
        rec.play_status = nil
        if rec.current ~= nil then
            local st = rec.states[rec.current]
            if st ~= nil and st.on_exit ~= nil then
                table.insert(exits, { name = rec.current, fn = st.on_exit })
            end
        end
        rec.current = nil
        rec.phase = 0
        rec.prev_phase = 0
        rec.applied = 0
        rec.fired = {}
    end
    self._running = false
    self._ped = nil
    for _, item in ipairs(exits) do
        self:_invoke(item.name .. ".on_exit", item.fn, self, item.name)
    end
    if allow_anims and ped ~= nil then
        for _, clip in ipairs(clips) do
            local err = anim_stop(ped, clip.dict, clip.clip, clip.blend)
            if err ~= nil then
                self:_report("stop", err)
            end
        end
        local err = anim_stop(ped, nil, nil, nil)
        if err ~= nil then
            self:_report("stop", err)
        end
    end
    self:_clear_all_triggers()
    self._shutting = false
end

function Graph:is_running(): boolean
    return self._running == true and self._dead ~= true
end

function Graph:state(layer_name: string?): string?
    if not self:is_running() then
        return nil
    end
    local layer = self:_layer(layer_name)
    if layer == nil then
        return nil
    end
    return layer.current
end

function Graph:phase(layer_name: string?): number?
    if not self:is_running() then
        return nil
    end
    local layer = self:_layer(layer_name)
    if layer == nil then
        return nil
    end
    return layer.phase
end

function Graph:get_float(key: string): number?
    if self._dead or type(key) ~= "string" then
        return nil
    end
    local param: ParamRec? = self._params[key]
    if param == nil or param.kind ~= "number" then
        return nil
    end
    return param.number_value
end

function Graph:get_bool(key: string): boolean?
    if self._dead or type(key) ~= "string" then
        return nil
    end
    local param: ParamRec? = self._params[key]
    if param == nil or param.kind ~= "boolean" then
        return nil
    end
    return param.bool_value
end

function Graph:is_triggered(key: string): boolean
    if self._dead or type(key) ~= "string" then
        return false
    end
    local param: ParamRec? = self._params[key]
    if param == nil or param.kind ~= "trigger" then
        return false
    end
    if param.trigger_value and self._observe ~= nil then
        self._observe[key] = true
    end
    return param.trigger_value == true
end

function Graph:set_float(key: string, value: number): boolean
    if self._dead or type(key) ~= "string" then
        return false
    end
    local param: ParamRec? = self._params[key]
    if param == nil or param.kind ~= "number" then
        self:_report("set_float", "not a number param '" .. tostring(key) .. "'")
        return false
    end
    if not is_finite(value) then
        self:_report("set_float", "non-finite value for '" .. key .. "'")
        return false
    end
    param.number_value = value
    return true
end

function Graph:set_bool(key: string, value: boolean): boolean
    if self._dead or type(key) ~= "string" then
        return false
    end
    local param: ParamRec? = self._params[key]
    if param == nil or param.kind ~= "boolean" then
        self:_report("set_bool", "not a boolean param '" .. tostring(key) .. "'")
        return false
    end
    if type(value) ~= "boolean" then
        self:_report("set_bool", "value for '" .. key .. "' is not a boolean")
        return false
    end
    param.bool_value = value
    return true
end

function Graph:trigger(key: string): boolean
    if self._dead or type(key) ~= "string" then
        return false
    end
    local param: ParamRec? = self._params[key]
    if param == nil or param.kind ~= "trigger" then
        self:_report("trigger", "not a trigger param '" .. tostring(key) .. "'")
        return false
    end
    param.trigger_value = true
    return true
end

function Graph:reset_trigger(key: string): boolean
    if self._dead or type(key) ~= "string" then
        return false
    end
    local param: ParamRec? = self._params[key]
    if param == nil or param.kind ~= "trigger" then
        self:_report("reset_trigger", "not a trigger param '" .. tostring(key) .. "'")
        return false
    end
    param.trigger_value = false
    return true
end

function Graph:set_ped(ped: any?): boolean
    if self._dead or not self._running then
        return false
    end
    local bound, bad = normalize_ped(ped)
    if bad then
        self:_report("set_ped", "ped handle is invalid")
        return false
    end
    if bound == self._ped then
        return true
    end
    local old = self._ped
    if old ~= nil then
        for _, layer in ipairs(self._layers) do
            self:_stop_layer_clip(layer, old)
        end
        local err = anim_stop(old, nil, nil, nil)
        if err ~= nil then
            self:_report("stop", err)
        end
    end
    self._ped = bound
    if bound ~= nil then
        for _, layer in ipairs(self._layers) do
            local rec: LayerRec = layer
            local name = rec.current
            if name ~= nil then
                local st = rec.states[name]
                if st ~= nil then
                    self:_play(rec, st)
                end
            end
        end
    end
    return true
end

function Graph:start(ped: any?): boolean
    if self._dead or self._shutting then
        return false
    end
    if self._base == nil then
        self:_report("start", "graph has no states")
        return false
    end
    local bound, bad = normalize_ped(ped)
    if bad then
        self:_report("start", "ped handle is invalid")
        return false
    end
    if self._running or self._ped ~= nil then
        self:_shutdown(true)
    end
    if self._dead then
        return false
    end
    self._ped = bound
    self._running = true
    self:_clear_all_triggers()
    self._in_start = true
    for _, layer in ipairs(self._layers) do
        if not self._running or self._dead then
            break
        end
        local rec: LayerRec = layer
        rec.current = nil
        rec.phase = 0
        rec.fired = {}
        self:_enter(rec, rec.default_state)
    end
    self._in_start = false
    return self._running == true and self._dead ~= true
end

function Graph:_tick_body(step: number)
    for _, layer in ipairs(self._layers) do
        if not self._running or self._dead then
            return
        end
        local rec: LayerRec = layer
        local name = rec.current
        if name ~= nil then
            local state = rec.states[name]
            if state ~= nil then
                self:_prepare_advance(rec, state, step)
            end
        end
    end
    if not self._running or self._dead then
        return
    end
    local chosen: { { layer: LayerRec, to: string, consume: { [string]: boolean } } } = {}
    for _, layer in ipairs(self._layers) do
        local rec: LayerRec = layer
        if rec.current ~= nil then
            for _, trans in ipairs(rec.transitions) do
                local ok, consume = self:_match(rec, trans)
                if ok and consume ~= nil then
                    table.insert(chosen, { layer = rec, to = trans.to, consume = consume })
                    break
                end
            end
        end
    end
    for _, pick in ipairs(chosen) do
        self:_clear_triggers(pick.consume)
    end
    for _, pick in ipairs(chosen) do
        if self._running and not self._dead and pick.layer.current ~= pick.to then
            self:_enter(pick.layer, pick.to)
        end
    end
end

function Graph:tick(dt: number?)
    if self._dead or not self._running or self._in_tick or self._in_start or self._shutting then
        return
    end
    local step = 0
    if is_finite(dt) and (dt :: number) > 0 then
        step = if (dt :: number) > MAX_DT then MAX_DT else (dt :: number)
    end
    self._in_tick = true
    local ok, err = pcall(function()
        self:_tick_body(step)
    end)
    self._in_tick = false
    if not ok then
        self:_report("tick", err)
    end
end

function Graph:stop()
    if self._dead then
        return
    end
    self:_shutdown(true)
end

function Graph:destroy()
    if self._dead then
        return
    end
    self:_shutdown(true)
    self._dead = true
    remove_live(self)
end

local function dispatch_unload(reason: any)
    local why = if type(reason) == "string" then reason else "unload"
    local allow = why ~= "shutdown"
    local snapshot = copy_list(live)
    for _, graph in ipairs(snapshot) do
        if graph._auto_cleanup == true and graph._dead ~= true then
            graph:_shutdown(allow)
            graph._dead = true
            remove_live(graph)
        end
    end
end

-- Runs the same cleanup `vise.on_unload` runs. `reason == "shutdown"` skips anim calls.
function AnimGraph._dispatch_unload(reason: any)
    dispatch_unload(reason)
end

function AnimGraph.live_count(): number
    return #live
end

local function ensure_unload()
    if unload_registered then
        return
    end
    if type(vise) ~= "table" or type(vise.on_unload) ~= "function" then
        return
    end
    local ok = pcall(vise.on_unload, function(reason: any)
        dispatch_unload(reason)
    end)
    if ok then
        unload_registered = true
    end
end

function AnimGraph.new(def: GraphDef?): any
    if type(def) ~= "table" then
        error("AnimGraph.new expects a definition table", 2)
    end
    local warnings: { string } = {}
    local params: { [string]: ParamRec } = {}
    if def.params ~= nil then
        if type(def.params) ~= "table" then
            table.insert(warnings, "params must be a dictionary")
        else
            for name, raw in pairs(def.params) do
                if type(name) ~= "string" or #name == 0 then
                    table.insert(warnings, "ignored a param with a non-string name")
                else
                    local rec = compile_param(name, raw, warnings)
                    if rec ~= nil then
                        params[name] = rec
                    end
                end
            end
        end
    end
    local layers = build_layers(def, warnings)
    local on_error = def.on_error
    if on_error ~= nil and type(on_error) ~= "function" then
        table.insert(warnings, "on_error is not a function")
        on_error = nil
    end
    local on_event = def.on_event
    if on_event ~= nil and type(on_event) ~= "function" then
        table.insert(warnings, "on_event is not a function")
        on_event = nil
    end
    local name = if type(def.name) == "string" and #def.name > 0 then def.name else "anim_graph"
    local self: any = setmetatable({
        name = name,
        _name = name,
        _params = params,
        _layers = layers,
        _base = pick_base(layers),
        _running = false,
        _dead = false,
        _shutting = false,
        _in_tick = false,
        _in_start = false,
        _ped = nil,
        _observe = nil,
        _on_error = on_error,
        _on_event = on_event,
        _auto_cleanup = def.auto_cleanup_on_unload ~= false,
    }, Graph)
    table.insert(live, self)
    if self._auto_cleanup then
        ensure_unload()
    end
    for _, msg in ipairs(warnings) do
        self:_report("build", msg)
    end
    return self
end

return AnimGraph
