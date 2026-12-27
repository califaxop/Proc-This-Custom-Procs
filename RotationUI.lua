-- The Rotations page (2.10.0): your rotations for each talent spec, the one on your bars, its steps
-- in priority order and its look; each step opens in the rule window (Options.lua,
-- ns.OpenStepEditor). Live: which step is the one to press next, and why the ones above it aren't.
local _, ns = ...
local UI = ns.UI
local RUI = {}
ns.RotationUI = RUI
local Rot = ns.Rotation
local Res = ns.Result

local viewSpec      -- the talent spec whose rotations you're looking at (nil: the active one)
local selId         -- the rotation you're editing (nil: the first)
local selStep = 1
local page          -- the page's parts, once built
local LIST_W, ROW_H, LIST_H = 420, 26, 260

local function Spec() return viewSpec or ns.ActiveSpec() end
local function Cur()
  local r = selId and Rot.ById(selId, Spec())
  return r or Rot.List(Spec())[1]
end
local function Changed() if ns.Glow and ns.Glow.Soon then ns.Glow.Soon() end; RUI.Refresh() end
ns.OnRotationsChanged = function() RUI.Refresh() end

-- one step's line in the list and the status: its result in the chain
local DOT = { [Res.TRUE] = { 0.38, 1, 0.38 }, [Res.GATED] = { 1, 0.82, 0 }, [Res.UNKNOWN] = { 1, 0.55, 0.1 },
  [Res.ERROR] = { 1, 0.3, 0.3 } }
local function EntryLine(e)
  local name = Rot.StepName(e.step)
  if e.eff == Res.TRUE then return format("|cff60ff60%d. %s: next to press (glowing)|r", e.index, name) end
  if e.eff == Res.GATED then
    return format("|cffffd200%d. %s: next to press when the game says so (hidden values)%s|r", e.index, name,
      (e.effSet and e.effSet.partial) and "; partly: it may not glow every time it should" or "")
  end
  if e.eff == Res.UNKNOWN then return format("|cffff8c1a%d. %s: can't tell|r - %s (the steps under it are still checked)", e.index, name, e.effWhy or "?") end
  if e.eff == Res.ERROR then return format("|cffff5050%d. %s: error|r - %s", e.index, name, e.effWhy or "?") end
  return format("%d. %s: not now - %s", e.index, name, e.effWhy or "?")
end

-- the chain as your bars see it now (nil: this rotation isn't the one on your bars)
local function LiveChain(r)
  if not r or Spec() ~= ns.ActiveSpec() or Rot.Current() ~= r then return nil end
  ns.Glow.NewPass()
  return Rot.Chain(r, ns.Glow.Evaluate, ns.Glow.InvertGate, Rot.channeling)
end

---------------------------------------------------------------------------
-- Share rotations: export (this one or all of this spec's) and import
---------------------------------------------------------------------------
local share
local function OpenShare()
  if not share then
    share = UI.Popup("ProcThisRotationShare", 580, 200, "Share rotations")
    local text = ""
    local box = UI.Edit(share, 540, { function() return text end, function(v) text = v end }, "Paste rotation text here to import")
    box:SetMaxLetters(0)
    box:SetPoint("TOPLEFT", 22, -44)
    local msg = UI.Note(share, "", 540); msg:SetPoint("TOPLEFT", 20, -76)
    local function Show(str, why)
      text = str; box:SetText(str); box:SetFocus(); box:HighlightText()
      msg:SetText(why or "Copied into the box: press Ctrl+C to copy it, then paste it where you like.")
    end
    local one = UI.Button(share, "Export this one", 140, function()
      local r = Cur(); if r then Show(ns.Share.ExportRotations({ r })) end
    end)
    one.tip = "The rotation you're editing, with all its steps."
    one:SetPoint("BOTTOMLEFT", 18, 16)
    local all = UI.Button(share, "Export all", 110, function() Show(ns.Share.ExportRotations(Rot.List(Spec()))) end)
    all.tip = "Every rotation of these talents."
    all:SetPoint("LEFT", one, "RIGHT", 6, 0)
    local imp = UI.Button(share, "Import", 110, function()
      local list, err = ns.Share.ImportRotations(box:GetText())
      if not list then msg:SetText("|cffff6060Can't import:|r " .. tostring(err)); return end
      local n = Rot.AddCopies(list, Spec())
      local last = Rot.List(Spec())[#Rot.List(Spec())]
      if last and n > 0 then selId = last.id; selStep = 1 end
      msg:SetText(format("Added %d rotation%s to your %s talents.%s", n, n == 1 and "" or "s", ns.SPEC_NAMES[Spec()],
        n < #list and format(" |cffffd200%d left out: %d rotations at most.|r", #list - n, Rot.MAX_ROTATIONS) or ""))
      Changed()
    end)
    imp.tip = "Add the rotations in the box to these talents (as copies; nothing in the text is run)."
    imp:SetPoint("BOTTOMRIGHT", -18, 16)
  end
  if ns.Suite and ns.Suite.Place and _G.ProcThisWindow then ns.Suite.Place(share, _G.ProcThisWindow) end
  share:Show(); share:Raise()
end

---------------------------------------------------------------------------
-- The page
---------------------------------------------------------------------------
function RUI.Page(p, R)
  local P = { items = {} }
  page = P
  P.child = p
  local function Track(w) P.items[#P.items + 1] = w; return w end

  R:Section("Rotations")
  R:Note("A rotation is a priority list of your spells, top first. The one to press next glows on your action bars: " ..
    "the highest step whose conditions hold (by default: it's castable and off cooldown). Nothing is cast for you: " ..
    "you press the glowing button. Each talent spec has its own rotations, and one at a time is on your bars; " ..
    "a key binding (Key Bindings > AddOns > Proc This!) switches to the next one, a single-target and an AoE one, say.")

  -- the talent spec
  P.specOpts = { { 1, "Primary talents" }, { 2, "Secondary talents" } }
  local spec, specRow = R:Toggle("Rotations for", 170, P.specOpts, { Spec, function(v)
    viewSpec = (v ~= ns.ActiveSpec()) and v or nil
    selId, selStep = nil, 1
  end }, function() RUI.Refresh() end,
    "Each talent spec has its own rotations. Your bars follow the active spec's; you can look at and edit the other's here.")
  P.spec = Track(spec)
  P.specNote = UI.Note(specRow, "", 190); P.specNote:SetPoint("LEFT", spec, "RIGHT", 10, 0)

  -- the one on your bars
  P.activeOpts = { { false, "None" } }
  P.active = Track((R:Toggle("On your bars", 220, P.activeOpts, { function() return Rot.Book(Spec()).active or false end,
    function(v) Rot.SetActive(v or nil, Spec()) end }, Changed,
    "Which rotation's next step glows on your bars for these talents (None: no rotation glow). When you switch talents, the other spec's comes in by itself.")))

  -- the one you're editing, and New / Duplicate / Delete / Share
  P.editOpts = {}
  local edit = R:Toggle("Edit", 220, P.editOpts, { function() local r = Cur(); return r and r.id or false end,
    function(v) selId = v or nil; selStep = 1 end }, function() RUI.Refresh() end, "The rotation shown below.")
  P.edit = Track(edit)
  -- (its buttons on a row of their own, under it: beside it they don't fit the page)
  local by = R:Space(34)
  P.new = UI.Button(p, "New", 70, function()
    local r = Rot.New(nil, Spec())
    if not r then ns.Print(format("%d rotations at most per talent spec.", Rot.MAX_ROTATIONS)); return end
    selId, selStep = r.id, 1
    Changed()
  end)
  P.new.tip = "A new, empty rotation for these talents (the first one goes on your bars)."
  P.new:SetPoint("TOPLEFT", p, "TOPLEFT", R.ctrl, by - 4)
  P.dup = UI.Button(p, "Duplicate", 90, function()
    local r = Cur(); if not r then return end
    local c = Rot.Duplicate(r, Spec())
    if c then selId = c.id; Changed() end
  end)
  P.dup.tip = "A copy of this rotation, to change into another (an AoE one, say)."
  P.dup:SetPoint("LEFT", P.new, "RIGHT", 4, 0)
  P.del = UI.Button(p, "Delete", 76, function()
    local r = Cur(); if not r then return end
    UI.Confirm("ProcThisConfirm", format("Delete the rotation |cffffd200%s|r and its %d step%s?", r.name, #r.steps, #r.steps == 1 and "" or "s"),
      function() Rot.Remove(r, Spec()); selId, selStep = nil, 1; Changed() end)
  end)
  P.del:SetPoint("LEFT", P.dup, "RIGHT", 4, 0)
  P.share = UI.Button(p, "Share...", 84, OpenShare)
  P.share.tip = "Export rotations as text to paste into another game, or import one someone sent you."
  P.share:SetPoint("LEFT", P.del, "RIGHT", 4, 0)

  -- its name and settings
  P.name = Track((R:Edit("Name", 220, { function() local r = Cur(); return r and r.name or "" end,
    function(v) local r = Cur(); if r then r.name = Rot.FreeName(v, Spec(), r); RUI.Refresh() end end },
    "Rotation name", "Its name in the lists and for /pt rotation <name>.")))
  P.guard = Track((R:Check("Don't cut a channel short", { function() local r = Cur(); return r and r.guard end,
    function(v) local r = Cur(); if r then r.guard = v and true or false end end }, Changed,
    "While you channel (Mind Flay, Blizzard...), only steps marked \"Fine while you channel\" glow: pressing another spell would stop the channel.")))

  -- its look (as a rule's: the colour, how it starts, size)
  local colors = {}
  for _, c in ipairs(ns.GLOW_COLORS) do if c[1] ~= "custom" then colors[#colors + 1] = { c[1], c[2] } end end
  local function look(key) return { function() local r = Cur(); return r and r[key] or ns.NEW_ROTATION[key] end,
    function(v) local r = Cur(); if r then r[key] = v end end } end
  local restyle = function() if ns.Glow.Restyle then ns.Glow.Restyle() end; RUI.Refresh() end
  P.color = Track((R:Toggle("Glow colour", 160, colors, look("color"), restyle,
    "The colour of this rotation's glow: pick one your rules don't use, to tell them apart.")))
  P.style = Track((R:Toggle("When it starts", 160, { { "glow", "Just the glow" }, { "shine", "Glow + shine" }, { "burst", "Blizzard burst" } },
    look("startStyle"), restyle, "How the glow starts when the next step changes.")))
  P.size = Track((R:Toggle("Size", 160, { { 1, "100%" }, { 1.2, "120%" }, { 1.4, "140%" }, { 1.6, "160%" }, { 1.8, "180%" }, { 2, "200%" } },
    look("scale"), restyle, "How big the glow is around the button.")))

  -- its steps
  R:Section("Steps, top first")
  local top = R:Space(LIST_H + 10)
  local box = CreateFrame("Frame", nil, p, "BackdropTemplate")
  box:SetPoint("TOPLEFT", 7, top); box:SetSize(LIST_W, LIST_H)
  box:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8X8", edgeFile = "Interface\\Buttons\\WHITE8X8", edgeSize = 1 })
  box:SetBackdropColor(0, 0, 0, 0.3); box:SetBackdropBorderColor(0.45, 0.45, 0.45, 0.8)
  local scroll = CreateFrame("ScrollFrame", nil, box, "ScrollFrameTemplate")
  scroll:SetPoint("TOPLEFT", 4, -4); scroll:SetPoint("BOTTOMRIGHT", -26, 4)
  local content = CreateFrame("Frame", nil, scroll)
  content:SetSize(LIST_W - 32, 1)
  scroll:SetScrollChild(content)
  P.rows, P.content = {}, content
  P.empty = UI.Note(content, "No steps yet: + Add step, then type its spell.", LIST_W - 50)
  P.empty:SetPoint("TOPLEFT", 8, -8)
  local X = LIST_W + 24
  local function open(i)
    local r = Cur(); if not r then return end
    ns.OpenStepEditor(r, i and r.steps[i] or nil, Spec())
  end
  P.add = UI.Button(p, "+ Add step", 170, function()
    local r = Cur(); if not r then return end
    if #r.steps >= Rot.MAX_STEPS then ns.Print(format("a rotation has %d steps at most.", Rot.MAX_STEPS)); return end
    open(nil)
  end)
  P.add.tip = "A new step, opened in the rule window: its spell and conditions (Apply adds it at the bottom)."
  P.add:SetPoint("TOPLEFT", p, "TOPLEFT", X, top)
  P.editStep = UI.Button(p, "Edit step", 170, function() open(selStep) end)
  P.editStep.tip = "Open the selected step (or click it twice)."
  P.editStep:SetPoint("TOPLEFT", P.add, "BOTTOMLEFT", 0, -6)
  P.up = UI.Button(p, "Up", 83, function() local r = Cur(); if r then selStep = Rot.MoveStep(r, selStep, -1); Changed() end end)
  P.up.tip = "Move this step up: it comes before the ones under it."
  P.up:SetPoint("TOPLEFT", P.editStep, "BOTTOMLEFT", 0, -6)
  P.down = UI.Button(p, "Down", 83, function() local r = Cur(); if r then selStep = Rot.MoveStep(r, selStep, 1); Changed() end end)
  P.down.tip = "Move this step down."
  P.down:SetPoint("LEFT", P.up, "RIGHT", 4, 0)
  P.copyStep = UI.Button(p, "Duplicate", 170, function()
    local r = Cur(); if not (r and r.steps[selStep]) then return end
    if #r.steps >= Rot.MAX_STEPS then return end
    table.insert(r.steps, selStep + 1, ns.Copy(r.steps[selStep])); selStep = selStep + 1; Changed()
  end)
  P.copyStep.tip = "A copy of this step right under it."
  P.copyStep:SetPoint("TOPLEFT", P.up, "BOTTOMLEFT", 0, -6)
  P.remove = UI.Button(p, "Remove", 170, function()
    local r = Cur(); if not (r and r.steps[selStep]) then return end
    table.remove(r.steps, selStep); selStep = math.max(1, math.min(selStep, #r.steps)); Changed()
  end)
  P.remove:SetPoint("TOPLEFT", P.copyStep, "BOTTOMLEFT", 0, -6)
  P.toggleStep = UI.Button(p, "Turn off", 170, function()
    local r = Cur(); local s = r and r.steps[selStep]
    if s then s.enabled = not s.enabled; Changed() end
  end)
  P.toggleStep.tip = "A step that's off is skipped (kept in its place)."
  P.toggleStep:SetPoint("TOPLEFT", P.remove, "BOTTOMLEFT", 0, -6)

  -- live: the step to press next, and every step's why
  R:Section("Right now")
  P.statusTop = R:Space(120)
  P.status = UI.Font(p, "GameFontHighlight", "")
  P.status:SetPoint("TOPLEFT", 37, P.statusTop); P.status:SetWidth(UI.PAGE_W - 60)
  P.status:SetJustifyH("LEFT"); P.status:SetSpacing(3)

  RUI.Refresh()
end

local function PaintRow(row)
  local on = row.i == selStep
  row.text:SetFontObject(on and "GameFontHighlight" or (row.enabled and "GameFontNormal" or "GameFontDisable"))
  row.sel:SetShown(on or row.hover)
  if on or row.hover then row.sel:SetAtlas(on and "Options_List_Active" or "Options_List_Hover") end
end

-- the list of steps and the controls (after any change)
function RUI.Refresh()
  local P = page
  if not P then return end
  local s = Spec()
  local act = ns.ActiveSpec()
  for i, o in ipairs(P.specOpts) do o[2] = ns.SPEC_NAMES[i] .. " talents" .. (i == act and " (active)" or "") end
  local dual = ns.HasDualSpec()
  P.spec.SetActive(dual)
  P.specNote:SetText((not dual and "No dual specialization.")
    or (s == act and "" or "Glows after a talent swap."))
  -- the lists of rotations
  local list = Rot.List(s)
  wipe(P.activeOpts); P.activeOpts[1] = { false, "None" }
  wipe(P.editOpts)
  for _, r in ipairs(list) do
    P.activeOpts[#P.activeOpts + 1] = { r.id, r.name }
    P.editOpts[#P.editOpts + 1] = { r.id, r.name }
  end
  if #P.editOpts == 0 then P.editOpts[1] = { false, "(none yet: New)" } end
  local r = Cur()
  if r then selId = r.id end
  local has = r ~= nil
  for _, w in ipairs(P.items) do if w.Refresh then w.Refresh() end end
  for _, w in ipairs({ P.name, P.guard, P.color, P.style, P.size, P.edit }) do if w.SetActive then w.SetActive(has) end end
  P.dup.SetActive(has and #list < Rot.MAX_ROTATIONS); P.del.SetActive(has); P.new.SetActive(#list < Rot.MAX_ROTATIONS)
  P.active.SetActive(#list > 0)
  -- the steps
  local steps = r and r.steps or {}
  selStep = math.max(1, math.min(selStep, math.max(1, #steps)))
  for i, st in ipairs(steps) do
    local row = P.rows[i]
    if not row then
      row = CreateFrame("Button", nil, P.content)
      row:SetSize(LIST_W - 32, ROW_H)
      row.sel = row:CreateTexture(nil, "BACKGROUND"); row.sel:SetAllPoints()
      row.num = UI.Font(row, "GameFontDisable", ""); row.num:SetPoint("LEFT", 4, 0); row.num:SetWidth(18)
      row.icon = row:CreateTexture(nil, "ARTWORK"); row.icon:SetSize(20, 20); row.icon:SetPoint("LEFT", 24, 0)
      row.dot = row:CreateTexture(nil, "ARTWORK"); row.dot:SetSize(8, 8); row.dot:SetPoint("RIGHT", -6, 0)
      row.dot:SetTexture("Interface\\Buttons\\WHITE8X8")
      row.text = UI.Font(row, "GameFontNormal")
      row.text:SetPoint("LEFT", row.icon, "RIGHT", 6, 0); row.text:SetPoint("RIGHT", row.dot, "LEFT", -4, 0); row.text:SetWordWrap(false)
      row:SetScript("OnEnter", function(self)
        self.hover = true; PaintRow(self)
        if self.why then GameTooltip:SetOwner(self, "ANCHOR_RIGHT"); GameTooltip:SetText(self.why, 1, 1, 1, 1, true); GameTooltip:Show() end
      end)
      row:SetScript("OnLeave", function(self) self.hover = false; PaintRow(self); GameTooltip:Hide() end)
      row:SetScript("OnClick", function(self) selStep = self.i; RUI.Refresh() end)
      row:SetScript("OnDoubleClick", function(self)
        local cur = Cur(); if cur and cur.steps[self.i] then ns.OpenStepEditor(cur, cur.steps[self.i], Spec()) end
      end)
      P.rows[i] = row
    end
    row.i, row.enabled = i, st.enabled
    row:SetPoint("TOPLEFT", 0, -(i - 1) * ROW_H)
    row.num:SetText(i .. ".")
    local name = ns.RuleSpellName(st)
    row.icon:SetTexture(name and ns.SpellIcon(name) or "Interface\\Icons\\INV_Misc_QuestionMark")
    row.icon:SetDesaturated(not st.enabled)
    local conds = #(st.auras or {})
    row.text:SetText(Rot.StepName(st) .. (conds > 0 and format("  |cff9d9d9d(%d condition%s)|r", conds, conds == 1 and "" or "s") or "")
      .. (st.enabled and "" or "  |cff9d9d9doff|r"))
    PaintRow(row)
    row:Show()
  end
  for i = #steps + 1, #P.rows do P.rows[i]:Hide() end
  P.empty:SetShown(has and #steps == 0)
  P.content:SetHeight(math.max(1, #steps * ROW_H))
  local hasStep = steps[selStep] ~= nil
  P.add.SetActive(has and #steps < Rot.MAX_STEPS); P.editStep.SetActive(hasStep); P.remove.SetActive(hasStep)
  P.copyStep.SetActive(hasStep and #steps < Rot.MAX_STEPS)
  P.up.SetActive(hasStep and selStep > 1); P.down.SetActive(hasStep and selStep < #steps)
  P.toggleStep.SetActive(hasStep)
  P.toggleStep:SetText(hasStep and not steps[selStep].enabled and "Turn on" or "Turn off")
  RUI.Status()
end

-- live status (every half second while the window is open)
function RUI.Status()
  local P = page
  if not P or not P.status then return end
  local r = Cur()
  local lines = {}
  if not r then
    P.status:SetText("No rotations for these talents yet: New makes one.")
    return
  end
  local chain = LiveChain(r)
  for _, row in ipairs(P.rows) do row.dot:Hide(); row.why = nil end
  if not chain then
    if Spec() ~= ns.ActiveSpec() then lines[1] = "|cffffd200" .. format("For your %s talents: worked out once you switch to them.", ns.SPEC_NAMES[Spec()]) .. "|r"
    else lines[1] = "|cffffd200Not on your bars: pick it under On your bars to see its next step glow.|r" end
  elseif #chain == 0 then
    lines[1] = "No steps yet."
  else
    local w = Rot.Winner(chain)
    local gated = false
    for _, e in ipairs(chain) do if e.eff == Res.GATED then gated = true end end
    lines[1] = w and format("|cff60ff60Next to press: %s|r (step %d)", Rot.StepName(w.step), w.index)
      or (gated and "|cffffd200Next to press: the game decides between the yellow steps (hidden values).|r")
      or "Nothing to press right now: no step's conditions hold."
    if Rot.channeling and r.guard then lines[#lines + 1] = "|cffffd200You're channeling: only steps marked fine while channeling glow.|r" end
    for _, e in ipairs(chain) do
      lines[#lines + 1] = EntryLine(e)
      local row = P.rows[e.index]
      if row then
        local c = DOT[e.eff]
        row.dot:SetShown(c ~= nil and e.step.enabled)
        if c then row.dot:SetVertexColor(c[1], c[2], c[3]) end
        row.why = EntryLine(e)
      end
      -- a step whose spell isn't on any shown bar can't glow (it still comes first when it holds)
      if e.step.enabled and ns.RuleSpellName(e.step) and ns.Glow.CountButtons(e.rule) == 0 then
        lines[#lines + 1] = "    |cffff6060not on any shown action bar: it can't glow there|r"
      end
    end
  end
  P.status:SetText(table.concat(lines, "\n"))
  -- (the page grows with the list: every step's line)
  P.child:SetHeight(math.max(P.child:GetHeight() or 1, -P.statusTop + (P.status:GetStringHeight() or 0) + 40))
end
