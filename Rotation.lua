-- Rotations (2.10.0): a priority list of your spells, and the glow on the one to press next.
--
-- A rotation is a list of steps, top first. Each step is a spell (or item) with conditions, the
-- same as a rule's (every condition a rule has; by default the spell must be usable and off
-- cooldown). The step to press next is the first one whose conditions hold: it glows on your action
-- bars in the rotation's look, and nothing under it glows. When a step's conditions change (a proc,
-- a cooldown ending, your target), the glow moves.
--
-- Nothing is cast for you: you press the glowing button. (A one-button press that picks the spell
-- in combat isn't possible on Forever without going around the game's combat rules: what the game
-- lets a press check doesn't include cooldowns, power, auras or enemies.)
--
-- Hidden values (auras, power, health in combat) are decided by the game through gates, as for a
-- rule: step N glows when its own conditions hold AND none of the steps above it do, all as one
-- gate set (Result.lua). Some chains are too many hidden conditions at once: then the steps under
-- the one that can't be told don't glow, and the Rotations page says so.
--
-- Saved per character and talent spec, beside its rules: ns.char.rot[spec] = { list = { rotation,
-- ... }, active = id (the one on your bars; nil = none) }.
--   rotation: { id, name, steps = { step, ... }, guard (while you channel, only steps marked
--             "fine while channeling" glow), and its look: color, colorCustom, startStyle, motion,
--             scale, alpha, glowType (as a rule's) }
--   step:     a rule's fields (spell, rank, label, auras, groupModes, join, usable, ready, control,
--             combat, proc, melee, enabled) and channel (it may glow while you channel)
local _, ns = ...
local Rot = {}
ns.Rotation = Rot
local R = ns.Result

Rot.MAX_ROTATIONS, Rot.MAX_STEPS = 20, 20
ns.NEW_ROTATION = { name = "Rotation", steps = {}, guard = true,
  color = "cyan", colorCustom = { 1, 1, 1 }, startStyle = "glow", motion = "steady", scale = 1.4, alpha = 1, glowType = "blizzard" }
ns.NEW_STEP = { enabled = true, spell = "", auras = {}, melee = false, usable = true, ready = true, control = false,
  combat = false, proc = false, channel = false }
-- the look a step takes from its rotation
Rot.LOOK = { color = true, colorCustom = true, startStyle = true, motion = true, scale = true, alpha = true, glowType = true }

---------------------------------------------------------------------------
-- Storage
---------------------------------------------------------------------------
-- a talent spec's rotations (made when first asked for)
function Rot.Book(spec)
  local me = ns.char
  if not me then return { list = {} } end
  me.rot = type(me.rot) == "table" and me.rot or {}
  spec = (spec == 2) and 2 or 1
  local b = me.rot[spec]
  if type(b) ~= "table" then b = { list = {} }; me.rot[spec] = b end
  b.list = type(b.list) == "table" and b.list or {}
  return b
end
function Rot.List(spec) return Rot.Book(spec).list end
function Rot.ById(id, spec)
  for i, r in ipairs(Rot.List(spec)) do if r.id == id then return r, i end end
end
-- the rotation on your bars: the active talent spec's, if it has one picked
function Rot.Current()
  if not ns.char then return nil end
  local b = Rot.Book(ns.ActiveSpec())
  return b.active and Rot.ById(b.active, ns.ActiveSpec()) or nil
end
function Rot.SetActive(id, spec)
  local b = Rot.Book(spec)
  b.active = (id and Rot.ById(id, spec)) and id or nil
end

local function NewId()
  ProcThisDB.nextRotationId = (ProcThisDB.nextRotationId or 0) + 1
  return ProcThisDB.nextRotationId
end
-- old saved rotations brought up to date (and anything missing filled in)
function Rot.Fill(r)
  for k, v in pairs(ns.NEW_ROTATION) do if r[k] == nil then r[k] = ns.Copy(v) end end
  r.steps = type(r.steps) == "table" and r.steps or {}
  for _, s in ipairs(r.steps) do Rot.FillStep(s) end
  if not r.id then r.id = NewId() end
  return r
end
function Rot.FillStep(s)
  for k, v in pairs(ns.NEW_STEP) do if s[k] == nil then s[k] = ns.Copy(v) end end
  for _, a in ipairs(s.auras) do for k, v in pairs(ns.NEW_AURA) do if a[k] == nil then a[k] = ns.Copy(v) end end end
  ns.NormalizeGroups(s)
  return s
end
function Rot.NewStep(spell)
  local s = ns.Copy(ns.NEW_STEP)
  s.spell = spell or ""
  return s
end
-- a new rotation at the end of the spec's list (the first one becomes the active one); nil when full
function Rot.New(name, spec)
  local list = Rot.List(spec)
  if #list >= Rot.MAX_ROTATIONS then return nil end
  local r = Rot.Fill(ns.Copy(ns.NEW_ROTATION))
  r.name = Rot.FreeName(name or ns.NEW_ROTATION.name, spec)
  list[#list + 1] = r
  local b = Rot.Book(spec)
  if not b.active then b.active = r.id end
  return r
end
-- a name no other rotation of the spec has ("Fire", "Fire 2"...)
function Rot.FreeName(name, spec, except)
  name = strtrim(tostring(name or ""))
  if name == "" then name = ns.NEW_ROTATION.name end
  local function taken(n)
    for _, r in ipairs(Rot.List(spec)) do if r ~= except and r.name == n then return true end end
  end
  if not taken(name) then return name end
  local base = name:gsub("%s+%d+$", "")
  for k = 2, 99 do if not taken(base .. " " .. k) then return base .. " " .. k end end
  return name
end
function Rot.Duplicate(r, spec)
  local list = Rot.List(spec)
  if #list >= Rot.MAX_ROTATIONS then return nil end
  local c = ns.Copy(r)
  c.id = NewId()
  c.name = Rot.FreeName(r.name, spec)
  local _, i = Rot.ById(r.id, spec)
  table.insert(list, (i or #list) + 1, c)
  return c
end
function Rot.Remove(r, spec)
  local _, i = Rot.ById(r.id, spec)
  if not i then return end
  table.remove(Rot.List(spec), i)
  local b = Rot.Book(spec)
  if b.active == r.id then b.active = nil end
end
-- step i one place up (by = -1) or down (1); its new place
function Rot.MoveStep(r, i, by)
  local j = i + by
  if not r.steps[i] or not r.steps[j] then return i end
  r.steps[i], r.steps[j] = r.steps[j], r.steps[i]
  return j
end
-- rotations as copies with new ids (sharing: imported, or copied from another character)
function Rot.AddCopies(src, spec)
  local n = 0
  for _, x in ipairs(src or {}) do
    if #Rot.List(spec) >= Rot.MAX_ROTATIONS then break end
    local c = Rot.Fill(ns.Copy(x))
    c.id = NewId()
    c.name = Rot.FreeName(c.name, spec)
    table.insert(Rot.List(spec), c)
    n = n + 1
  end
  local b = Rot.Book(spec)
  if not b.active and b.list[1] then b.active = b.list[1].id end
  return n
end
-- saved rotations at start-up: complete and well formed
function Rot.Load()
  for _, c in pairs(ProcThisDB.chars or {}) do
    if type(c) == "table" and type(c.rot) == "table" then
      for spec = 1, 2 do
        local b = c.rot[spec]
        if type(b) == "table" and type(b.list) == "table" then
          local seen = {}
          for i = #b.list, 1, -1 do
            local r = b.list[i]
            if type(r) ~= "table" then table.remove(b.list, i)
            else
              Rot.Fill(r)
              -- (ids are unique: a duplicate gets a new one)
              if seen[r.id] then r.id = NewId() end
              seen[r.id] = true
            end
          end
          if b.active then
            local ok = false
            for _, r in ipairs(b.list) do if r.id == b.active then ok = true end end
            if not ok then b.active = nil end
          end
        end
      end
    end
  end
end

-- the next rotation of the active spec on your bars (a key binding: a single-target and an AoE one,
-- say); off -> the first, last -> off
function Rot.Next()
  local spec = ns.ActiveSpec()
  local b, list = Rot.Book(spec), Rot.List(spec)
  if #list == 0 then ns.Print("no rotations for these talents yet: /pt to make one."); return end
  local _, i = Rot.ById(b.active, spec)
  local nxt = list[(i or 0) + 1]
  b.active = nxt and nxt.id or nil
  ns.Print(nxt and ("rotation: |cffffd200" .. nxt.name .. "|r") or "rotation: off")
  if ns.Glow and ns.Glow.Soon then ns.Glow.Soon() end
  if ns.OnRotationsChanged then pcall(ns.OnRotationsChanged) end
end
-- the rotation on your bars, off and back on (the last one is remembered)
function Rot.Toggle()
  local spec = ns.ActiveSpec()
  local b = Rot.Book(spec)
  if b.active then b.last, b.active = b.active, nil
  else
    b.active = (b.last and Rot.ById(b.last, spec)) and b.last or (b.list[1] and b.list[1].id) or nil
  end
  local cur = Rot.Current()
  ns.Print(cur and ("rotation: |cffffd200" .. cur.name .. "|r") or "rotation: off")
  if ns.Glow and ns.Glow.Soon then ns.Glow.Soon() end
  if ns.OnRotationsChanged then pcall(ns.OnRotationsChanged) end
end
-- by name, for /pt rotation <name> (off: none)
function Rot.Use(name)
  local spec = ns.ActiveSpec()
  name = strtrim((name or ""):lower())
  if name == "off" or name == "none" then Rot.SetActive(nil, spec); ns.Print("rotation: off"); return true end
  for _, r in ipairs(Rot.List(spec)) do
    if r.name:lower() == name then Rot.SetActive(r.id, spec); ns.Print("rotation: |cffffd200" .. r.name .. "|r"); return true end
  end
  return false
end

---------------------------------------------------------------------------
-- Steps as rules: a step answers like a rule (Glow.Evaluate) and glows in its rotation's look
---------------------------------------------------------------------------
-- (one stand-in per step and rotation, kept while both exist: results are kept per stand-in for a pass)
local proxies = setmetatable({}, { __mode = "k" })
function Rot.Proxy(rot, step)
  local byRot = proxies[step]
  if not byRot then byRot = setmetatable({}, { __mode = "k" }); proxies[step] = byRot end
  local p = byRot[rot]
  if not p then
    p = setmetatable({}, { __index = function(_, k)
      if Rot.LOOK[k] then return rot[k] end
      return step[k]
    end })
    byRot[rot] = p
  end
  return p
end
-- the step open in the rule window: your bars follow it until it's applied or cancelled
-- ({ rot = rotation, orig = the step it's a copy of, or nil when it's new (last), step = the copy })
Rot.preview = nil
function Rot.Steps(rot)
  local p = Rot.preview
  if not (p and p.rot == rot) then return rot.steps end
  local out, placed = {}, false
  for i, s in ipairs(rot.steps) do
    if s == p.orig then out[i] = p.step; placed = true else out[i] = s end
  end
  if not placed then out[#out + 1] = p.step end
  return out
end
function Rot.StepName(step)
  if type(step.label) == "string" and strtrim(step.label) ~= "" then return strtrim(step.label) end
  local name = ns.RuleSpellName(step) or "(no spell)"
  if step.rank == "max" then return name .. " (Max rank)" end
  if step.rank then return format("%s (Rank %d)", name, step.rank) end
  return name
end

-- You're channeling (the events say so: their spell can be hidden, the start and stop can't)
Rot.channeling = false
function Rot.OnChannel(on) Rot.channeling = on and true or false end

---------------------------------------------------------------------------
-- The priority chain. Pure apart from `evaluate` (Glow.Evaluate; tests/run_tests.py).
-- Returns one entry per step: { index, step, rule (its stand-in), st, why, set (its own result),
-- eff, effWhy, effSet (whether it's the one to press next: its own result AND none above) }.
-- eff TRUE: it glows; GATED: it glows when the game says so; anything else: it doesn't.
---------------------------------------------------------------------------
local CHANNEL_WHY = "you're channeling (it would cut the channel short)"
function Rot.Chain(rot, evaluate, invert, channeling)
  local out = {}
  -- "nothing above holds", as a result: TRUE (no step above can), or a gate set
  local above = { R.TRUE }
  local cut -- why no step further down can be next
  for i, step in ipairs(Rot.Steps(rot)) do
    local p = Rot.Proxy(rot, step)
    local e = { index = i, step = step, rule = p }
    out[i] = e
    if cut then
      e.eff, e.effWhy = R.FALSE, cut
    elseif not step.enabled then
      e.st, e.why, e.eff, e.effWhy = R.FALSE, "off", R.FALSE, "off"
    else
      local st, why, set = evaluate(p)
      e.st, e.why, e.set = st, why, set
      if channeling and rot.guard and not step.channel and st ~= R.FALSE then
        e.eff, e.effWhy = R.FALSE, CHANNEL_WHY
      elseif st == R.FALSE then
        e.eff, e.effWhy = R.FALSE, why
      elseif st == R.UNKNOWN or st == R.ERROR then
        -- (it can't be told: taken as not holding, so the steps under it still can; the page says so)
        e.eff, e.effWhy = st, why
      else
        local est, ewhy, eset = R.All({ above, { st, why, set } })
        e.eff, e.effWhy, e.effSet = est, ewhy, eset
        if st == R.TRUE then
          cut = format("step %d (%s) comes first", i, Rot.StepName(step))
        else
          local nst, nwhy, nset = R.Not(st, why, set, invert, "it holds")
          local ast, awhy, aset = R.All({ above, { nst, nwhy, nset } })
          if ast == R.TRUE or ast == R.GATED then above = { ast, awhy, aset }
          elseif ast == R.FALSE then cut = format("step %d (%s) comes first", i, Rot.StepName(step))
          else cut = format("step %d (%s) hangs on too many hidden conditions to tell what comes after it", i, Rot.StepName(step)) end
        end
      end
    end
  end
  return out
end
-- the step that glows for sure (eff TRUE), or nil
function Rot.Winner(chain)
  for _, e in ipairs(chain or {}) do if e.eff == R.TRUE then return e end end
end

---------------------------------------------------------------------------
-- Debuffs of yours that steps watch (their casts, for the estimate in combat: State.OnCast)
---------------------------------------------------------------------------
function Rot.WatchedSteps()
  local r = Rot.Current()
  if not r then return {} end
  local out = {}
  for _, s in ipairs(Rot.Steps(r)) do out[#out + 1] = s end
  return out
end

---------------------------------------------------------------------------
-- Key bindings (Bindings.xml): Key Bindings > AddOns > Proc This!
---------------------------------------------------------------------------
BINDING_HEADER_PROCTHIS = "Proc This!"
BINDING_NAME_PROCTHIS_NEXT_ROTATION = "Next rotation"
BINDING_NAME_PROCTHIS_TOGGLE_ROTATION = "Rotation glow on / off"
function ProcThis_NextRotation() Rot.Next() end
function ProcThis_ToggleRotation() Rot.Toggle() end
