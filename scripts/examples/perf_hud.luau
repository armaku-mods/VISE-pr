--!strict
-- Compact frame budget HUD (`scripts/examples/perf_hud.luau`)
--
-- One corner readout: FPS, smoothed frame time, worst hitch, and the VISE
-- script-tick share of the chosen budget. Per-script rows stay collapsed
-- unless a script is warm, so the panel does not cover gameplay.
--
-- Controls:
--   F8  (or LB + VIEW) : Toggle the HUD
--   F10 (or LB + RB)   : Mods menu -> "Perf Profiler"
--
-- Needs `scripts/lib/ui_kit*.luau`. `vise.perf.stats()` supplies script ticks.

local UI = require("ui_kit")
local C = UI.look.colors

local COLOR_OK = C.text
local COLOR_WARN = { 255, 206, 86, 1 }
local COLOR_HOT = C.pink

local REFRESH_S = 0.25
local DEFAULT_MAX_ROWS = 2
local DEFAULT_BUDGET_MS = 4.0
local FRAME_HITCH_MS = 16.667

local visible = true
local max_rows = DEFAULT_MAX_ROWS
local budget_ms = DEFAULT_BUDGET_MS
local accum_s = REFRESH_S
local fps = 0.0
local frame_ms = 0.0
local worst_hitch_ms = 0.0

local function load_saved()
	if vise and vise.storage and vise.storage.get then
		local ok_v, v = pcall(vise.storage.get, "perf_hud_visible")
		if ok_v and type(v) == "boolean" then
			visible = v
		end
	end
end

local function save_visible()
	if vise and vise.storage and vise.storage.set then
		pcall(vise.storage.set, "perf_hud_visible", visible)
	end
end

local function color_for_ms(ms: number): { number }
	if ms >= budget_ms then
		return COLOR_HOT
	elseif ms >= budget_ms * 0.4 then
		return COLOR_WARN
	end
	return COLOR_OK
end

local function short_name(name: string): string
	local trimmed = name
	if string.sub(trimmed, -5) == ".luau" then
		trimmed = string.sub(trimmed, 1, -6)
	elseif string.sub(trimmed, -4) == ".lua" then
		trimmed = string.sub(trimmed, 1, -5)
	end
	if #trimmed > 14 then
		return string.sub(trimmed, 1, 13) .. "~"
	end
	return trimmed
end

local function format_ms(ms: number): string
	if ms >= 10.0 then
		return string.format("%.1f", ms)
	end
	return string.format("%.2f", ms)
end

local function note_frame(dt: number)
	if dt <= 0 or dt >= 1 then
		return
	end
	local ms = dt * 1000
	if frame_ms <= 0 then
		frame_ms = ms
		fps = 1 / dt
	else
		frame_ms = frame_ms * 0.8 + ms * 0.2
		fps = fps * 0.9 + (1 / dt) * 0.1
	end
	if ms > worst_hitch_ms then
		worst_hitch_ms = ms
	end
end

local function build_snapshot(): (string, { any }, number, string)
	local total_avg = 0.0
	local scripts: { any } = {}
	local perf_ok = vise and vise.perf and vise.perf.stats
	if perf_ok then
		local snap = vise.perf.stats()
		total_avg = snap.total_avg_ms or 0
		local script_peak = snap.total_max_ms or 0
		if script_peak > worst_hitch_ms then
			worst_hitch_ms = script_peak
		end
		scripts = snap.scripts or {}
	end

	local fps_text = if fps >= 10 then string.format("%.0f fps", fps) else string.format("%.1f fps", fps)
	local frame_color = if frame_ms >= FRAME_HITCH_MS then COLOR_HOT elseif frame_ms >= 8 then COLOR_WARN else COLOR_OK
	local hitch_color = if worst_hitch_ms >= FRAME_HITCH_MS then COLOR_HOT elseif worst_hitch_ms >= 8 then COLOR_WARN else COLOR_OK
	local lines: { any } = {
		{ "frame  " .. format_ms(frame_ms) .. " ms", frame_color },
		{ "hitch  " .. format_ms(worst_hitch_ms) .. " ms", hitch_color },
	}
	if not perf_ok then
		table.insert(lines, "vise.perf unavailable")
	end

	local script_color = color_for_ms(total_avg)
	table.insert(
		lines,
		{ "scripts  " .. format_ms(total_avg) .. " / " .. format_ms(budget_ms) .. " ms", script_color }
	)

	-- Extra rows only for scripts that are actually using the budget.
	local shown = 0
	local count = #scripts
	for i = 1, count do
		if shown >= max_rows then
			break
		end
		local s = scripts[i]
		local avg = s.avg_ms or 0
		if avg >= budget_ms * 0.4 then
			local row = short_name(tostring(s.name or "?")) .. "  " .. format_ms(avg) .. " ms"
			table.insert(lines, { row, color_for_ms(avg) })
			shown += 1
		end
	end

	local frac = math.clamp(total_avg / math.max(0.1, budget_ms), 0, 1)
	local pct = tostring(math.floor(frac * 100 + 0.5)) .. "%"
	return fps_text, lines, frac, pct
end

load_saved()

local panel = UI.panel({
	title = "Perf",
	value = "-- fps",
	anchor = "top_right",
	width = 280,
	lines = { "frame  --", "hitch  --", "scripts  --" },
	meter = { 0, "Script budget", "0%" },
})

if not visible then
	panel:hide()
end

local function set_hud_visible(on: boolean)
	visible = on
	if visible then
		panel:show()
		accum_s = REFRESH_S
	else
		panel:hide()
	end
	save_visible()
end

local function toggle_hud()
	set_hud_visible(not visible)
end

local settings_menu = UI.menu("Perf Profiler", {
	UI.toggle("Show Perf HUD", visible, function(on: boolean)
		set_hud_visible(on)
	end, { id = "show_hud" }),
	UI.action("Reset Peaks", function()
		worst_hitch_ms = 0
		if vise and vise.perf and vise.perf.reset then
			vise.perf.reset()
		end
		accum_s = REFRESH_S
		UI.notify("Profiler peaks reset.")
	end),
	UI.slider("Warm Script Rows", { min = 0, max = 4, step = 1, value = max_rows }, function(v: number)
		max_rows = math.floor(v + 0.5)
		accum_s = REFRESH_S
	end),
	UI.choice("Script Budget", { "2.0 ms", "4.0 ms", "8.0 ms" }, 2, function(_label: string, idx: number)
		local targets = { 2.0, 4.0, 8.0 }
		budget_ms = targets[idx] or DEFAULT_BUDGET_MS
		accum_s = REFRESH_S
	end),
	UI.action("Close", function(m: any)
		m:close()
	end),
}, { footer = "F8 toggles HUD" })

UI.open_with(toggle_hud, { key = "F8", pad = { "LB", "VIEW" } })
UI.register("Perf Profiler", settings_menu, {
	desc = "FPS, frame time, worst hitch, and script-tick budget. F8 toggles the HUD.",
})

local function refresh_hud()
	if not visible then
		return
	end
	local value, lines, frac, pct = build_snapshot()
	panel:set({
		value = value,
		lines = lines,
		accent = if frac >= 1 then COLOR_HOT elseif frac >= 0.4 then COLOR_WARN else C.pink,
		meter = { frac, "Scripts", pct },
	})
end

vise.on_tick(function(dt: number)
	note_frame(dt)
	if visible then
		accum_s += dt
		if accum_s >= REFRESH_S then
			accum_s = 0
			refresh_hud()
		end
	end
	UI.tick(dt)
end)

if type(vise.on_unload) == "function" then
	pcall(vise.on_unload, function()
		panel:remove()
	end)
end
