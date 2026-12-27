-- The Cooldown Manager check (2.3.0): in combat the game hides buffs and debuffs from addons, and
-- Proc This! follows them through Blizzard's Cooldown Manager. At login (out of combat), when the
-- Cooldown Manager is off or a rule's buff or debuff isn't tracked there, a window (the settings'
-- design) says what to do; nothing when all is set. "Don't show this again": a chat line instead.
-- The same reads as the rule editor's green / red dot (State.Tracked).
local _, ns = ...
local C = {}
ns.Check = C
local UI = ns.UI

function C.CDMOn() return (GetCVarBool and GetCVarBool("cooldownViewerEnabled")) and true or false end

-- the buffs and debuffs your enabled rules watch that the Cooldown Manager doesn't track:
-- { { aura, spell } } (each aura once). Rows that need no Cooldown Manager (instant cast, health,
-- mana, power, other rules) and target auras that aren't yours (it can't track those) are left out.
local NEEDS = { buff = true, debuff = true }
function C.Untracked()
  local out, seen = {}, {}
  for _, r in ipairs(ns.db and ns.WatchedRules() or {}) do  -- (2.10.0: and the rotation's steps)
    if r.enabled then
      for _, a in ipairs(r.auras or {}) do
        local theirs = a.unit == "target" and a.mine == false
        if NEEDS[a.kind] and not theirs then
          local an = ns.AuraName(r, a)
          if an and an ~= "" and not seen[an] and not ns.State.Tracked(an) then
            seen[an] = true
            out[#out + 1] = { aura = an, spell = ns.RuleSpellName(r) }
          end
        end
      end
    end
  end
  return out
end

-- what's wrong: { on, untracked }, or nil when all is set
function C.Problems()
  local on, untracked = C.CDMOn(), C.Untracked()
  if on and #untracked == 0 then return nil end
  return { on = on, untracked = untracked }
end

local RED, GREEN, GREY = "|cffff6060", "|cff60ff60", "|cffaaaaaa"
local function List(untracked, max)
  local names = {}
  for i, u in ipairs(untracked) do
    if i > max then names[#names + 1] = format("and %d more", #untracked - max); break end
    names[#names + 1] = u.aura
  end
  return table.concat(names, ", ")
end

function C.Text(p)
  local out = { "In combat the game hides buffs and debuffs from addons. Proc This! follows them through Blizzard's Cooldown Manager, "
    .. "so a rule only glows in combat when what it watches is tracked there." }
  if not p then
    out[#out + 1] = GREEN .. "All set:|r the Cooldown Manager is on and tracks everything your rules watch."
  else
    if not p.on then
      out[#out + 1] = RED .. "The Cooldown Manager is off.|r Turn it on in Options > Gameplay Enhancements."
    end
    if #p.untracked > 0 then
      out[#out + 1] = RED .. (p.on and "Not tracked:|r " or "Then track:|r ") .. List(p.untracked, 8)
        .. ". Add them to the Cooldown Manager's Tracked Buffs or Tracked Bars."
    elseif not p.on then
      out[#out + 1] = "Then add the buffs and debuffs your rules watch to its Tracked Buffs or Tracked Bars."
    end
  end
  out[#out + 1] = GREY .. "In the rule editor a green dot next to a condition means it's tracked, red that it isn't. "
    .. "Auras other players put on your target can only be checked out of combat.|r"
  return table.concat(out, "\n\n")
end

function C.ChatText(p)
  if not p then return nil end
  if not p.on then return "the Cooldown Manager is off: rules can't see buffs and debuffs in combat. Turn it on in Options > Gameplay Enhancements (/pt check)." end
  return format("not tracked in the Cooldown Manager, so their rules can't glow in combat: %s (/pt check).", List(p.untracked, 5))
end

local win
local function Build()
  win = UI.Popup("ProcThisCheck", 480, 300, "Proc This!")
  win.head = UI.Font(win, "GameFontNormalLarge", "")
  win.head:SetPoint("TOPLEFT", 24, -34)
  win.body = UI.Font(win, "GameFontHighlight", "")
  win.body:SetPoint("TOPLEFT", win.head, "BOTTOMLEFT", 0, -12)
  win.body:SetWidth(432); win.body:SetJustifyV("TOP"); win.body:SetSpacing(3)
  win.check = UI.Check(win, { function() return ns.db.cdmCheck.chat end, function(v) ns.db.cdmCheck.chat = v end })
  win.check:SetPoint("BOTTOMLEFT", 18, 44)
  local label = UI.Font(win, "GameFontHighlightSmall", "Don't show this again")
  label:SetPoint("LEFT", win.check, "RIGHT", 2, 0)
  local ok = UI.Button(win, "Got it", 96, function() win:Hide() end)
  ok:SetPoint("BOTTOMRIGHT", -18, 18)
  local open = UI.Button(win, "Open Proc This!", 130, function()
    win:Hide()
    local w = ns.OpenOptions()
    if w and not w:IsShown() then ns.OpenOptions() end
  end)
  open:SetPoint("RIGHT", ok, "LEFT", -8, 0)
end

-- the window with what's wrong (or that all is set)
function C.Open()
  if not win then Build() end
  local p = C.Problems()
  win.head:SetText(p and "Set up the Cooldown Manager" or "The Cooldown Manager")
  win.body:SetText(C.Text(p))
  win:SetHeight(math.max(240, 34 + 30 + (win.body:GetStringHeight() or 140) + 100))
  win.check.Refresh()
  win:Show()
  return win
end

-- at login: the window, or the chat line, when something's wrong. Returns "window", "chat" or nil.
function C.Run()
  local p = C.Problems()
  if not p then return nil end
  if ns.db.cdmCheck.chat then ns.Print(C.ChatText(p)); return "chat" end
  C.Open()
  return "window"
end

-- after login, once the Cooldown Manager has filled in, out of combat
function C.Start()
  local tries = 0
  local function try()
    tries = tries + 1
    if InCombatLockdown and InCombatLockdown() then
      if tries < 12 then C_Timer.After(10, try) end
      return
    end
    C.Run()
  end
  C_Timer.After(10, try)
end
