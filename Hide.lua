-- Hidden in the Cooldown Manager (2.5.0): buffs and debuffs you track there for your rules but
-- already see elsewhere (Flame Shock on the target frame and nameplates). Its icon or bar is made
-- invisible (no tooltip either); it stays tracked, so the Cooldown Manager keeps following it and
-- Proc This! still reads it in combat. Nothing of Blizzard's is changed or written to: the frame
-- is only faded, and its slot stays where it is (the Cooldown Manager keeps the slots of hidden
-- icons too), so put hidden ones last in its order and nothing shows a gap.
-- Saved: ns.db.cdmHidden[cooldownID] = its name (for the list when it isn't tracked right now).
--
-- Centred buff icons (2.5.0, ns.db.cdmCenter): the Tracked Buffs row grows from its middle, the
-- way Cooldown Manager Centered does it, written here from scratch. The Cooldown Manager keeps a
-- slot for every icon (shown or not); after it lays the row out, and whenever an icon shows or
-- hides, the icons showing (not the ones hidden above, so they leave no gap) are placed side by
-- side around the row's middle, with the Cooldown Manager's own spacing and direction. Only the
-- icons' places are set; nothing of Blizzard's is called. Turned off, Blizzard's own places come
-- back with its next layout (a /reload).
local _, ns = ...
local H = {}
ns.Hide = H
local UI = ns.UI

local VIEWERS = { "BuffIconCooldownViewer", "BuffBarCooldownViewer" }
local faded = setmetatable({}, { __mode = "k" }) -- item frames we faded (to bring back when shown again)
local hooked = {}

local function Try(fn, ...)
  local ok, e = pcall(fn, ...)
  if not ok and not H.warned then H.warned = true; ns.Print("hiding in the Cooldown Manager: " .. tostring(e)) end
end

local function Hidden(cid)
  local t = ns.db and ns.db.cdmHidden
  return t ~= nil and ns.Readable(cid) and type(cid) == "number" and t[cid] ~= nil
end
H.IsHidden = Hidden

local function ApplyItem(viewer, f)
  if Hidden(f.cooldownID) then
    f:SetAlpha(0)
    if f.SetMouseMotionEnabled then f:SetMouseMotionEnabled(false) end
    faded[f] = true
  elseif faded[f] then
    faded[f] = nil
    f:SetAlpha(1)
    local tips = viewer.tooltipsShown
    if f.SetMouseMotionEnabled then f:SetMouseMotionEnabled(not (ns.Readable(tips) and tips == false)) end
  end
end

local CENTER_VIEWER = "BuffIconCooldownViewer"
local itemHooked = setmetatable({}, { __mode = "k" })
local centering = false
local function Num(v) if ns.Readable(v) and type(v) == "number" then return v end end
local function Bool(v) if ns.Readable(v) and type(v) == "boolean" then return v end end

-- (2.7.2) FlareUI's Cooldown Manager packs the Tracked Buffs itself (its Growth, in the viewer's Edit Mode
-- dialog: From the Middle by default): two addons placing the same icons moved them back and forth.
-- Then Proc This! leaves the row to FlareUI. FlareUI packs every icon the Cooldown Manager shows,
-- so a buff hidden here (faded, still shown) gets a slot there: an empty gap when it comes up.
function H.FlarePacks()
  local F = _G.FlareUI
  local CM = type(F) == "table" and F.CooldownManager
  if not (type(CM) == "table" and type(CM.Enabled) == "function") then return false end
  local okE, on = pcall(CM.Enabled)
  if not (okE and on) then return false end
  local db = type(F.db) == "table" and type(F.db.profile) == "table" and F.db.profile.cooldownmanager
  local grow = type(db) == "table" and type(db.grow) == "table" and db.grow.buffs
  return grow ~= nil and grow ~= "blizzard"
end

-- (2.7.2) At login, with FlareUI's Cooldown Manager on, Proc This! sets its Tracked Buffs Growth to
-- Blizzard (Default), so Proc This! places that row and buffs hidden here leave no gap. From the
-- Middle (FlareUI's default) becomes Proc This!'s Center CDM Tracked Buffs, so the row stays centred.
-- Set back in Edit Mode, FlareUI's packing holds for the session (Proc This! stands aside).
function H.FlareDefault()
  if not H.FlarePacks() then return false end
  local F = _G.FlareUI
  local grow = F.db.profile.cooldownmanager.grow
  local was = grow.buffs
  grow.buffs = "blizzard"
  if (was == "CENTER" or was == "CENTER_UP") and ns.db then ns.db.cdmCenter = true end
  local CM = F.CooldownManager
  if type(CM.Refresh) == "function" then pcall(CM.Refresh, CM) end
  ns.Print("set FlareUI's Tracked Buffs Growth to Default, so Proc This! "
    .. ((ns.db and ns.db.cdmCenter) and "centres them" or "places them") .. " and hidden buffs leave no gap.")
  return true
end

-- (2.7.2) EllesmereUI's Cooldown Manager (its CDM Bars, on by default) takes the Cooldown Manager's
-- icons onto its own bars and sets their places and alpha itself each time it lays them out: moving
-- or fading them here fought it. Then Proc This! leaves them alone (EllesmereUI's bar settings say
-- how they grow and which show); its rules still read the Cooldown Manager as before.
local function EuiBars()
  local E = _G.EllesmereUI
  local lite = type(E) == "table" and type(E.Lite) == "table" and E.Lite.GetAddon
  if type(lite) ~= "function" then return end
  local ok, cdm = pcall(lite, "EllesmereUICooldownManager", true)
  local p = ok and type(cdm) == "table" and type(cdm.db) == "table" and cdm.db.profile
  return type(p) == "table" and type(p.cdmBars) == "table" and p.cdmBars or nil
end
function H.EuiOwns()
  local bars = EuiBars()
  return bars and bars.enabled == true or false
end

-- (2.7.2) With EllesmereUI's Cooldown Manager on, Proc This! asks once (account-wide, and again
-- when Center CDM Tracked Buffs is turned on) whether to turn it off, so Blizzard's Cooldown
-- Manager comes back and Proc This! centres its Tracked Buffs and hides buffs there. Nothing
-- changes unless the player says yes; then EllesmereUI's setting is turned off and the UI reloads
-- (EllesmereUI puts Blizzard's Cooldown Manager back itself when that setting is off).
function H.EuiTurnOff()
  local bars = EuiBars()
  if not (bars and bars.enabled) then return false end
  bars.enabled = false
  if ns.db then ns.db.cdmCenter = true end
  if type(ReloadUI) == "function" then ReloadUI() end
  return true
end

function H.EuiAsk(again)
  if not (ns.db and H.EuiOwns()) then return false end
  if ns.db.euiCdmAsked and not again then return false end
  if type(StaticPopupDialogs) ~= "table" or type(StaticPopup_Show) ~= "function" then return false end
  ns.db.euiCdmAsked = true
  StaticPopupDialogs.PROCTHIS_EUI_CDM = StaticPopupDialogs.PROCTHIS_EUI_CDM or {
    text = "Proc This!\n\nEllesmereUI's Cooldown Manager lays out your Tracked Buffs on its own bars, "
      .. "so Proc This! can't center them or hide buffs in them.\n\n"
      .. "Turn off EllesmereUI's Cooldown Manager? Its Cooldowns and Utility bars go too, Blizzard's "
      .. "Cooldown Manager comes back, and the UI reloads. You can turn it on again in EllesmereUI's settings.",
    button1 = "Turn Off and Reload", button2 = "Keep It",
    OnAccept = function() H.EuiTurnOff() end,
    timeout = 0, whileDead = true, hideOnEscape = true, preferredIndex = 3,
  }
  StaticPopup_Show("PROCTHIS_EUI_CDM")
  return true
end

local function EuiNote()
  if H.euiNoted or not H.EuiOwns() then return end
  local any = false
  for _ in pairs(ns.db and ns.db.cdmHidden or {}) do any = true; break end
  if not (any or (ns.db and ns.db.cdmCenter)) then return end
  H.euiNoted = true
  ns.Print("EllesmereUI's Cooldown Manager lays out the Tracked Buffs on its own bars: Proc This! leaves them to it"
    .. (any and " (buffs hidden in Proc This! aren't hidden there: hide them in EllesmereUI's Cooldown Manager settings)" or "")
    .. ". Your rules still see every tracked buff.")
end
H.EuiNote = EuiNote

-- once a session: FlareUI packs the row and buffs are hidden here, so they leave gaps there
local function FlareNote()
  EuiNote()
  if H.flareNoted or not H.FlarePacks() then return end
  local any = false
  for _ in pairs(ns.db and ns.db.cdmHidden or {}) do any = true; break end
  if not (any or (ns.db and ns.db.cdmCenter)) then return end
  H.flareNoted = true
  if any then
    ns.Print("FlareUI's Growth packs the Cooldown Manager's Tracked Buffs, and it leaves a slot for buffs hidden here: "
      .. "the icons move around an empty gap when one comes up. Proc This! sets Growth back to Default at your next login "
      .. "(or set it in Edit Mode now).")
  else
    ns.Print("FlareUI's Growth packs the Cooldown Manager's Tracked Buffs: Proc This!'s Center CDM Tracked Buffs leaves the row to it.")
  end
end
H.FlareNote = FlareNote

-- the icons showing, side by side around the row's middle (in the Cooldown Manager's order).
-- (2.7.2) Not an icon faded out (another addon's, or a frame reused before its fade comes off), and
-- nothing while FlareUI packs the row or EllesmereUI's bars hold the icons.
local function CenterIcons(viewer)
  if centering or not (ns.db and ns.db.cdmCenter) then return end
  if H.FlarePacks() or H.EuiOwns() then return end
  local pool = viewer and viewer.itemFramePool
  if not (pool and pool.EnumerateActive) then return end
  local box = viewer.GetItemContainerFrame and viewer:GetItemContainerFrame() or viewer
  local list = {}
  for f in pool:EnumerateActive() do
    local a = Num(f.GetAlpha and f:GetAlpha())
    if Num(f.layoutIndex) and f:IsShown() and not Hidden(f.cooldownID) and not (a and a < 0.01) then list[#list + 1] = f end
  end
  local n = #list
  if n == 0 then return end
  table.sort(list, function(a, b) return a.layoutIndex < b.layoutIndex end)
  local horizontal = Bool(box.isHorizontal)
  if horizontal == nil then horizontal = true end
  -- which way the order runs: right (or up), as the Cooldown Manager's Icon Direction says
  local forward
  if horizontal then forward = Bool(box.layoutFramesGoingRight) ~= false
  else forward = Bool(box.layoutFramesGoingUp) == true end
  local pad = Num(horizontal and box.childXPadding or box.childYPadding) or 0
  centering = true
  for k, f in ipairs(list) do
    -- (offsets in the icon's own units, like the Cooldown Manager's: its size plus the spacing)
    local size = horizontal and f:GetWidth() or f:GetHeight()
    local off = (k - (n + 1) / 2) * (size + pad)
    if not forward then off = -off end
    f:ClearAllPoints()
    if horizontal then f:SetPoint("CENTER", box, "CENTER", off, 0)
    else f:SetPoint("CENTER", box, "CENTER", 0, off) end
  end
  centering = false
end
H.CenterIcons = CenterIcons

local function ApplyViewer(viewer)
  local pool = viewer and viewer.itemFramePool
  if not (pool and pool.EnumerateActive) then return end
  if H.EuiOwns() then return end   -- (2.7.2: EllesmereUI's bars set the icons' places and alpha)
  local center = viewer == _G[CENTER_VIEWER]
  for f in pool:EnumerateActive() do
    ApplyItem(viewer, f)
    -- an icon showing or hiding (it came up, ran out): the row closes up around the middle
    if center and not itemHooked[f] and f.HookScript then
      itemHooked[f] = true
      local function again() if ns.db and ns.db.cdmCenter then Try(CenterIcons, viewer) end end
      f:HookScript("OnShow", again); f:HookScript("OnHide", again)
    end
  end
  if center then CenterIcons(viewer) end
end

-- every icon and bar now (after a change in the list)
function H.Apply()
  for _, name in ipairs(VIEWERS) do
    local v = _G[name]
    if v then Try(ApplyViewer, v) end
  end
end

-- after the Cooldown Manager lays out or refills its icons (new frames, or new spells in them),
-- and after it turns their tooltips back on
function H.Hook()
  for _, name in ipairs(VIEWERS) do
    local v = _G[name]
    if v and not hooked[v] and hooksecurefunc then
      hooked[v] = true
      local function after() Try(ApplyViewer, v) end
      for _, m in ipairs({ "RefreshLayout", "RefreshData", "SetTooltipsShown" }) do
        if type(v[m]) == "function" then hooksecurefunc(v, m, after) end
      end
      -- after the Cooldown Manager lays the row out (it puts every icon back in its slot)
      local box = v.GetItemContainerFrame and v:GetItemContainerFrame() or v
      if name == CENTER_VIEWER and type(box.Layout) == "function" then
        hooksecurefunc(box, "Layout", function() Try(CenterIcons, v) end)
      end
    end
  end
  Try(H.FlareDefault)
  H.Apply()
  local ok, asked = pcall(H.EuiAsk)
  if not (ok and asked) then Try(FlareNote) end
end

-- what the Cooldown Manager tracks as buffs and bars now (and anything hidden that isn't), by name:
-- { { cid, name, icon, hidden, tracked }, ... }
function H.List()
  local seen, list = {}, {}
  local function add(cid, name, icon, tracked)
    if seen[cid] then return end
    seen[cid] = true
    list[#list + 1] = { cid = cid, name = name, icon = icon, hidden = Hidden(cid), tracked = tracked }
  end
  for _, vname in ipairs(VIEWERS) do
    local v = _G[vname]
    local pool = v and v.itemFramePool
    if pool and pool.EnumerateActive then
      for f in pool:EnumerateActive() do
        local cid = f.cooldownID
        if ns.Readable(cid) and type(cid) == "number" then
          local ok, info = ns.API.Call("CooldownViewerInfo", cid)
          local id = ok and type(info) == "table" and info.spellID
          local name = ns.Readable(id) and ns.SpellName(id)
          if name then add(cid, name, C_Spell and C_Spell.GetSpellTexture and C_Spell.GetSpellTexture(id), true) end
        end
      end
    end
  end
  for cid, name in pairs(ns.db.cdmHidden or {}) do
    if type(cid) == "number" then add(cid, type(name) == "string" and name or ("#" .. cid), nil, false) end
  end
  table.sort(list, function(a, b) if a.name ~= b.name then return a.name < b.name end return a.cid < b.cid end)
  return list
end

function H.Set(cid, name, hide)
  ns.db.cdmHidden = ns.db.cdmHidden or {}
  ns.db.cdmHidden[cid] = hide and (name or true) or nil
  H.Apply() -- (centred: the row closes up around the middle)
  if hide then Try(FlareNote) end
  if H.onChange then pcall(H.onChange) end
end

---------------------------------------------------------------------------
-- The window: each buff and debuff the Cooldown Manager tracks, a box to hide it there
---------------------------------------------------------------------------
local MAX_ROWS = 24
local win
local function Build()
  win = UI.Popup("ProcThisCDMHide", 440, 300, "Proc This!")
  win.head = UI.Font(win, "GameFontNormalLarge", "Hide in the Cooldown Manager")
  win.head:SetPoint("TOPLEFT", 24, -34)
  win.body = UI.Font(win, "GameFontHighlight", "Ticked: its icon or bar is hidden. It stays tracked, so your rules still see it in combat.")
  win.body:SetPoint("TOPLEFT", win.head, "BOTTOMLEFT", 0, -10)
  win.body:SetWidth(392); win.body:SetSpacing(2)
  win.rows = {}
  win.empty = UI.Note(win, "", 392)
  win.foot = UI.Note(win, "Its slot stays where it was: in the Cooldown Manager's settings (/cooldownmanager), drag hidden ones to the end so no gap shows.", 392)
  local ok = UI.Button(win, "Done", 96, function() win:Hide() end)
  ok:SetPoint("BOTTOMRIGHT", -18, 18)
end

local function Row(i)
  local r = win.rows[i]
  if r then return r end
  r = CreateFrame("Frame", nil, win)
  r:SetSize(392, 26)
  r.check = UI.Check(r, { function() return r.item and r.item.hidden end,
    function(v) if r.item then r.item.hidden = v; H.Set(r.item.cid, r.item.name, v) end end })
  r.check:SetPoint("LEFT", -6, 0)
  r.icon = r:CreateTexture(nil, "ARTWORK")
  r.icon:SetSize(20, 20); r.icon:SetPoint("LEFT", 26, 0)
  r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  r.label = UI.Font(r, "GameFontHighlight", "")
  r.label:SetPoint("LEFT", r.icon, "RIGHT", 8, 0)
  win.rows[i] = r
  return r
end

function H.Open()
  if not win then Build() end
  local list = H.List()
  local y = -34 - 24 - (win.body:GetStringHeight() or 30) - 14
  local shown = math.min(#list, MAX_ROWS)
  for i = 1, shown do
    local r, item = Row(i), list[i]
    r.item = item
    r:ClearAllPoints(); r:SetPoint("TOPLEFT", 24, y)
    r.icon:SetTexture(item.icon or 134400) -- (the question mark: not tracked right now)
    r.label:SetText(item.name .. (item.tracked and "" or "  |cff999999(not tracked now)|r"))
    r.check.Refresh()
    r:Show()
    y = y - 26
  end
  for i = shown + 1, #win.rows do win.rows[i]:Hide(); win.rows[i].item = nil end
  if #list == 0 then
    win.empty:SetText(GetCVarBool and GetCVarBool("cooldownViewerEnabled")
      and "The Cooldown Manager tracks no buffs or debuffs right now (its Tracked Buffs and Tracked Bars)."
      or "The Cooldown Manager is off. Turn it on in Options > Gameplay Enhancements.")
  elseif #list > shown then
    win.empty:SetText(format("And %d more (only the first %d fit here).", #list - shown, shown))
  else
    win.empty:SetText("")
  end
  win.empty:ClearAllPoints(); win.empty:SetPoint("TOPLEFT", 24, y - 4)
  if win.empty:GetText() ~= "" then y = y - (win.empty:GetStringHeight() or 14) - 8 end
  win.foot:ClearAllPoints(); win.foot:SetPoint("TOPLEFT", 24, y - 10)
  y = y - 10 - (win.foot:GetStringHeight() or 28)
  win:SetHeight(-y + 60)
  win:Show()
  return win
end
