#!/usr/bin/env python3
"""Proc This! offline tests: python3 tests/run_tests.py  (needs: pip install lupa)

Loads the addon's files (in the toc's order) against a mock of the game client (tests/mock.lua)
and checks the evaluation results, aura estimates, rule dependencies and saved-variable
migration. Logic only: what the real client returns and hides is checked in game (see
DEVELOPMENT.md, "In-game checklist").
"""
import os, sys
from lupa.lua51 import LuaRuntime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILES = [l.strip() for l in open(os.path.join(ROOT, 'ProcThis.toc')) if l.strip().endswith('.lua') and not l.startswith('#')]


def load(saved=None):
    L = LuaRuntime()
    L.execute(open(os.path.join(HERE, 'mock.lua')).read())
    if saved:
        L.execute(saved)
    ns = L.eval('{}')
    run = L.eval('function(src, n, ns) return assert(loadstring(src, "@" .. n))("ProcThis", ns) end')
    for f in FILES:
        run(open(os.path.join(ROOT, f)).read(), f, ns)
    L.globals().NS = ns
    L.execute('MOCK.Start(); R = NS.Result; G = NS.Glow; S = NS.State')
    # a rule's result in a fresh pass (results are kept for one pass: an update)
    L.execute('function Eval(r) G.NewPass(); return G.Evaluate(r) end')
    # pure gates for the result-model tests: Gt("a"), and their opposites (they know each other)
    L.execute('''function Gt(n) return { n = n } end
function Inv(g) if not g.inv then local ng = { n = "not " .. g.n }; g.inv, ng.inv = ng, g end return g.inv end
function Gset(...) return R.Gates({ ... }) end''')
    return L


failures, count = [], 0


def test(name, saved=None):
    def wrap(fn):
        global count
        count += 1
        try:
            L = load(saved)
            L.execute(fn.__doc__)
            print('ok   ', name)
        except Exception as e:  # noqa
            failures.append(name); print('FAIL ', name, '\n     ', str(e).replace('\n', '\n      '))
        return fn
    return wrap

# ---------------------------------------------------------------------------------------------
# The result model (pure)
# ---------------------------------------------------------------------------------------------
@test("result: AND - a confirmed FALSE decides; else ERROR, else UNKNOWN; gate sets multiply; else TRUE")
def _():
    """
    local T, F, Gd, U, E = R.TRUE, R.FALSE, R.GATED, R.UNKNOWN, R.ERROR
    local a, b, c = Gt("a"), Gt("b"), Gt("c")
    assert(R.All({ { T }, { T } }) == T)
    assert(R.All({ { U, "u" }, { F, "no" } }) == F, "FALSE beats UNKNOWN")
    local st, why = R.All({ { T }, { U, "hidden" } }); assert(st == U and why == "hidden")
    assert(R.All({ { U, "u" }, { E, "e" } }) == E, "ERROR reported before UNKNOWN")
    local st2, _, set = R.All({ { Gd, nil, Gset(a) }, { T }, { Gd, nil, Gset(b, c) } })
    assert(st2 == Gd and #set == 1 and #set[1] == 3, "one term, three gates")
    assert(R.All({ { Gd, nil, Gset(a) }, { U, "u" } }) == U, "a gate and an unknown: can't glow")
    local st3 = R.All({ { Gd, nil, Gset(a) }, { Gd, nil, Gset(Inv(a)) } })
    assert(st3 == F, "a hidden value and its opposite can't both hold")
    local st4, _, s4 = R.All({ { Gd, nil, Gset(a) }, { Gd, nil, Gset(a, b) } })
    assert(st4 == Gd and #s4[1] == 2, "the same gate counts once")
    """

@test("result: OR - TRUE decides; GATED ones join (one term each); with an UNKNOWN it's partial")
def _():
    """
    local T, F, Gd, U, E = R.TRUE, R.FALSE, R.GATED, R.UNKNOWN, R.ERROR
    local a, b = Gt("a"), Gt("b")
    assert(R.Any({ { F, "a" }, { U, "u" }, { T } }) == T)
    local st, _, set = R.Any({ { Gd, nil, Gset(a) }, { Gd, nil, Gset(b) } })
    assert(st == Gd and #set == 2 and not set.partial, "two hidden checks ORed: two terms (1.16.0: UNKNOWN)")
    local st2, why2, s2 = R.Any({ { F, "a" }, { Gd, nil, Gset(a) }, { U, "u" } })
    assert(st2 == Gd and s2.partial and why2 == "u", "the unknown branch can't light it: partial")
    local st3, _, s3 = R.Any({ { Gd, nil, Gset(a) }, { Gd, nil, Gset(a, b) } })
    assert(st3 == Gd and #s3 == 1 and #s3[1] == 1, "a or (a and b) = a")
    assert(R.Any({ { F, "a" }, { U, "u" } }) == U, "UNKNOWN is not FALSE")
    assert(R.Any({ { F, "a" }, { E, "e" } }) == E)
    local st4, why = R.Any({ { F, "a" }, { F, "b" } }); assert(st4 == F and why == "none of: a; or b", why)
    """

@test("result: NOT - TRUE<->FALSE; UNKNOWN / ERROR stay; gate sets negate (De Morgan); partial -> UNKNOWN")
def _():
    """
    local a, b = Gt("a"), Gt("b")
    assert(R.Not(R.TRUE) == R.FALSE and R.Not(R.FALSE) == R.TRUE)
    assert(R.Not(R.UNKNOWN, "u") == R.UNKNOWN and R.Not(R.ERROR, "e") == R.ERROR)
    local st, _, s = R.Not(R.GATED, nil, Gset(a), Inv); assert(st == R.GATED and s[1][1] == Inv(a))
    local st2, _, s2 = R.Not(R.GATED, nil, Gset(a, b), Inv)
    assert(st2 == R.GATED and #s2 == 2, "not (a and b) = not a, or not b (1.16.0: UNKNOWN)")
    local _, _, or2 = R.Any({ { R.GATED, nil, Gset(a) }, { R.GATED, nil, Gset(b) } })
    local st3, _, s3 = R.Not(R.GATED, nil, or2, Inv)
    assert(st3 == R.GATED and #s3 == 1 and #s3[1] == 2, "not (a or b) = not a and not b")
    assert(R.Not(R.GATED, nil, Gset(a), function() return nil end) == R.UNKNOWN, "no opposite")
    local _, _, part = R.Any({ { R.GATED, nil, Gset(a) }, { R.UNKNOWN, "u" } })
    assert(R.Not(R.GATED, nil, part, Inv) == R.UNKNOWN, "the opposite of a partial answer would glow wrongly")
    """

@test("result: limits - a term over MAX_GATES is left out (partial); nothing left -> UNKNOWN")
def _():
    """
    local gs = {}
    for i = 1, R.MAX_GATES + 1 do gs[i] = { R.GATED, nil, Gset(Gt("g" .. i)) } end
    local st, why = R.All(gs); assert(st == R.UNKNOWN and why:find("too many"), tostring(why))
    local st2, _, s2 = R.Any({ { R.GATED, nil, Gset(Gt("x")) }, { R.All(gs) } })
    assert(st2 == R.GATED and s2.partial, "kept what fits")
    """


# Every combination of truth values, against a formula built at random: the gate set lights the glow
# exactly when the formula holds (or, partial, never when it doesn't), and the exclusive layers
# (Disjoint) never light two at once.
@test("result: random nested AND / OR / NOT formulas against every truth assignment (exact, exclusive layers)")
def _():
    """
    math.randomseed(7)
    local vars = { Gt("p"), Gt("q"), Gt("r"), Gt("s") }
    local function holds(term, val)
      for _, g in ipairs(term) do
        local v = g.n:find("^not ") and not val[g.inv] or val[g]
        if not v then return false end
      end
      return true
    end
    -- a random formula: { op, ... } with leaves; returns evaluator and result
    local function build(depth)
      local k = math.random(depth > 2 and 1 or 4)
      if k == 1 then
        local g = vars[math.random(#vars)]
        local neg = math.random(3) == 1
        local leaf = neg and Inv(g) or g
        return function(val) return holds({ leaf }, val) end, { R.GATED, nil, Gset(leaf) }
      end
      local n = math.random(2, 3)
      local fs, rs = {}, {}
      for i = 1, n do fs[i], rs[i] = build(depth + 1) end
      if k == 2 then
        return function(val) for _, f in ipairs(fs) do if not f(val) then return false end end return true end, { R.All(rs) }
      elseif k == 3 then
        return function(val) for _, f in ipairs(fs) do if f(val) then return true end end return false end, { R.Any(rs) }
      end
      local f, x = fs[1], rs[1]
      return function(val) return not f(val) end, { R.Not(x[1], x[2], x[3], Inv) }
    end
    local checked = 0
    for _ = 1, 300 do
      local f, x = build(1)
      local st, set = x[1], x[3]
      if st == R.GATED then
        local layers = R.Disjoint(set, Inv, 99)
        for m = 0, 15 do
          local val = {}
          for i, g in ipairs(vars) do val[g] = math.floor(m / 2 ^ (i - 1)) % 2 == 1 end
          local lit = 0
          for _, t in ipairs(layers) do if holds(t, val) then lit = lit + 1 end end
          assert(lit <= 1, "two layers at once")
          local any = false
          for _, t in ipairs(set) do if holds(t, val) then any = true end end
          assert((lit == 1) == any, "the layers light exactly when the set does")
          if set.partial then assert(not any or f(val), "partial: never a wrong glow")
          else assert(any == f(val), "exact") end
          checked = checked + 1
        end
      elseif st == R.TRUE or st == R.FALSE then
        for m = 0, 15 do
          local val = {}
          for i, g in ipairs(vars) do val[g] = math.floor(m / 2 ^ (i - 1)) % 2 == 1 end
          assert(f(val) == (st == R.TRUE), "a decided answer is right for every value")
        end
      end
    end
    assert(checked > 1000, "enough GATED formulas: " .. checked)
    """

# ---------------------------------------------------------------------------------------------
# Buffs on you (the M1 defect: never-seen buffs were "absent")
# ---------------------------------------------------------------------------------------------
@test("aura: never seen in combat, not tracked -> UNKNOWN, and a 'missing' rule doesn't glow")
def _():
    """
    wipe(NS.db.rules)
    local r = MOCK.Rule({ spell = "Lightning Bolt", auras = { { name = "Clearcasting", unit = "player", kind = "buff", mode = "missing" } } })
    MOCK.Combat(true)
    local has, how = S.HasBuff("Clearcasting")
    assert(has == nil and how == "unknown", tostring(has) .. " " .. tostring(how))
    local st = Eval(r)
    assert(st == R.UNKNOWN, "was TRUE before 1.16.0 (never seen = absent): " .. tostring(st))
    G.Update(); assert(MOCK.Glow("ActionButton2") == "", "no glow")
    """

@test("aura: seen on you with an end time -> present (estimate) until then, then absent (estimate)")
def _():
    """
    MOCK.buffs["Lightning Shield"] = { duration = 600, expirationTime = MOCK.now + 30 }
    assert(S.HasBuff("Lightning Shield") == true)        -- read directly, remembered
    MOCK.Combat(true)
    local has, how = S.HasBuff("Lightning Shield"); assert(has == true and how == "estimate")
    MOCK.now = MOCK.now + 31
    has, how = S.HasBuff("Lightning Shield"); assert(has == false and how == "estimate")
    """

@test("aura: seen absent -> absent (estimate) only for the rule's own spell; any other buff UNKNOWN")
def _():
    """
    assert(S.HasBuff("Lightning Shield") == false)
    assert(S.HasBuff("Clearcasting") == false)
    MOCK.Combat(true)
    local has, how = S.HasBuff("Lightning Shield", true); assert(has == false and how == "estimate")
    has, how = S.HasBuff("Clearcasting", false); assert(has == nil and how == "unknown", "a proc can put it on you")
    """

@test("aura: your cast -> present (estimate) for its known duration; unknown duration -> UNKNOWN")
def _():
    """
    MOCK.buffs["Lightning Shield"] = { duration = 600, expirationTime = MOCK.now + 600 }
    S.HasBuff("Lightning Shield")                          -- learns it lasts 600 s
    MOCK.buffs["Lightning Shield"] = nil; S.HasBuff("Lightning Shield")
    MOCK.Combat(true)
    MOCK.now = MOCK.now + 5; MOCK.Cast(945)
    local has, how = S.HasBuff("Lightning Shield", true); assert(has == true and how == "estimate")
    MOCK.now = MOCK.now + 601
    has = S.HasBuff("Lightning Shield", true); assert(has == false, "ran out")
    MOCK.Cast(403)                                         -- Lightning Bolt: never seen as a buff
    assert(S.HasBuff("Lightning Bolt") == nil, "a cast alone doesn't prove a buff")
    """

@test("aura: a buff with charges (Lightning Shield) can't be estimated as on once you're hit")
def _():
    """
    MOCK.buffs["Lightning Shield"] = { duration = 600, expirationTime = MOCK.now + 600, applications = 3 }
    S.HasBuff("Lightning Shield")                          -- learns: 600 s, has charges
    MOCK.Combat(true)
    MOCK.now = MOCK.now + 1
    local has, how = S.HasBuff("Lightning Shield", true); assert(has == true and how == "estimate")
    MOCK.Hit("HEAL"); assert(S.HasBuff("Lightning Shield", true) == true, "a heal uses no charge")
    MOCK.now = MOCK.now + 1; MOCK.Hit()
    has, how = S.HasBuff("Lightning Shield", true); assert(has == nil and how == "unknown", "seen on, then hit")
    MOCK.now = MOCK.now + 1; MOCK.Cast(945)
    has, how = S.HasBuff("Lightning Shield", true); assert(has == true and how == "estimate", "recast: full charges")
    MOCK.now = MOCK.now + 1; MOCK.Hit(MOCK.Secret("WOUND"))
    has = S.HasBuff("Lightning Shield", true); assert(has == nil, "a hidden hit counts too")
    MOCK.Rule({ spell = "Lightning Shield", auras = { { kind = "buff", name = "Lightning Shield", unit = "player", mode = "missing" } } })
    G.Update(); assert(MOCK.Glow("ActionButton1") == "", "can't tell -> no glow")
    """

@test("aura: a buff without charges stays estimated as on when you're hit")
def _():
    """
    MOCK.buffs["Water Walking"] = { duration = 600, expirationTime = MOCK.now + 600 }
    S.HasBuff("Water Walking")
    MOCK.Combat(true); MOCK.now = MOCK.now + 1; MOCK.Hit()
    local has, how = S.HasBuff("Water Walking"); assert(has == true and how == "estimate")
    """

@test("aura: the Cooldown Manager answers exactly in combat")
def _():
    """
    MOCK.Combat(true); MOCK.cdmOn = true; MOCK.cdm[945] = true
    local has, how = S.HasBuff("Lightning Shield"); assert(has == true and how == "cdm")
    MOCK.cdm[945] = false
    has = S.HasBuff("Lightning Shield"); assert(has == false)
    """

# ---------------------------------------------------------------------------------------------
# Your debuffs on your target: from your casts, per target
# ---------------------------------------------------------------------------------------------
@test("debuff: per target (GUID): cast on A, switch to B (absent), back to A (still on)")
def _():
    """
    MOCK.Combat(true)
    local r = MOCK.Rule({ spell = "Flame Shock", auras = { { name = "", unit = "target", kind = "debuff", mode = "missing", mine = true, dur = 12 } } })
    MOCK.Cast(8050)
    local has, how = S.TargetDebuff("Flame Shock", true, 12); assert(has == true and how == "estimate")
    MOCK.target = "Creature-2"; MOCK.Fire("PLAYER_TARGET_CHANGED")
    has = S.TargetDebuff("Flame Shock", true, 12); assert(has == false, "nothing cast on B")
    assert(Eval(r) == R.TRUE, "refresh it on B")
    MOCK.target = "Creature-1"; MOCK.Fire("PLAYER_TARGET_CHANGED")
    has = S.TargetDebuff("Flame Shock", true, 12); assert(has == true, "A still has it (was absent before 1.16.0)")
    MOCK.now = MOCK.now + 13
    assert(S.TargetDebuff("Flame Shock", true, 12) == false, "ran out")
    """

@test("debuff: charges used up by other spells; GUID hidden -> UNKNOWN after a switch; combat end forgets")
def _():
    """
    MOCK.Combat(true)
    local r = MOCK.Rule({ spell = "Earth Shock", auras = { { name = "Stormstrike", unit = "target", kind = "debuff", mode = "present", mine = true, dur = 12, charges = 2, usedBy = "Lightning Bolt, Earth Shock" } } })
    MOCK.Cast(17364)
    assert(S.TargetDebuff("Stormstrike", true, 12) == true)
    MOCK.Cast(403); MOCK.Cast(8042)
    local has, how, d = S.TargetDebuff("Stormstrike", true, 12); assert(has == false and d:find("charges"), tostring(d))
    MOCK.guidHidden = true; MOCK.Cast(17364)
    assert(S.TargetDebuff("Stormstrike", true, 12) == true, "same target, GUID hidden: still followed")
    MOCK.Fire("PLAYER_TARGET_CHANGED")
    assert(S.TargetDebuff("Stormstrike", true, 12) == nil, "can't tell targets apart: unknown")
    MOCK.guidHidden = false; MOCK.Cast(17364); MOCK.Combat(false); MOCK.Combat(true)
    assert(S.TargetDebuff("Stormstrike", true, 12) == false, "forgotten after combat (no cast on it since)")
    """

# ---------------------------------------------------------------------------------------------
# Rule-level checks and evaluation
# ---------------------------------------------------------------------------------------------
@test("ready: a hidden cooldown flag -> GATED (open when off cooldown); readable on cooldown -> FALSE")
def _():
    """
    MOCK.cooldown = { isActive = MOCK.Secret(true), isOnGCD = MOCK.Secret(false) }
    local st, _, g = S.Ready("Lightning Bolt"); assert(st == R.GATED and g.kind == "bool" and g.invert, tostring(st))
    MOCK.cooldown = { isActive = true, isOnGCD = false }; assert(S.Ready("Lightning Bolt") == R.FALSE)
    MOCK.cooldown = { isActive = true, isOnGCD = true }; assert(S.Ready("Lightning Bolt") == R.TRUE, "just the GCD")
    MOCK.noCooldownInfo = true; assert(S.Ready("Lightning Bolt") == R.UNKNOWN, "was TRUE before 1.16.0")
    """

@test("usable / control: hidden -> GATED; an error -> ERROR and no glow")
def _():
    """
    wipe(NS.db.rules)
    MOCK.usable = MOCK.Secret(true); assert(S.Usable("Lightning Bolt") == R.GATED)
    MOCK.control = MOCK.Secret(true); assert(S.HasControl() == R.GATED, "was TRUE before 1.16.0")
    MOCK.usable, MOCK.control = true, true
    MOCK.usableError = true; assert(S.Usable("Lightning Bolt") == R.ERROR)
    local r = MOCK.Rule({ spell = "Lightning Bolt" })
    assert(Eval(r) == R.ERROR); G.Update(); assert(MOCK.Glow("ActionButton2") == "")
    """

@test("evaluate: an UNKNOWN row with a FALSE row -> FALSE; with TRUE rows -> UNKNOWN; OR with a TRUE group -> TRUE")
def _():
    """
    wipe(NS.db.rules)
    MOCK.Combat(true)
    local unknownRow = { name = "Clearcasting", unit = "player", kind = "buff", mode = "present", group = 1 }
    local falseRow = { name = "", unit = "player", kind = "instant", mode = "present", group = 1 }  -- 1.5 s cast: FALSE
    local trueRow = { name = "", unit = "player", kind = "instant", mode = "missing", group = 2 }
    local r = MOCK.Rule({ spell = "Lightning Bolt", auras = { unknownRow, falseRow } })
    assert(Eval(r) == R.FALSE)
    r.auras = { unknownRow, { name = "", unit = "player", kind = "instant", mode = "missing", group = 1 } }
    assert(Eval(r) == R.UNKNOWN)
    r.auras = { unknownRow, trueRow }; r.join = "or"
    assert(Eval(r) == R.TRUE, "one OR group holds")
    G.Update(); assert(MOCK.Glow("ActionButton2") == "glow")
    """

@test("evaluate: 'any one' group with two hidden health checks -> GATED, two layers (1.16.0: UNKNOWN)")
def _():
    """
    wipe(NS.db.rules)
    UnitHealth = function() return MOCK.Secret(50) end; UnitHealthMax = function() return MOCK.Secret(100) end
    UnitHealthPercent = function() return MOCK.Secret(1) end
    C_CurveUtil = { CreateCurve = function() return { SetType = function() end, AddPoint = function() end } end }
    Enum = { LuaCurveType = { Step = 1 } }
    local r = MOCK.Rule({ spell = "Lightning Bolt", groupModes = { "any" }, auras = {
      { kind = "health", unit = "player", op = "lt", pct = 40, group = 1 },
      { kind = "health", unit = "target", op = "lt", pct = 20, group = 1 } } })
    local st, _, set = Eval(r); assert(st == R.GATED and #set == 2, "the game decides either")
    G.Update(); local g, n = MOCK.Glow("ActionButton2"); assert(g == "gated" and n == 2, g .. n)
    r.auras[2] = nil
    G.Update(); g, n = MOCK.Glow("ActionButton2"); assert(g == "gated" and n == 1, "one layer again")
    """

@test("evaluate: OR of hidden flags - the layers open exactly when the OR holds, one at a time")
def _():
    """
    wipe(NS.db.rules)
    MOCK.Combat(true)
    -- (castable and in control) or in combat, each hidden: A = usable, B = control, C = combat
    MOCK.usable, MOCK.control, MOCK.inCombat = MOCK.Secret("A"), MOCK.Secret("B"), MOCK.Secret("C")
    local a = MOCK.Rule({ spell = "Purge", usable = true, control = true })
    local r = MOCK.Rule({ spell = "Lightning Bolt", usable = false, control = false, join = "or", auras = {
      { kind = "rule", rule = a.id, mode = "present", group = 1 },
      { kind = "rule", rule = MOCK.Rule({ spell = "Earth Shock", usable = false, control = false, combat = true }).id, mode = "present", group = 2 } } })
    local st, _, set = Eval(r); assert(st == R.GATED and #set == 2)
    G.Update()
    for m = 0, 7 do
      local A, B, C = m % 2 == 1, math.floor(m / 2) % 2 == 1, math.floor(m / 4) % 2 == 1
      local open = MOCK.OpenLayers("ActionButton2", { A = A, B = B, C = C })
      assert(open == (((A and B) or C) and 1 or 0), "A B C = " .. tostring(A) .. tostring(B) .. tostring(C) .. ": " .. open)
    end
    """

@test("spell rows (2.6.0): another spell usable / not usable (on cooldown, or not castable); hidden -> the layers open exactly then")
def _():
    """
    wipe(NS.db.rules)
    local row = { kind = "usable", name = "Flame Shock", mode = "missing" }
    local r = MOCK.Rule({ spell = "Lightning Bolt", usable = false, ready = false, auras = { row } })
    MOCK.usable, MOCK.cooldown = true, { isActive = true, isOnGCD = false }
    assert(Eval(r) == R.TRUE, "on cooldown: not usable")
    MOCK.cooldown = { isActive = true, isOnGCD = true }
    local st, why = Eval(r); assert(st == R.FALSE and why == "Flame Shock is usable", tostring(why))
    MOCK.usable = false
    assert(Eval(r) == R.TRUE, "not enough mana: not usable")
    row.mode = "present"
    st, why = Eval(r); assert(st == R.FALSE and why:find("^Flame Shock: not castable"), tostring(why))
    MOCK.usable, MOCK.cooldown = true, { isActive = false, isOnGCD = false }
    assert(Eval(r) == R.TRUE)
    row.name = ""
    assert(Eval(r) == R.TRUE, "blank: the rule's own spell")
    -- hidden in combat: not usable = (not castable) or (on cooldown)
    row.name, row.mode = "Flame Shock", "missing"
    MOCK.Combat(true)
    MOCK.usable, MOCK.cooldown = MOCK.Secret("U"), { isActive = MOCK.Secret("C"), isOnGCD = MOCK.Secret(false) }
    st = Eval(r); assert(st == R.GATED)
    G.Update()
    for m = 0, 3 do
      local U, C = m % 2 == 1, math.floor(m / 2) % 2 == 1
      local open = MOCK.OpenLayers("ActionButton2", { U = U, C = C })
      assert(open == (((not U) or C) and 1 or 0), "U C = " .. tostring(U) .. tostring(C) .. ": " .. open)
    end
    """

@test("spell rows (2.6.0): the rule editor shows one; sharing keeps it")
def _():
    """
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    wipe(NS.db.rules)
    local r = MOCK.Rule({ spell = "Earth Shock", auras = { { kind = "usable", name = "Flame Shock", mode = "missing" } } })
    NS.OpenOptions()
    NS.OpenRuleEditor(r)
    assert(_G.ProcThisRuleEditor._shown)
    _G.ProcThisRuleEditor:Hide()
    local back = assert(NS.Share.Import(NS.Share.Export(NS.db.rules)))
    local a = back[1].auras[1]
    assert(a.kind == "usable" and a.name == "Flame Shock" and a.mode == "missing")
    """

@test("target reaction (2.7.0): Friendly target / Enemy target rows hold only on that target; hidden -> can't tell; editor + sharing")
def _():
    """
    wipe(NS.db.rules)
    MOCK.target = "Creature-1"; MOCK.reaction = "enemy"
    UnitHealth = function() return 30 end; UnitHealthMax = function() return 100 end
    local row = { kind = "health", unit = "target", reaction = "friend", op = "lt", pct = 50, group = 1 }
    local r = MOCK.Rule({ spell = "Lightning Bolt", auras = { row } })
    local st, why = Eval(r); assert(st == R.FALSE and why == "your target isn't friendly", tostring(why))
    MOCK.reaction = "friend"
    assert(Eval(r) == R.TRUE, "friendly, at 30%")
    row.reaction = "enemy"
    st, why = Eval(r); assert(st == R.FALSE and why == "your target isn't an enemy", tostring(why))
    MOCK.reaction = nil
    st = Eval(r); assert(st == R.FALSE, "neither: a neutral you can't attack")
    row.reaction = nil
    assert(Eval(r) == R.TRUE, "plain Target: any target")
    -- a debuff row: missing on an enemy target, and not on a friendly one
    local d = { kind = "debuff", unit = "target", reaction = "enemy", name = "Flame Shock", mode = "missing", mine = true, group = 1 }
    r.auras = { d }
    MOCK.reaction = "enemy"
    assert(Eval(r) == R.TRUE, "missing on the enemy")
    MOCK.reaction = "friend"
    st, why = Eval(r); assert(st == R.FALSE and why == "your target isn't an enemy", tostring(why))
    MOCK.reaction = MOCK.Secret(true)
    st = Eval(r); assert(st == R.UNKNOWN, "hidden: can't tell")
    MOCK.reaction = "enemy"; MOCK.target = nil
    st, why = Eval(r); assert(st == R.FALSE and why == "no target")
    MOCK.target = "Creature-1"
    -- the editor shows it; sharing keeps it (and drops a bad one)
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    NS.OpenOptions(); NS.OpenRuleEditor(r)
    assert(_G.ProcThisRuleEditor._shown); _G.ProcThisRuleEditor:Hide()
    local back = assert(NS.Share.Import(NS.Share.Export(NS.db.rules)))
    assert(back[1].auras[1].reaction == "enemy" and back[1].auras[1].unit == "target")
    d.reaction = "bogus"
    back = NS.Share.Import(NS.Share.Export(NS.db.rules))
    assert(not back or not back[1] or back[1].auras[1] == nil or back[1].auras[1].reaction == nil, "a bad one isn't kept")
    MOCK.reaction = nil
    """

@test("several rules for one spell: both GATED -> both count (1.16.0: only the first); TRUE wins")
def _():
    """
    wipe(NS.db.rules)
    MOCK.Combat(true)
    MOCK.Rule({ spell = "Lightning Bolt", auras = { { name = "Clearcasting", unit = "player", kind = "buff", mode = "present" } } })
    G.Update(); assert(MOCK.Glow("ActionButton2") == "", "unknown only")
    MOCK.usable, MOCK.control = MOCK.Secret("U"), MOCK.Secret("K")
    local r1 = MOCK.Rule({ spell = "Lightning Bolt", control = false })     -- castable (hidden)
    local r2 = MOCK.Rule({ spell = "Lightning Bolt", usable = false })      -- in control (hidden)
    G.Update()
    assert(MOCK.OpenLayers("ActionButton2", { U = true, K = false }) == 1, "the first rule")
    assert(MOCK.OpenLayers("ActionButton2", { U = false, K = true }) == 1, "the second rule (1.16.0: no glow)")
    assert(MOCK.OpenLayers("ActionButton2", { U = true, K = true }) == 1, "both: one layer only")
    assert(MOCK.OpenLayers("ActionButton2", { U = false, K = false }) == 0)
    MOCK.usable = true
    G.Update(); local g, n = MOCK.Glow("ActionButton2"); assert(g == "glow" and n == 1, "a plain yes wins")
    """

@test("dependencies: active / inactive; hidden -> the opposite gate; UNKNOWN propagates both ways")
def _():
    """
    wipe(NS.db.rules)
    local a = MOCK.Rule({ spell = "Lightning Shield" })
    local b = MOCK.Rule({ spell = "Lightning Bolt", auras = { { kind = "rule", rule = a.id, mode = "present" } } })
    assert(Eval(b) == R.TRUE)
    b.auras[1].mode = "missing"; assert(Eval(b) == R.FALSE)
    MOCK.usable = MOCK.Secret("U")
    local st, _, set = Eval(b)
    assert(st == R.GATED and #set == 1 and set[1][1].invert, "inactive = the hidden 'usable' flipped")
    MOCK.usable = true
    a.auras = { { name = "Clearcasting", unit = "player", kind = "buff", mode = "present" } }
    MOCK.Combat(true)
    b.auras[1].mode = "present"
    assert(Eval(b) == R.UNKNOWN, "depends on a rule that can't be told")
    b.auras[1].mode = "missing"
    assert(Eval(b) == R.UNKNOWN, "and its opposite can't be told either")
    """

@test("dependencies: a rule used by several others is worked out once per pass")
def _():
    """
    wipe(NS.db.rules)
    local base = MOCK.Rule({ spell = "Lightning Shield" })
    for _, sp in ipairs({ "Lightning Bolt", "Earth Shock", "Flame Shock" }) do
      MOCK.Rule({ spell = sp, auras = { { kind = "rule", rule = base.id, mode = "present" } } })
    end
    local calls, real = 0, C_Spell.IsSpellUsable
    C_Spell.IsSpellUsable = function(n) if n == "Lightning Shield" then calls = calls + 1 end return real(n) end
    G.Update()
    assert(calls == 1, "Lightning Shield's rule read " .. calls .. " times")
    C_Spell.IsSpellUsable = real
    """

@test("dependencies: a loop names its rules; the rule picker leaves out rules that would make one")
def _():
    """
    wipe(NS.db.rules)
    local a = MOCK.Rule({ spell = "Lightning Shield" })
    local b = MOCK.Rule({ spell = "Lightning Bolt", auras = { { kind = "rule", rule = a.id, mode = "present" } } })
    local c = MOCK.Rule({ spell = "Earth Shock", auras = { { kind = "rule", rule = b.id, mode = "present" } } })
    assert(NS.DependsOn(c, a) and not NS.DependsOn(a, c), "c needs a (through b)")
    a.auras = { { kind = "rule", rule = c.id, mode = "present" } }
    local st, why = Eval(a)
    assert(st == R.ERROR and why:find("Lightning Shield > Earth Shock > Lightning Bolt > Lightning Shield", 1, true), why)
    G.Update(); assert(MOCK.Glow("ActionButton1") == "", "no glow")
    """

@test("too many hidden checks -> UNKNOWN with a reason (no glow)")
def _():
    """
    wipe(NS.db.rules)
    MOCK.usable, MOCK.control, MOCK.inCombat = MOCK.Secret(true), MOCK.Secret(true), MOCK.Secret(true)
    MOCK.cooldown = { isActive = MOCK.Secret(false) }
    UnitHealth = function() return MOCK.Secret(50) end; UnitHealthMax = function() return MOCK.Secret(100) end
    UnitHealthPercent = function() return MOCK.Secret(1) end
    C_CurveUtil = { CreateCurve = function() return { SetType = function() end, AddPoint = function() end } end }
    Enum = { LuaCurveType = { Step = 1 } }
    local r = MOCK.Rule({ spell = "Lightning Bolt", combat = true, auras = {
      { kind = "health", unit = "player", op = "lt", pct = 40 }, { kind = "health", unit = "target", op = "lt", pct = 40 },
      { kind = "health", unit = "player", op = "gt", pct = 10 } } })
    local st, why = Eval(r); assert(st == R.UNKNOWN and why:find("too many"), tostring(why))
    G.Update(); assert(MOCK.Glow("ActionButton2") == "")
    """

# ---------------------------------------------------------------------------------------------
# Milestone 3: the compatibility layer, durations, where casts went, macros
# ---------------------------------------------------------------------------------------------
@test("compat: a missing function -> nil (UNKNOWN), an older form is used when the newer one is missing")
def _():
    """
    local API = NS.API
    assert(API.Call("ItemUsable", 1) == nil, "no C_Item.IsUsableItem / IsUsableItem in the mock")
    assert(S.Usable("Hearthstone", 6948) == R.UNKNOWN)
    local newer = C_Spell.IsSpellUsable
    C_Spell.IsSpellUsable = nil; IsUsableSpell = function() return false end
    assert(S.Usable("Lightning Bolt") == R.FALSE, "the older global answers")
    C_Spell.IsSpellUsable = newer
    local ok, msg = API.Call("SpellUsable", "x"); assert(ok == true)
    MOCK.usableError = true; ok = API.Call("SpellUsable", "x"); assert(ok == false, "an error is false, not nil")
    local report = table.concat(API.Report(), " | ")
    assert(report:find("SpellUsable: C_Spell.IsSpellUsable", 1, true) and report:find("ItemUsable: .*not on this client"), report)
    """

SAVED_DUR = '''
ProcThisDB = { chars = { ["Tester-Realm"] = { rules = {}, durations = { ["Lightning Shield"] = 600 }, charged = {} } } }
'''

@test("durations: kept from an earlier session - a cast in combat right after login is an estimate", saved=SAVED_DUR)
def _():
    """
    MOCK.Combat(true); MOCK.now = MOCK.now + 1; MOCK.Cast(945)
    local has, how, d = S.HasBuff("Lightning Shield", true)
    assert(has == true and how == "estimate" and d:find("lasts 600 s)", 1, true), tostring(d))
    """

@test("durations: a read is kept in the character's saved variables")
def _():
    """
    MOCK.buffs["Lightning Shield"] = { duration = 600, expirationTime = MOCK.now + 600, applications = 3 }
    S.HasBuff("Lightning Shield")
    assert(NS.char.durations["Lightning Shield"] == 600 and NS.char.charged["Lightning Shield"] == true)
    """

@test("durations: never seen -> from the spell's tooltip (labelled); a learned one comes first")
def _():
    """
    C_Spell.GetSpellDescription = function(id)
      if id == 945 then return "Surrounds the caster with balls of lightning. Each ball deals 13 Nature damage. Lasts 10 min." end
      if id == 8050 then return "Instantly sears the target with fire, causing 25 Fire damage immediately and 28 Fire damage over 12 sec." end
      return ""
    end
    MOCK.Combat(true); MOCK.Cast(945)
    local has, how, d = S.HasBuff("Lightning Shield", true)
    assert(has == true and how == "estimate" and d:find("lasts 600 s, from its tooltip", 1, true), tostring(d))
    MOCK.Rule({ spell = "Earth Shock", auras = { { name = "Flame Shock", unit = "target", kind = "debuff", mode = "missing", mine = true } } })
    MOCK.Cast(8050)
    local _, _, d2 = S.TargetDebuff("Flame Shock", true, 0)
    assert(d2:find("lasts 12 s, from its tooltip", 1, true), d2)
    NS.char.durations["Flame Shock"] = 15
    _, _, d2 = S.TargetDebuff("Flame Shock", true, 0); assert(d2:find("lasts 15 s)", 1, true), d2)
    assert(S.TooltipDuration("Purge") == nil, "no text: nothing")
    """

@test("where casts went: a mouseover / focus cast isn't put on your target; a switch mid-cast keeps the first target")
def _():
    """
    MOCK.Combat(true)
    MOCK.Rule({ spell = "Earth Shock", auras = { { name = "Flame Shock", unit = "target", kind = "debuff", mode = "missing", mine = true, dur = 12 } } })
    MOCK.Sent(8050, "Other Mob", "g1"); MOCK.Done(8050, "g1")
    local has, _, d = S.TargetDebuff("Flame Shock", true, 12)
    assert(has == false and d:find("haven't cast"), "went to another unit (1.17.0: counted on your target)")
    MOCK.Sent(8050, "Mob", "g2")
    MOCK.target, MOCK.targetName = "Creature-2", "Other"; MOCK.Fire("PLAYER_TARGET_CHANGED")
    MOCK.Done(8050, "g2")
    assert(S.TargetDebuff("Flame Shock", true, 12) == false, "not on the target you switched to")
    MOCK.target, MOCK.targetName = "Creature-1", "Mob"; MOCK.Fire("PLAYER_TARGET_CHANGED")
    assert(S.TargetDebuff("Flame Shock", true, 12) == true, "on the one it was cast at")
    MOCK.Sent(8050, "Mob-OtherRealm", "g3"); MOCK.Done(8050, "g3")
    assert(S.TargetDebuff("Flame Shock", true, 12) == true, "a realm after the name is the same unit")
    """

@test("where casts went: a buff cast on someone else isn't counted as on you")
def _():
    """
    NS.char.durations = { ["Lightning Shield"] = 600 }
    MOCK.Combat(true)
    MOCK.Sent(945, "Friend", "g1"); MOCK.Done(945, "g1")
    assert(S.HasBuff("Lightning Shield", true) == nil, "not counted as on you (1.17.0: on you)")
    MOCK.Sent(945, "", "g2"); MOCK.Done(945, "g2")
    assert(S.HasBuff("Lightning Shield", true) == true, "a self cast")
    """

@test("macros: a modifier change updates at once; /pt buttons shows what a macro reads as")
def _():
    """
    assert(MOCK.events.MODIFIER_STATE_CHANGED, "registered")
    MOCK.slots[3] = { "macro", 403, "spell" }; MOCK.Fire("ACTIONBAR_SLOT_CHANGED", 3)
    local report = table.concat(G.ButtonReport(), " | ")
    assert(report:find("ActionButton3 (slot 3): macro -> Lightning Bolt", 1, true), report)
    assert(report:find("ActionButton1 (slot 1): spell Lightning Shield |cff60ff60(has a rule)", 1, true), report)
    MOCK.slots[3] = { "macro", 999, "" }; MOCK.Fire("ACTIONBAR_SLOT_CHANGED", 3)
    report = table.concat(G.ButtonReport(), " | ")
    assert(report:find("nothing Proc This! can read", 1, true), report)
    """

# ---------------------------------------------------------------------------------------------
# Milestone 4: button providers, rendering, performance
# ---------------------------------------------------------------------------------------------
@test("buttons: a LibActionButton bar glows; a button that drops out of the list loses its glow")
def _():
    """
    -- a LibActionButton-1.0 bar (Bartender4, ElvUI): its button for action slot 2 (Lightning Bolt)
    LABBTN = MOCK.obj("BT4Button2"); LABBTN._state_type = "action"; LABBTN._state_action = 2
    LAB = { buttonRegistry = { [LABBTN] = true } }
    LibStub = { GetLibrary = function(_, name) if name == "LibActionButton-1.0" then return LAB end end }
    NS.Buttons.Rescan()
    wipe(NS.db.rules)
    MOCK.Rule({ spell = "Lightning Bolt" })
    G.Update()
    assert(MOCK.Glow("BT4Button2") == "glow", "LibActionButton's button glows")
    assert(MOCK.Glow("ActionButton2") == "glow", "and Blizzard's")
    local report = G.ButtonReport()[1]
    assert(report:find("Blizzard 6", 1, true) and report:find("LibActionButton 1", 1, true) and report:find("EllesmereUI not loaded", 1, true), report)
    LAB.buttonRegistry[LABBTN] = nil
    MOCK.now = MOCK.now + 6; G.Update()
    assert(MOCK.Glow("BT4Button2") == "", "dropped: glow off")
    """

@test("performance: rules whose spell isn't on a shown button aren't worked out")
def _():
    """
    wipe(NS.db.rules)
    MOCK.Rule({ spell = "Purge" })                            -- not on any bar
    MOCK.Rule({ spell = "Lightning Bolt" })
    local calls, real = {}, C_Spell.IsSpellUsable
    C_Spell.IsSpellUsable = function(n) calls[n] = (calls[n] or 0) + 1 return real(n) end
    G.PerfReport()
    G.Update()
    assert(not calls["Purge"] and calls["Lightning Bolt"] == 1, "Purge read " .. tostring(calls["Purge"]))
    ActionButton2._shown = false; G.Update()                  -- its button hidden (a bar page, a hidden bar)
    assert(calls["Lightning Bolt"] == 1, "not read while its button is hidden")
    ActionButton2._shown = true
    local lines = G.PerfReport()
    assert(lines[1]:find("^2 updates") and lines[2]:find("0.5 rules worked out, 1.5 skipped", 1, true), lines[1] .. " / " .. lines[2])
    C_Spell.IsSpellUsable = real
    """

@test("performance: the safety tick runs 4 a second in combat, once a second out of combat")
def _():
    """
    local n, real = 0, G.Update
    G.Update = function() n = n + 1; real() end
    real()                                                     -- (an update just happened)
    for _ = 1, 4 do MOCK.now = MOCK.now + 0.25; G.Tick() end
    assert(n == 1, "out of combat: once in a second, " .. n)
    MOCK.Combat(true); n = 0
    for _ = 1, 4 do MOCK.now = MOCK.now + 0.25; G.Tick() end
    assert(n == 4, "in combat: every tick, " .. n)
    assert(MOCK.events.BAG_UPDATE_COOLDOWN, "item cooldowns have their event")
    G.Update = real
    """

@test("rendering: a glowing button's look is set once, not on every update; a restyle sets it again")
def _():
    """
    wipe(NS.db.rules)
    MOCK.Rule({ spell = "Lightning Bolt", color = "custom", colorCustom = { 0, 1, 1 } })
    G.Update(); local after1 = MOCK.tints or 0
    assert(after1 > 0, "tinted when it starts")
    G.Update(); G.Update()
    assert((MOCK.tints or 0) == after1, "not again while it glows")
    G.Restyle()
    assert((MOCK.tints or 0) > after1, "a restyle sets the look again")
    """

# ---------------------------------------------------------------------------------------------
# Milestone 5: sharing, templates, priority, no target
# ---------------------------------------------------------------------------------------------
@test("share: export -> import gives the same rules (item links, colours, groups); Rule rows follow the copies")
def _():
    """
    wipe(NS.db.rules)
    local a = MOCK.Rule({ spell = "|cffffffff|Hitem:6948::::::::60:::::|h[Hearthstone]|h|r", color = "custom",
      colorCustom = { 0.25, 0.5, 1 }, scale = 1.2, alpha = 0.8, join = "or", groupModes = { "all", "any" },
      auras = { { name = "Clearcasting", unit = "player", kind = "buff", mode = "missing", group = 1 },
                { kind = "health", unit = "target", op = "le", pct = 35, group = 2 } } })
    local b = MOCK.Rule({ spell = "Earth Shock", auras = { { kind = "rule", rule = a.id, mode = "present" } } })
    local text = NS.Share.Export(NS.db.rules)
    assert(text:sub(1, 4) == "PT1:" and not text:find("|", 1, true), "no raw | in the text")
    local rules = assert(NS.Share.Import(text))
    assert(#rules == 2 and rules[1].spell == a.spell and rules[1].colorCustom[3] == 1 and rules[1].scale == 1.2)
    assert(rules[1].groupModes[2] == "any" and rules[1].join == "or" and rules[1].auras[2].op == "le" and rules[1].auras[2].pct == 35)
    local n = NS.AddRuleCopies(rules)
    assert(n == 2 and #NS.db.rules == 4)
    local ca, cb = NS.db.rules[3], NS.db.rules[4]
    assert(ca.id ~= a.id and cb.auras[1].rule == ca.id, "the copy's Rule row points at the copy")
    local one = assert(NS.Share.Import(NS.Share.Export(NS.db.rules, b)))
    assert(#one == 2, "a rule exports with the rules it uses: " .. #one)
    """

@test("share: import never runs the text; bad text is refused; unknown fields and bad values are dropped")
def _():
    """
    local r, err = NS.Share.Import("hello"); assert(not r and err:find("isn't Proc This!"), err)
    r, err = NS.Share.Import("PT1:{os.exit()}"); assert(not r and err:find("damaged"), err)
    r, err = NS.Share.Import('PT1:{{spell="x";'); assert(not r, "unfinished")
    r, err = NS.Share.Import("PT1:" .. string.rep("{", 20) .. string.rep("}", 20)); assert(not r and err:find("deep"), err)
    r = assert(NS.Share.Import('PT1:{{spell="Purge";alpha=5;evil="x";enabled="yes";auras={{kind="nope";unit="target";pct=50;};};};}'))
    assert(r[1].spell == "Purge" and r[1].alpha == 1 and r[1].evil == nil and r[1].enabled == true, "defaults for bad values")
    assert(r[1].auras[1].kind == "buff" and r[1].auras[1].unit == "target" and r[1].auras[1].pct == 50)
    assert(select(2, NS.Share.Import("PT1:{}")):find("no rules"))
    """

@test("templates, duplicate and priority: the higher rule's look comes first")
def _():
    """
    wipe(NS.db.rules)
    local t = NS.NewRule("debuffMissing")
    assert(t.combat and t.auras[1].kind == "debuff" and t.auras[1].unit == "target" and t.auras[1].mine and t.auras[1].dur == 0)
    assert(#NS.NewRule().auras == 0 and NS.NewRule().id ~= NS.NewRule().id)
    MOCK.Combat(true)
    MOCK.usable, MOCK.control = MOCK.Secret("U"), MOCK.Secret("K")
    local r1 = MOCK.Rule({ spell = "Lightning Bolt", control = false, color = "red" })
    local i = NS.DuplicateRule(1)
    local r2 = NS.db.rules[i]
    assert(i == 2 and r2.id ~= r1.id and r2.color == "red")
    r2.usable, r2.control, r2.color = false, true, "blue"
    G.Update()
    assert(ActionButton2.SG_Layers[1].styled == r1, "the higher rule is the first layer")
    assert(NS.MoveRule(2, -1) == 1 and NS.db.rules[1] == r2)
    G.Restyle()
    assert(ActionButton2.SG_Layers[1].styled == r2, "moved up: now first")
    assert(NS.MoveRule(1, -1) == 1, "already at the top")
    """

@test("no target: a target buff / debuff row doesn't hold, 'missing' included (before: glowed)")
def _():
    """
    wipe(NS.db.rules)
    MOCK.Rule({ spell = "Flame Shock", auras = { { name = "Flame Shock", unit = "target", kind = "debuff", mode = "missing", mine = true } } })
    MOCK.target = nil
    G.Update(); assert(MOCK.Glow("ActionButton3") == "", "nothing targeted: no glow")
    local st, why = Eval(NS.db.rules[1]); assert(st == R.FALSE and why == "no target", tostring(why))
    MOCK.target = "Creature-1"
    G.Update(); assert(MOCK.Glow("ActionButton3") == "glow", "a target without it: glows")
    """

# ---------------------------------------------------------------------------------------------
# Milestone 6: diagnostics
# ---------------------------------------------------------------------------------------------
@test("diagnostics: an error while working a rule out is caught, shown as ERROR and kept for /pt report")
def _():
    """
    wipe(NS.db.rules)
    MOCK.Rule({ spell = "Lightning Bolt" })
    local real = S.Usable
    S.Usable = function() error("boom") end
    G.Update(); G.Update()
    assert(MOCK.Glow("ActionButton2") == "", "no glow")
    local e = G.errors[#G.errors]
    assert(e and e.where == "Lightning Bolt" and e.msg:find("boom") and e.n == 2, "kept once, counted twice")
    S.Usable = real
    """

@test("diagnostics: /pt debug prints each rule's status change; /pt report gathers everything in one text")
def _():
    """
    wipe(NS.db.rules)
    MOCK.Rule({ spell = "Lightning Bolt" })
    MOCK.Rule({ spell = "Purge" })
    G.Update()
    SlashCmdList.PROCTHIS("debug")
    MOCK.usable = false; G.Update()
    local said = table.concat(PRINTS, " / ")
    assert(said:find("Lightning Bolt: glowing > not glowing (not castable", 1, true), said)
    SlashCmdList.PROCTHIS("debug"); MOCK.usable = true
    SlashCmdList.PROCTHIS("report")
    local text = NS.ShowBugReport().line
    assert(text, "report made: " .. table.concat(PRINTS, " / "))
    assert(text:find("rule 1 Lightning Bolt: true", 1, true) and text:find("rule 2 Purge", 1, true)
      and text:find("not on a shown button", 1, true), text)
    assert(text:find("errors caught: none", 1, true) and text:find("rules: PT1:", 1, true), text)
    assert(text:find("game functions: missing", 1, true), "the mock lacks some")
    """

@test("diagnostics: /pt report and the title bar's button open the bug report window: the form's link, the report, counters")
def _():
    """
    wipe(NS.db.rules)
    MOCK.Rule({ spell = "Lightning Bolt" })
    SlashCmdList.PROCTHIS("report")
    local w = NS.ShowBugReport()
    assert(w._shown and w.url:find("Proc-This-Custom-Procs/issues/new?template=bug_report.yml", 1, true), w.url)
    assert(w.lineBox._text and w.lineBox._text:find("rule 1 Lightning Bolt", 1, true), tostring(w.lineBox._text))
    assert(w.stats[1].text._text:find("Rules: |cffffffff1 (1 on)", 1, true), w.stats[1].text._text)
    NS.ShowBugReport("idea"); assert(w.url:find("feature_request", 1, true))
    w:Hide(); NS.OpenShare(); assert(_G.ProcThisShare._shown and _G.ProcThisShare.box._text == "", "Share opens empty")
    """

# ---------------------------------------------------------------------------------------------
# Saved variables
# ---------------------------------------------------------------------------------------------
SAVED_OLD = '''
ProcThisDB = { nextRuleId = 5, chars = { ["Tester-Realm"] = { rules = {
  { id = 3, enabled = true, spell = "Lightning Shield", buff = "missing" },
  { id = 3, enabled = true, spell = "Earth Shock", tdebuff = "present", tdebuffName = "Stormstrike", tdebuffCharges = 2 },
} } } }
'''

@test("saved variables: old rule formats migrate; duplicate ids are fixed; other ids kept", saved=SAVED_OLD)
def _():
    """
    local rules = NS.db.rules
    assert(#rules == 2)
    assert(rules[1].id == 3, "the first keeps its id")
    assert(rules[2].id ~= 3 and rules[2].id > 5, "a duplicate gets a new one: " .. tostring(rules[2].id))
    local a1 = rules[1].auras[1]
    assert(a1.kind == "buff" and a1.mode == "missing" and a1.unit == "player")
    local a2 = rules[2].auras[1]
    assert(a2.kind == "debuff" and a2.unit == "target" and a2.name == "Stormstrike" and a2.charges == 2)
    assert(rules[1].buff == nil and rules[2].tdebuff == nil, "old fields dropped")
    """

@test("saved variables: a fresh character starts with the example rule (Lightning Shield)")
def _():
    """
    assert(#NS.db.rules == 1 and NS.db.rules[1].spell == "Lightning Shield", tostring(#NS.db.rules))
    assert(NS.db.rules[1].id ~= nil)
    """

@test("settings window (2.2.0): the game's Settings design; the rules list, the editor in its own window, settings and help; Use for all rules asks first")
def _():
    """
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    local printed
    local p0 = NS.Print; NS.Print = function(m) printed = m end
    local w = NS.OpenOptions()
    NS.Print = p0
    assert(w and w.index and w._shown, tostring(printed))
    local where = {}
    for _, e in ipairs(w.index) do where[e.label] = e.page end
    assert(where["Your rules"] == 1 and where["Copy from"] == 3 and where["Commands"] == 4, "pages")
    assert(where["On your bars"] == 2, "rotations page")
    w.Refresh()
    for i = 1, 4 do w.Select(i) end
    -- the rule editor: its own window
    NS.OpenRuleEditor()
    assert(_G.ProcThisRuleEditor and _G.ProcThisRuleEditor._shown, "editor window")
    _G.ProcThisRuleEditor._scripts.OnUpdate(_G.ProcThisRuleEditor, 1)
    w._scripts.OnShow(w)
    w._scripts.OnUpdate(w, 1)
    -- a second rule, edited and given the first one's look (it asks first: the old button had no question to ask)
    NS.db.rules[2] = NS.NewRule(); NS.db.rules[2].spell = "Healing Wave"
    NS.UI.Confirm("ProcThisConfirm", "q?", function() NS.confirmed = true end)
    assert(_G.ProcThisConfirm and _G.ProcThisConfirm._shown, "asks")
    NS.OpenShare(); assert(_G.ProcThisShare._shown)
    """

# ---------------------------------------------------------------------------------------------
# The Cooldown Manager check (2.3.0)
# ---------------------------------------------------------------------------------------------
@test("check (2.3.0): the Cooldown Manager off: a window says so, even with no rules")
def _():
    """
    MOCK.cdmOn = false
    local C = NS.Check
    local p = C.Problems()
    assert(p and p.on == false, "off is a problem")
    assert(C.Run() == "window")
    assert(_G.ProcThisCheck and _G.ProcThisCheck._shown, "the window")
    assert(C.Text(p):find("is off", 1, true), C.Text(p))
    """

@test("check (2.3.0): on, the rules' untracked buffs and debuffs are named; tracked, instant and others' auras aren't")
def _():
    """
    MOCK.cdmOn = true
    MOCK.cdm[945] = false   -- (Lightning Shield: tracked, not active now)
    MOCK.Rule({ spell = "Lightning Bolt", auras = {
      { name = "Lightning Shield", unit = "player", kind = "buff" },
      { name = "Stormstrike", unit = "target", kind = "debuff" },
      { name = "Curse of Agony", unit = "target", kind = "debuff", mine = false },
      { name = "Lightning Bolt", kind = "instant" },
      { kind = "health", unit = "target", op = "lt", pct = 20 } } })
    MOCK.Rule({ spell = "Earth Shock", enabled = false, auras = { { name = "Flame Shock", unit = "target", kind = "debuff" } } })
    local u = NS.Check.Untracked()
    assert(#u == 1 and u[1].aura == "Stormstrike", "only Stormstrike: " .. tostring(u[1] and u[1].aura) .. " / " .. #u)
    local p = NS.Check.Problems()
    assert(NS.Check.Text(p):find("Not tracked:|r Stormstrike", 1, true), NS.Check.Text(p))
    MOCK.cdm[17364] = false
    assert(NS.Check.Problems() == nil, "all tracked: nothing")
    assert(NS.Check.Run() == nil, "no window when all is set")
    """

@test("check (2.3.0): 'Don't show this again' gives a chat line; /pt check opens the window any time")
def _():
    """
    MOCK.cdmOn = false
    NS.db.cdmCheck.chat = true
    PRINTS = {}
    assert(NS.Check.Run() == "chat")
    assert(table.concat(PRINTS, " "):find("Cooldown Manager is off", 1, true), table.concat(PRINTS, " "))
    MOCK.cdmOn = true
    for i = #NS.db.rules, 1, -1 do NS.db.rules[i] = nil end   -- (no rules: nothing to track)
    SlashCmdList.PROCTHIS("check")
    assert(_G.ProcThisCheck._shown, "opened")
    assert(NS.Check.Text(NS.Check.Problems()):find("All set", 1, true))
    """

# ---------------------------------------------------------------------------------------------
# Rule names and ranks (2.4.0)
# ---------------------------------------------------------------------------------------------
@test("ranks (2.4.0): a rule for one rank glows only that rank's buttons; Any rank glows every one")
def _():
    """
    wipe(NS.db.rules)
    assert(NS.SpellRank(8042) == 6 and NS.SpellRank(8045) == 2 and NS.SpellRank(17364) == nil)
    assert(NS.MaxRank("Earth Shock") == 6, "your highest rank")
    local low = MOCK.Rule({ spell = "Earth Shock", rank = 2 })
    G.ForgetSlots(); G.Update()
    local st, why = Eval(low)
    assert(MOCK.Glow("ActionButton6") == "glow", "rank 2's button: " .. tostring(st) .. " " .. tostring(why))
    assert(MOCK.Glow("ActionButton4") == "", "not rank 6's")
    assert(G.CountButtons(low) == 1)
    low.rank = nil
    G.Update()
    assert(MOCK.Glow("ActionButton6") == "glow" and MOCK.Glow("ActionButton4") == "glow", "any rank: both")
    low.rank = 5
    G.Update()
    assert(MOCK.Glow("ActionButton6") == "" and MOCK.Glow("ActionButton4") == "", "rank 5 isn't on a bar: nothing")
    assert(G.CountButtons(low) == 0)
    """

@test("ranks (2.4.0): two rules, two ranks of one spell, each with its own conditions")
def _():
    """
    wipe(NS.db.rules)
    MOCK.buffs["Clearcasting"] = { duration = 0, expirationTime = 0 }
    MOCK.Rule({ spell = "Earth Shock", rank = 6, auras = { { name = "Clearcasting", unit = "player", kind = "buff", mode = "present" } } })
    MOCK.Rule({ spell = "Earth Shock", rank = 2, auras = { { name = "Clearcasting", unit = "player", kind = "buff", mode = "missing" } } })
    G.ForgetSlots(); G.Update()
    assert(MOCK.Glow("ActionButton4") == "glow" and MOCK.Glow("ActionButton6") == "", "Clearcasting: rank 6")
    MOCK.buffs["Clearcasting"] = nil
    G.Update()
    assert(MOCK.Glow("ActionButton6") == "glow" and MOCK.Glow("ActionButton4") == "", "no Clearcasting: rank 2")
    """

@test("ranks (2.4.0): Castable is checked for the rule's rank (its own mana cost), not your highest")
def _():
    """
    wipe(NS.db.rules)
    local asked
    local was = C_Spell.IsSpellUsable
    C_Spell.IsSpellUsable = function(s) asked = s; return s == 8045 end   -- (enough mana for rank 2 only)
    local r = MOCK.Rule({ spell = "Earth Shock", rank = 2, usable = true })
    G.ForgetSlots(); G.Update()
    assert(asked == 8045, "rank 2's own spell: " .. tostring(asked))
    assert(MOCK.Glow("ActionButton6") == "glow")
    C_Spell.IsSpellUsable = was
    """

@test("max rank (2.4.2): glows your highest rank's buttons, and follows when you learn a new one")
def _():
    """
    wipe(NS.db.rules)
    local r = MOCK.Rule({ spell = "Earth Shock", rank = "max" })
    G.ForgetSlots(); G.Update()
    assert(NS.RuleRank(r) == 6, "your highest now")
    assert(MOCK.Glow("ActionButton4") == "glow" and MOCK.Glow("ActionButton6") == "", "rank 6's button only")
    assert(NS.RuleLabel(r) == "Earth Shock (Max rank)", NS.RuleLabel(r))
    -- a new rank learned (rank 7), put on the bars where rank 2 was: the rule follows
    MOCK.spells[10414] = "Earth Shock"; MOCK.ranks[10414] = 7; MOCK.slots[6] = { "spell", 10414 }
    G.ForgetSlots(); G.Update()
    assert(NS.RuleRank(r) == 7 and MOCK.Glow("ActionButton6") == "glow" and MOCK.Glow("ActionButton4") == "", "now rank 7's")
    MOCK.spells[10414], MOCK.ranks[10414], MOCK.slots[6] = nil, nil, { "spell", 8045 }
    -- a spell without ranks: every button, as Any rank
    local s = MOCK.Rule({ spell = "Stormstrike", rank = "max" })
    assert(NS.RuleRank(s) == nil)
    G.ForgetSlots(); G.Update()
    assert(MOCK.Glow("ActionButton5") == "glow")
    -- shared with it
    local back = NS.Share.Import(NS.Share.Export({ r }))
    assert(back and back[1].rank == "max", "max rank goes with a shared rule")
    """

@test("names (2.4.0): a rule's own name; else its spell and rank, numbered only when that's ambiguous")
def _():
    """
    wipe(NS.db.rules)
    local a = MOCK.Rule({ spell = "Earth Shock", rank = 6 })
    local b = MOCK.Rule({ spell = "Earth Shock", rank = 2 })
    assert(NS.RuleLabel(a) == "Earth Shock (Rank 6)" and NS.RuleLabel(b) == "Earth Shock (Rank 2)", NS.RuleLabel(a))
    local c = MOCK.Rule({ spell = "Earth Shock", rank = 2 })
    assert(NS.RuleLabel(c) == "Earth Shock (Rank 2) #3", NS.RuleLabel(c))
    c.label = "  Low shock for mana  "
    assert(NS.RuleLabel(c) == "Low shock for mana")
    assert(NS.RuleLabel(b) == "Earth Shock (Rank 2)", "no longer ambiguous")
    local d = MOCK.Rule({ spell = "Lightning Bolt" })
    assert(NS.RuleLabel(d) == "Lightning Bolt")
    """

@test("share (2.4.0): a rule's name and rank go with it, and come back")
def _():
    """
    wipe(NS.db.rules)
    MOCK.Rule({ spell = "Earth Shock", rank = 2, label = "Low shock" })
    local text = NS.Share.Export({ NS.db.rules[1] })
    local rules = NS.Share.Import(text)
    assert(rules and rules[1] and rules[1].rank == 2 and rules[1].label == "Low shock", tostring(text))
    """

@test("templates (2.4.1): each label is short enough for its button, and says what it does in the tooltip")
def _():
    """
    for _, t in ipairs(NS.TEMPLATES) do
      assert(#t[2] <= 16, t[2] .. ": too long for its button")
      assert(type(t[4]) == "string" and t[4] ~= "", t[1] .. ": what it does")
    end
    """

@test("editor (2.4.0): Rule name and Rank (Any, then each rank you have); a new spell resets the rank")
def _():
    """
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    wipe(NS.db.rules)
    local r = MOCK.Rule({ spell = "Earth Shock" })
    NS.OpenOptions()
    NS.OpenRuleEditor()
    """

@test("apply (2.4.1): + Add rule opens a draft; Cancel adds nothing, Apply adds it; editing a rule changes it only on Apply")
def _():
    """
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    wipe(NS.db.rules)
    MOCK.Rule({ spell = "Lightning Bolt" })
    NS.OpenOptions()
    local ed = function() return _G.ProcThisRuleEditor end
    -- a new rule, nothing typed, closed: nothing added
    local r = NS.NewRule()
    NS.OpenRuleEditor(r)
    assert(ed()._shown and #NS.db.rules == 1, "not added while it's a draft")
    assert(#NS.Glow.Rules() == 2 and NS.Glow.Rules()[2] == r, "your bars follow the draft meanwhile")
    ed():Hide()
    assert(#NS.db.rules == 1 and NS.Glow.preview == nil, "Cancel: nothing added")
    -- a new rule, applied
    local r2 = NS.NewRule(); r2.spell = "Earth Shock"
    NS.OpenRuleEditor(r2)
    ed().apply._scripts.OnClick(ed().apply, "LeftButton")
    assert(#NS.db.rules == 2 and NS.db.rules[2].spell == "Earth Shock" and not ed()._shown, "Apply: added")
    -- an existing rule: edited on a copy
    NS.OpenRuleEditor()
    assert(#NS.Glow.Rules() == 2, "the draft takes its rule's place, not one more")
    NS.Glow.preview.spell = "Flame Shock"
    assert(NS.db.rules[2].spell == "Earth Shock", "unchanged until applied")
    ed():Hide()
    assert(NS.db.rules[2].spell == "Earth Shock", "Cancel: unchanged")
    NS.OpenRuleEditor()
    NS.Glow.preview.spell = "Flame Shock"
    ed().apply._scripts.OnClick(ed().apply, "LeftButton")
    assert(NS.db.rules[2].spell == "Flame Shock" and #NS.db.rules == 2, "Apply: changed in place")
    """

# ---------------------------------------------------------------------------------------------
# Hidden in the Cooldown Manager (2.5.0)
# ---------------------------------------------------------------------------------------------
HIDE_SETUP = """
    local hooks = {}
    hooksecurefunc = function(t, m, fn)
      local orig = t[m]
      t[m] = function(...) local r = orig(...); fn(...); return r end
      hooks[#hooks + 1] = m
    end
    -- a Tracked Bars viewer with Flame Shock (8050) and Lightning Shield (945), both up
    local bars = MOCK.obj("BuffBarCooldownViewer")
    local fs, ls = MOCK.obj(), MOCK.obj()
    fs.cooldownID, fs.isActive = 8050, true
    ls.cooldownID, ls.isActive = 945, true
    bars.tooltipsShown = true
    bars.itemFramePool = MOCK.obj(); bars.itemFramePool._items = { fs, ls }
    bars.RefreshLayout = function() end
    bars.RefreshData = function() end
    MOCK.cdmOn = true
"""


def hide_test(name):
    def w(fn):
        fn.__doc__ = HIDE_SETUP + fn.__doc__
        return test(name)(fn)
    return w

@hide_test("cdm hide: a hidden aura's icon is faded and its tooltip off; the rest untouched; nothing written to Blizzard's frames")
def _():
    """
    NS.Hide.Hook()
    assert(#hooks == 7, "both viewers: RefreshLayout, RefreshData, SetTooltipsShown; the buff icons' Layout too")
    NS.Hide.Hook(); assert(#hooks == 7, "once only")
    assert(fs._alpha == 1 and ls._alpha == 1, "nothing hidden yet")
    NS.Hide.Set(8050, "Flame Shock", true)
    assert(fs._alpha == 0 and ls._alpha == 1, "Flame Shock faded, Lightning Shield not")
    assert(NS.db.cdmHidden[8050] == "Flame Shock", "saved by cooldown ID, with its name")
    for k in pairs(fs) do assert(k:sub(1, 1) == "_" or k == "cooldownID" or k == "isActive", "wrote " .. k .. " to Blizzard's frame") end
    -- the Cooldown Manager refills: the frame now holds Lightning Shield, and the other Flame Shock
    fs.cooldownID, ls.cooldownID = 945, 8050
    _G.BuffBarCooldownViewer:RefreshData()
    assert(fs._alpha == 1 and ls._alpha == 0, "follows the spell, not the frame")
    NS.Hide.Set(8050, "Flame Shock", false)
    assert(ls._alpha == 1 and NS.db.cdmHidden[8050] == nil, "shown again")
    """

@hide_test("cdm hide: a hidden aura is still tracked and read in combat (rules keep the exact answer)")
def _():
    """
    NS.Hide.Hook()
    NS.Hide.Set(8050, "Flame Shock", true)
    MOCK.locked, MOCK.inCombat = true, true
    assert(S.Tracked("Flame Shock"), "still tracked")
    local ok = pcall(function() return S.TargetDebuff("Flame Shock", true) end)
    assert(ok, "reads it")
    """

@hide_test("cdm hide: the list names what's tracked now, and hidden ones that aren't (by name, sorted)")
def _():
    """
    NS.db.cdmHidden = { [403] = "Lightning Bolt" }
    local l = NS.Hide.List()
    assert(#l == 3, "two tracked + one hidden not tracked now: " .. #l)
    assert(l[1].name == "Flame Shock" and l[1].tracked and not l[1].hidden, "Flame Shock first")
    assert(l[2].name == "Lightning Bolt" and not l[2].tracked and l[2].hidden, "the hidden one, not tracked now")
    assert(l[3].name == "Lightning Shield", "then Lightning Shield")
    NS.Hide.Open()
    assert(_G.ProcThisCDMHide, "the window opens")
    """

@test("cdm hide: an old save gets an empty list; no viewers (Cooldown Manager missing) is harmless",
      saved='ProcThisDB = { chars = {} }')
def _():
    """
    assert(type(NS.db.cdmHidden) == "table" and next(NS.db.cdmHidden) == nil, "empty list added")
    BuffIconCooldownViewer, BuffBarCooldownViewer = nil, nil
    NS.Hide.Hook(); NS.Hide.Apply()
    assert(#NS.Hide.List() == 0)
    """

CENTER_SETUP = """
    local hooks = {}
    hooksecurefunc = function(t, m, fn)
      local orig = t[m]
      t[m] = function(...) local r = orig(...); fn(...); return r end
      hooks[#hooks + 1] = m
    end
    -- Tracked Buffs: 4 slots of 40 (spacing 2), going right; 1 and 3 showing, 2 hidden by the game, 4 by Proc This!
    local icons = MOCK.obj("BuffIconCooldownViewer")
    icons.isHorizontal, icons.layoutFramesGoingRight, icons.childXPadding = true, true, 2
    icons.RefreshLayout = function() end; icons.RefreshData = function() end; icons.Layout = function() end
    local items = {}
    for i, cid in ipairs({ 945, 403, 8050, 17364 }) do
      local f = MOCK.obj(); f.cooldownID, f.layoutIndex = cid, i
      f.GetWidth = function() return 40 end
      f.points = {}
      f.ClearAllPoints = function(s) s.points = {} end
      f.SetPoint = function(s, p, rel, rp, x, y) s.points[#s.points + 1] = { p, rel, rp, x, y } end
      items[i] = f
    end
    items[2]._shown = false
    icons.itemFramePool = MOCK.obj(); icons.itemFramePool._items = items
    NS.db.cdmHidden = { [17364] = "Stormstrike" }
"""


def center_test(name):
    def w(fn):
        fn.__doc__ = CENTER_SETUP + fn.__doc__
        return test(name)(fn)
    return w


@center_test("cdm center: off by default, nothing moved")
def _():
    """
    NS.Hide.Hook()
    assert(NS.db.cdmCenter == false, "off by default")
    for _, f in ipairs(items) do assert(#f.points == 0, "not moved") end
    """

@center_test("cdm center: the icons showing sit around the row's middle (hidden ones leave no gap), in order and direction")
def _():
    """
    NS.db.cdmCenter = true
    NS.Hide.Hook()
    local function x(f) local p = f.points[1]; return p and p[1] == "CENTER" and p[2] == icons and p[3] == "CENTER" and p[4] end
    assert(x(items[1]) == -21 and x(items[3]) == 21, "two icons: -21, +21 (" .. tostring(x(items[1])) .. ", " .. tostring(x(items[3])) .. ")")
    assert(#items[2].points == 0 and #items[4].points == 0, "the hidden ones aren't placed")
    -- one comes up: three around the middle
    items[2]:Show(); NS.Hide.CenterIcons(icons)
    assert(x(items[1]) == -42 and x(items[2]) == 0 and x(items[3]) == 42, "three: -42, 0, +42")
    -- the Cooldown Manager lays out again: centred again after it
    items[1].points = {}; icons:Layout()
    assert(x(items[1]) == -42, "after its layout")
    -- Icon Direction left: the order runs right to left
    icons.layoutFramesGoingRight = false; NS.Hide.CenterIcons(icons)
    assert(x(items[1]) == 42 and x(items[3]) == -42, "leftward")
    -- vertical
    icons.isHorizontal, icons.layoutFramesGoingUp, icons.childYPadding = false, false, 4
    items[1].GetHeight = function() return 30 end; items[2].GetHeight = items[1].GetHeight; items[3].GetHeight = items[1].GetHeight
    NS.Hide.CenterIcons(icons)
    local p = items[1].points[1]
    assert(p[4] == 0 and p[5] == 34, "vertical, going down: the first on top (" .. tostring(p[5]) .. ")")
    """

@center_test("cdm center: hiding one closes the row up; an icon showing or hiding re-centres")
def _():
    """
    NS.db.cdmCenter = true
    NS.Hide.Hook()
    NS.Hide.Set(945, "Lightning Shield", true)
    local p = items[3].points[1]
    assert(p and p[4] == 0, "only Flame Shock left: in the middle")
    NS.Hide.Set(945, "Lightning Shield", false)
    items[3]:Hide()
    assert(items[3]._scripts.OnHide, "watches each icon")
    p = items[1].points[1]
    assert(p and p[4] == 0, "Flame Shock ran out: Lightning Shield in the middle")
    """

@center_test("cdm center (2.7.2): an icon faded out (another addon's) takes no slot")
def _():
    """
    NS.db.cdmCenter = true
    NS.Hide.Hook()
    items[2]:Show(); items[2]:SetAlpha(0); NS.Hide.CenterIcons(icons)
    local function x(f) local p = f.points[1]; return p and p[4] end
    assert(x(items[1]) == -21 and x(items[3]) == 21, "two around the middle, the faded one left out (" .. tostring(x(items[1])) .. ")")
    """

@center_test("cdm center (2.7.2): FlareUI's Cooldown Manager on: Proc This!'s centring and hiding off by themselves (choices kept, FlareUI untouched), said once")
def _():
    """
    local said = {}
    local p0 = NS.Print; NS.Print = function(m) said[#said + 1] = m end
    local grow = { buffs = "CENTER" }
    FlareUI = { CooldownManager = { Enabled = function() return false end }, db = { profile = { cooldownmanager = { grow = grow } } } }
    NS.db.otherCdmNoted = nil
    NS.db.cdmCenter = true
    -- faded by Proc This! before FlareUI's came on (mid-session): it comes back
    NS.Hide.Hook()
    assert(items[4]:GetAlpha() == 0, "Stormstrike faded without FlareUI's")
    FlareUI.CooldownManager.Enabled = function() return true end
    for _, f in ipairs(items) do f.points = {} end
    NS.Hide.Hook()
    assert(NS.Hide.CdmOwner() == "FlareUI")
    for _, f in ipairs(items) do assert(#f.points == 0, "not moved while FlareUI's is on") end
    for _, f in ipairs(items) do assert(f:GetAlpha() == 1, "nothing faded while FlareUI's is on") end
    assert(NS.db.cdmCenter == true and NS.db.cdmHidden[17364] and grow.buffs == "CENTER", "the choices and list kept; FlareUI's Growth untouched")
    assert(#said == 1 and said[1]:find("FlareUI's Cooldown Manager lays out", 1, true) and said[1]:find("Hide icons and bars", 1, true), "said: " .. tostring(said[1]))
    -- Growth set to Blizzard there: still off
    grow.buffs = "blizzard"; NS.Hide.Apply()
    for _, f in ipairs(items) do assert(#f.points == 0 and f:GetAlpha() == 1, "Blizzard Growth: still off") end
    -- /pt hide says why instead of opening; nothing more said at the next login
    NS.Hide.Open()
    assert(#said == 2 and said[2]:find("Your list is kept", 1, true), "open: " .. tostring(said[2]))
    NS.Hide.Hook(); assert(#said == 2, "once")
    -- FlareUI's Cooldown Manager off: Proc This!'s again
    FlareUI.CooldownManager.Enabled = function() return false end
    assert(NS.Hide.CdmOwner() == nil)
    NS.Hide.Apply()
    assert(items[4]:GetAlpha() == 0, "Stormstrike faded again")
    assert(items[1].points[1] and items[1].points[1][4] == -21, "centred again")
    FlareUI = nil; NS.Print = p0
    """

@center_test("cdm center (2.7.2): no FlareUI or EllesmereUI, centring off: nothing said")
def _():
    """
    local said = 0
    local p0 = NS.Print; NS.Print = function() said = said + 1 end
    NS.db.otherCdmNoted = nil; NS.db.cdmHidden = {}
    FlareUI = { CooldownManager = { Enabled = function() return true end }, db = { profile = { cooldownmanager = {} } } }
    NS.Hide.Hook()
    assert(said == 0, "centring off, nothing hidden: nothing to say")
    FlareUI = nil
    NS.Hide.Hook(); assert(said == 0)
    NS.Print = p0
    """

@center_test("cdm center (2.7.2): EllesmereUI's Cooldown Manager on: Proc This! neither moves nor fades its icons; its setting untouched")
def _():
    """
    local said = {}
    local p0 = NS.Print; NS.Print = function(m) said[#said + 1] = m end
    local bars = { enabled = true }
    local cdm = { db = { profile = { cdmBars = bars } } }
    EllesmereUI = { Lite = { GetAddon = function(name) if name == "EllesmereUICooldownManager" then return cdm end end } }
    NS.db.otherCdmNoted = nil
    NS.db.cdmCenter = true
    NS.Hide.Set(945, "Lightning Shield", true)
    NS.Hide.Hook()
    assert(NS.Hide.CdmOwner() == "EllesmereUI")
    for _, f in ipairs(items) do assert(#f.points == 0, "not moved") end
    for _, f in ipairs(items) do assert(f:GetAlpha() == 1, "not faded") end
    assert(bars.enabled == true and NS.db.cdmCenter == true, "its setting and the choice kept")
    assert(#said == 1 and said[1]:find("Hide icons and bars are off", 1, true), "said once: " .. tostring(said[1]))
    NS.Hide.Apply(); NS.Hide.Hook(); assert(#said == 1, "once")
    -- its Cooldown Manager off: Proc This!'s again
    bars.enabled = false; NS.Hide.CenterIcons(icons)
    assert(items[3].points[1] and items[3].points[1][4] == 0, "centred with EllesmereUI's off")
    EllesmereUI = nil; NS.Print = p0
    """

# ---------------------------------------------------------------------------------------------
# Talent specs (2.8.0): Primary and Secondary talents each have their own rules
# ---------------------------------------------------------------------------------------------

@test("talent specs (2.8.0): your bars follow the active spec's list; Secondary starts empty; a swap switches lists and says so")
def _():
    """
    SPEC = 1
    C_SpecializationInfo = { GetActiveSpecGroup = function() return SPEC end }
    GetNumSpecGroups = function() return 2 end
    wipe(NS.db.rules)
    local said = {}
    local p0 = NS.Print; NS.Print = function(m) said[#said + 1] = m end
    MOCK.targetDebuffs = {}
    MOCK.Rule({ spell = "Flame Shock", auras = { { kind = "debuff", unit = "target", name = "Flame Shock", mode = "missing" } } })
    assert(NS.HasDualSpec() and NS.ActiveSpec() == 1)
    assert(NS.char.rules2 == nil, "Secondary's list is made only when needed")
    MOCK.Fire("PLAYER_LOGIN")
    G.Update(); assert(MOCK.Glow("ActionButton3") == "glow", "Primary's rule glows")
    SPEC = 2; MOCK.Fire("ACTIVE_TALENT_GROUP_CHANGED", 2, 1)
    G.Update(); assert(MOCK.Glow("ActionButton3") == "", "Secondary has no rules: nothing glows")
    assert(#NS.ActiveRules() == 0 and #NS.char.rules == 1, "Primary's list kept")
    assert(said[#said]:find("Secondary talents", 1, true) and said[#said]:find("0 rules", 1, true), tostring(said[#said]))
    MOCK.Rule({ spell = "Earth Shock", auras = {} })
    assert(#NS.char.rules2 == 1 and #NS.char.rules == 1, "a rule added on Secondary goes to its list")
    G.Update(); assert(MOCK.Glow("ActionButton4") == "glow" and MOCK.Glow("ActionButton3") == "", "Secondary's rule glows")
    SPEC = 1; MOCK.Fire("ACTIVE_TALENT_GROUP_CHANGED", 1, 2)
    G.Update(); assert(MOCK.Glow("ActionButton3") == "glow" and MOCK.Glow("ActionButton4") == "", "back on Primary")
    local n = #said; MOCK.Fire("PLAYER_TALENT_UPDATE"); assert(#said == n, "no swap: nothing said")
    NS.Print = p0
    """

@test("talent specs (2.8.0): looking at the other spec's list - your bars and Rule rows still follow the active one")
def _():
    """
    SPEC = 1
    C_SpecializationInfo = { GetActiveSpecGroup = function() return SPEC end }
    GetNumSpecGroups = function() return 2 end
    wipe(NS.db.rules)
    MOCK.targetDebuffs = {}
    local a = MOCK.Rule({ spell = "Lightning Bolt", auras = {} })
    local b = MOCK.Rule({ spell = "Flame Shock", auras = { { kind = "rule", rule = a.id, mode = "present" } } })
    NS.viewSpec = 2
    assert(NS.db.rules == NS.char.rules2 and #NS.db.rules == 0, "the Rules tab's list")
    assert(not NS.ViewingActive())
    MOCK.Rule({ spell = "Earth Shock", auras = {} })
    G.Update()
    assert(MOCK.Glow("ActionButton2") == "glow" and MOCK.Glow("ActionButton3") == "glow", "Primary's rules still glow (Rule row found)")
    assert(MOCK.Glow("ActionButton4") == "", "Secondary's rule doesn't")
    assert(NS.Check.Untracked ~= nil)
    NS.viewSpec = nil
    assert(NS.db.rules == NS.char.rules)
    """

@test("talent specs (2.8.0): the rule window saves into its own spec's list, even after a swap; the switch and status say which")
def _():
    """
    SPEC = 1
    C_SpecializationInfo = { GetActiveSpecGroup = function() return SPEC end }
    GetNumSpecGroups = function() return 2 end
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    wipe(NS.db.rules)
    MOCK.Fire("PLAYER_LOGIN")
    local p0 = NS.Print; NS.Print = function() end
    local w = NS.OpenOptions()
    assert(w and w._shown)
    NS.viewSpec = 2
    w.Refresh()
    local r = NS.NewRule(); r.spell = "Earth Shock"
    NS.OpenRuleEditor(r)
    assert(G.preview == nil, "a Secondary rule doesn't preview on Primary bars")
    _G.ProcThisRuleEditor._scripts.OnUpdate(_G.ProcThisRuleEditor, 1)
    -- swap to Secondary while it's open, then Apply
    SPEC = 2; MOCK.Fire("ACTIVE_TALENT_GROUP_CHANGED", 2, 1)
    assert(G.preview ~= nil, "now it does")
    _G.ProcThisRuleEditor.apply._scripts.OnClick(_G.ProcThisRuleEditor.apply, "LeftButton")
    assert(#NS.char.rules2 == 1 and NS.char.rules2[1].spell == "Earth Shock" and #NS.char.rules == 0, "saved to Secondary")
    -- the window closed: the next swap shows the new active list
    SPEC = 1; MOCK.Fire("ACTIVE_TALENT_GROUP_CHANGED", 1, 2)
    assert(NS.viewSpec == nil and NS.db.rules == NS.char.rules)
    w:Hide(); NS.Print = p0
    """

@test("talent specs (2.8.0): copy from - each spec's list on its own, this character's other one too; old saves load")
def _():
    """
    SPEC = 1
    C_SpecializationInfo = { GetActiveSpecGroup = function() return SPEC end }
    GetNumSpecGroups = function() return 2 end
    wipe(NS.db.rules)
    MOCK.Rule({ spell = "Flame Shock", auras = {} })
    ProcThisDB.chars["Alt-Realm"] = { rules = { { id = 900, spell = "Purge", auras = {} } }, rules2 = { { id = 901, spell = "Healing Wave", auras = {} } } }
    NS.viewSpec = 2
    local list = NS.OtherCharacters()
    assert(list[1][1] == NS.CharKey() and list[1][2]:find("This character, Primary talents (1)", 1, true), list[1][2])
    local keys = {}
    for _, o in ipairs(list) do keys[o[1]] = o[2] end
    assert(keys["Alt-Realm"]:find("Primary talents", 1, true) and keys["Alt-Realm|2"]:find("Secondary talents", 1, true))
    assert(NS.RulesOf("Alt-Realm|2")[1].spell == "Healing Wave" and NS.RulesOf("Alt-Realm")[1].spell == "Purge")
    local n = NS.AddRuleCopies(NS.RulesOf(NS.CharKey()))
    assert(n == 1 and #NS.char.rules2 == 1 and NS.char.rules2[1].spell == "Flame Shock" and NS.char.rules2[1].id ~= NS.char.rules[1].id)
    NS.viewSpec = nil
    -- ids stay unique across both lists
    NS.char.rules2[1].id = NS.char.rules[1].id
    NS.EnsureRuleIds()
    assert(NS.char.rules2[1].id ~= NS.char.rules[1].id)
    """

@test("talent specs (2.8.0): no dual spec - one list, as before; no C_SpecializationInfo is Primary")
def _():
    """
    assert(NS.ActiveSpec() == 1 and not NS.HasDualSpec())
    assert(NS.db.rules == NS.char.rules and NS.ActiveRules() == NS.char.rules)
    """

# ---------------------------------------------------------------------------------------------
# Totems and pets (2.9.0)
# ---------------------------------------------------------------------------------------------
@test("totem (2.9.0): read from the totem slots while readable - by name (any rank) or element; an empty slot isn't down")
def _():
    """
    TOTEMS = { [1] = { true, "Searing Totem V", 90, 55, 135825 } }
    GetTotemInfo = function(slot) local t = TOTEMS[slot]; if t then return t[1], t[2], t[3], t[4], t[5] end return false, "", 0, 0, nil end
    GetNumTotemSlots = function() return 4 end
    assert(S.TotemBase("Searing Totem V") == "searing totem" and S.TotemBase("Searing Totem (Rank 5)") == "searing totem")
    assert(S.ElementSlot("Fire") == 1 and S.ElementSlot("air totem") == 4 and S.ElementSlot("Searing Totem") == nil)
    assert(S.Totem("Searing Totem") == true and S.Totem("Magma Totem") == false)
    assert(S.Totem("Fire") == true and S.Totem("Water") == false)
    wipe(NS.db.rules)
    local r = MOCK.Rule({ spell = "Flame Shock", auras = { { kind = "totem", name = "Searing Totem", mode = "missing" } } })
    assert(Eval(r) == R.FALSE, "Searing Totem is down")
    TOTEMS[1] = { true, "Searing Totem V", 90, 0, 135825 }   -- (ran out: duration 0)
    assert(Eval(r) == R.TRUE)
    TOTEMS[1] = nil
    G.Update(); assert(MOCK.Glow("ActionButton3") == "glow")
    assert(NS.db.totems.slots["searing totem"] == 1 and NS.db.totems.icons["searing totem"] == 135825, "learned")
    """

@test("totem (2.9.0): hidden in combat - Blizzard's totem frame (shown buttons only), its icon; else the last cast; else can't tell")
def _():
    """
    GetTotemInfo = function(slot) return MOCK.Secret(true), MOCK.Secret("x"), 0, MOCK.Secret(5), MOCK.Secret(1) end
    local function button(slot, shown, tex)
      return { slot = slot, IsShown = function() return shown end, Icon = { Texture = { GetTexture = function() return tex end } } }
    end
    local list = {}
    TotemFrame = { totemPool = { EnumerateActive = function() local i = 0 return function() i = i + 1 return list[i] end end } }
    NS.db.totems = { slots = { ["searing totem"] = 1, ["windfury totem"] = 4 }, icons = { ["searing totem"] = 135825 } }
    list = { button(4, false, 135825), button(1, true, 135825) }
    local has, how = S.Totem("Searing Totem")
    assert(has == true and how == "frame", tostring(has) .. " " .. tostring(how))
    assert(S.Totem("Fire") == true and S.Totem("Air") == false, "a hidden button with an old icon doesn't count")
    assert(S.Totem("Magma Totem") == false)
    -- its icon hidden too: the last totem you cast for that slot
    list = { button(4, true, MOCK.Secret(1)) }
    assert(S.Totem("Windfury Totem") == false, "not cast: unknown which")
    S.OnTotemCast("Windfury Totem")
    local h2, how2 = S.Totem("Windfury Totem")
    assert(h2 == true and how2 == "estimate")
    assert(S.Totem("Grace of Air Totem") == nil, "never seen: can't tell")
    -- no totem frame: can't tell, and no glow
    TotemFrame = nil
    wipe(NS.db.rules)
    local r = MOCK.Rule({ spell = "Flame Shock", auras = { { kind = "totem", name = "Fire", mode = "missing" } } })
    assert(Eval(r) == R.UNKNOWN); G.Update(); assert(MOCK.Glow("ActionButton3") == "")
    """

@test("pet (2.9.0): out and alive / none / dead; a shared rule keeps its Totem and Pet rows")
def _():
    """
    PET, PETDEAD = true, false
    local ue = UnitExists
    UnitExists = function(u) if u == "pet" then return PET end return ue(u) end
    UnitIsDeadOrGhost = function(u) return u == "pet" and PETDEAD end
    wipe(NS.db.rules)
    local r = MOCK.Rule({ spell = "Lightning Bolt", auras = { { kind = "pet", mode = "missing" } } })
    assert(Eval(r) == R.FALSE, "pet out")
    PETDEAD = true; assert(Eval(r) == R.TRUE, "dead")
    PET, PETDEAD = false, false; assert(Eval(r) == R.TRUE, "none")
    r.auras[1].mode = "present"; assert(Eval(r) == R.FALSE)
    PET = MOCK.Secret(true); assert(Eval(r) == R.UNKNOWN, "hidden: can't tell")
    local t = MOCK.Rule({ spell = "Flame Shock", auras = { { kind = "totem", name = "Searing Totem", mode = "present" } } })
    local back = NS.Share.Import(NS.Share.Export({ r, t }))
    assert(back and back[1].auras[1].kind == "pet" and back[2].auras[1].kind == "totem" and back[2].auras[1].name == "Searing Totem")
    -- the rule window lays out both rows and their status
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    local p0 = NS.Print; NS.Print = function() end
    NS.OpenOptions()
    for _, x in ipairs({ r, t }) do
      NS.OpenRuleEditor(x)
      _G.ProcThisRuleEditor._scripts.OnUpdate(_G.ProcThisRuleEditor, 1)
      _G.ProcThisRuleEditor:Hide()
    end
    NS.Print = p0
    """

# ---------------------------------------------------------------------------------------------
# Rotations (2.10.0): the step to press next glows
# ---------------------------------------------------------------------------------------------
@test("rotations (2.10.0): the first step whose conditions hold glows, nothing under it; off steps are skipped; only the one on your bars")
def _():
    """
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    Rot = NS.Rotation
    wipe(NS.db.rules)
    function Step(f) local s = Rot.NewStep(f.spell); for k, v in pairs(f) do s[k] = v end; Rot.FillStep(s); return s end
    local r = Rot.New("Single", 1)
    assert(r and Rot.Current() == r, "the first one goes on your bars")
    r.steps[1] = Step({ spell = "Earth Shock", usable = false, ready = false,
      auras = { { kind = "buff", unit = "player", name = "Clearcasting", mode = "present" } } })
    r.steps[2] = Step({ spell = "Lightning Bolt", usable = false, ready = false })
    MOCK.buffs = { Clearcasting = { duration = 15, expirationTime = MOCK.now + 10 } }
    G.Update()
    assert(MOCK.Glow("ActionButton4") == "glow" and MOCK.Glow("ActionButton6") == "glow", "step 1 (any rank)")
    assert(MOCK.Glow("ActionButton2") == "", "step 2 waits")
    MOCK.buffs = {}
    G.Update()
    assert(MOCK.Glow("ActionButton4") == "" and MOCK.Glow("ActionButton2") == "glow", "step 1 doesn't hold: step 2")
    local chain = G.lastChain
    assert(chain[1].eff == R.FALSE and chain[2].eff == R.TRUE and Rot.Winner(chain).index == 2)
    MOCK.buffs = { Clearcasting = { duration = 15, expirationTime = MOCK.now + 10 } }
    r.steps[1].enabled = false
    G.Update(); assert(MOCK.Glow("ActionButton4") == "" and MOCK.Glow("ActionButton2") == "glow", "off: skipped")
    -- a step under a holding one: worked out, not glowing, and it says why
    r.steps[1].enabled = true
    r.steps[3] = Step({ spell = "Flame Shock", usable = false, ready = false })
    G.Update(); assert(MOCK.Glow("ActionButton3") == "", "under a holding step")
    assert(G.lastChain[3].effWhy:find("step 1", 1, true), tostring(G.lastChain[3].effWhy))
    Rot.SetActive(nil, 1)
    G.Update(); assert(MOCK.Glow("ActionButton4") == "" and MOCK.Glow("ActionButton2") == "", "none on your bars: no glow")
    assert(G.lastChain == nil)
    """

@test("rotations (2.10.0): hidden values - step N glows when it holds and the ones above don't, as one gate set; a rule keeps its own look")
def _():
    """
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    Rot = NS.Rotation
    wipe(NS.db.rules)
    function Step(f) local s = Rot.NewStep(f.spell); for k, v in pairs(f) do s[k] = v end; Rot.FillStep(s); return s end
    MOCK.Combat(true)
    MOCK.usable = MOCK.Secret("U")
    local r = Rot.New("Fight", 1)
    r.steps[1] = Step({ spell = "Earth Shock", usable = true, ready = false })          -- castable: hidden
    r.steps[2] = Step({ spell = "Flame Shock", usable = false, ready = false,
      auras = { { kind = "debuff", unit = "target", name = "Nothing", mode = "present" } } }) -- no target: doesn't hold
    r.steps[3] = Step({ spell = "Lightning Bolt", usable = false, ready = false })      -- always
    G.Update()
    assert(G.lastChain[1].eff == R.GATED and G.lastChain[3].eff == R.GATED, "both up to the game")
    assert(MOCK.OpenLayers("ActionButton4", { U = true }) == 1 and MOCK.OpenLayers("ActionButton4", { U = false }) == 0, "step 1 when castable")
    assert(MOCK.OpenLayers("ActionButton2", { U = true }) == 0 and MOCK.OpenLayers("ActionButton2", { U = false }) == 1, "step 3 only when step 1 isn't")
    assert(MOCK.OpenLayers("ActionButton3", { U = true }) == 0 and MOCK.OpenLayers("ActionButton3", { U = false }) == 0, "step 2 never")
    -- a hidden value with no opposite gate: the steps under it can't be told, and don't glow
    local inv = G.InvertGate
    r.steps[1] = Step({ spell = "Earth Shock", usable = true, ready = false })
    local chain = Rot.Chain(r, function(p) G.NewPass(); return G.Evaluate(p) end, function() return nil end, false)
    assert(chain[1].eff == R.GATED and chain[3].eff == R.FALSE and chain[3].effWhy:find("too many hidden", 1, true), tostring(chain[3].effWhy))
    -- a rule for the same spell: its look, not the rotation's (rules come first)
    MOCK.usable = true
    MOCK.Rule({ spell = "Earth Shock", color = "red", usable = false, ready = false })
    G.Update()
    local b = _G.ActionButton4
    local layer = b.SG_Layers and b.SG_Layers[1]
    assert(MOCK.Glow("ActionButton4") == "glow" and layer and layer.styled and layer.styled.color == "red", "the rule's look")
    -- and a step alone: the rotation's look
    wipe(NS.db.rules); r.color = "green"; G.Update()
    assert(_G.ActionButton4.SG_Layers[1].styled.color == "green", "the rotation's look")
    """

@test("rotations (2.10.0): while you channel only steps marked fine while channeling glow (Don't cut a channel short)")
def _():
    """
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    Rot = NS.Rotation
    wipe(NS.db.rules)
    function Step(f) local s = Rot.NewStep(f.spell); for k, v in pairs(f) do s[k] = v end; Rot.FillStep(s); return s end
    local r = Rot.New("Chan", 1)
    r.steps[1] = Step({ spell = "Earth Shock", usable = false, ready = false })
    r.steps[2] = Step({ spell = "Lightning Shield", usable = false, ready = false, channel = true })
    G.Update(); assert(MOCK.Glow("ActionButton4") == "glow" and MOCK.Glow("ActionButton1") == "")
    MOCK.Fire("UNIT_SPELLCAST_CHANNEL_START", "player")
    G.Update(); assert(MOCK.Glow("ActionButton4") == "" and MOCK.Glow("ActionButton1") == "glow", "channeling")
    r.guard = false
    G.Update(); assert(MOCK.Glow("ActionButton4") == "glow", "the guard off")
    r.guard = true
    MOCK.Fire("UNIT_SPELLCAST_CHANNEL_STOP", "player")
    G.Update(); assert(MOCK.Glow("ActionButton4") == "glow" and MOCK.Glow("ActionButton1") == "", "done")
    """

@test("enemies nearby (2.10.0): counted by nameplates (attackable, alive, in a fight); hidden ones make it can't tell only when they'd change the answer")
def _():
    """
    PLATES = {}   -- PLATES[i] = { atk, dead, fight } or a hidden one (MOCK.Secret)
    SHOW = true
    local ue, ua, ud, uc = UnitExists, UnitCanAttack, UnitIsDeadOrGhost, UnitAffectingCombat
    local function plate(u) local i = tonumber(u:match("^nameplate(%d+)$") or ""); return i and PLATES[i] end
    UnitExists = function(u) local p = plate(u); if u:find("^nameplate") then if p and p.secret then return p end return p ~= nil end return ue(u) end
    UnitCanAttack = function(a, u) local p = plate(u); if p then return p[1] end return ua(a, u) end
    UnitIsDeadOrGhost = function(u) local p = plate(u); if p then return p[2] end return ud(u) end
    UnitAffectingCombat = function(u) local p = plate(u); if p then return p[3] end return uc(u) end
    GetCVarBool = function(c) if c == "nameplateShowEnemies" then return SHOW end return MOCK.cdmOn end
    wipe(NS.db.rules)
    local r = MOCK.Rule({ spell = "Lightning Bolt", usable = false, ready = false,
      auras = { { kind = "enemies", op = "ge", pct = 3, mine = true } } })
    PLATES = { { true, false, true }, { true, false, true }, { true, false, true } }
    assert(Eval(r) == R.TRUE, "3 fighting")
    PLATES[3] = { true, false, false }
    local st, why = Eval(r); assert(st == R.FALSE and why:find("2 enemies", 1, true), tostring(why))
    r.auras[1].mine = false; assert(Eval(r) == R.TRUE, "not only ones in a fight")
    r.auras[1].mine = true
    PLATES[4] = { true, true, true }; PLATES[5] = { false, false, true }
    assert(Eval(r) == R.FALSE, "dead and friendly ones don't count")
    PLATES[6] = MOCK.Secret(true)
    st, why = Eval(r); assert(st == R.UNKNOWN and why:find("hides", 1, true), "a hidden one could make it 3")
    r.auras[1].pct = 2; assert(Eval(r) == R.TRUE, "2 or more: already true")
    r.auras[1].op = "eq"; assert(Eval(r) == R.UNKNOWN, "exactly 2: it could be 3")
    r.auras[1].op = "le"; r.auras[1].pct = 1; assert(Eval(r) == R.FALSE, "at most 1: already false")
    PLATES[6] = nil
    SHOW = false
    st, why = Eval(r); assert(st == R.UNKNOWN and why:find("nameplates", 1, true), "nameplates off")
    -- shared: the row comes back
    local back = NS.Share.Import(NS.Share.Export({ r }))
    assert(back and back[1].auras[1].kind == "enemies" and back[1].auras[1].pct == 1)
    -- the rule window lays it out
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    local p0 = NS.Print; NS.Print = function() end
    NS.OpenOptions(); NS.OpenRuleEditor(r)
    _G.ProcThisRuleEditor._scripts.OnUpdate(_G.ProcThisRuleEditor, 1)
    NS.Print = p0
    """

@test("rotations (2.10.0): share - export / import round trip; new ids and free names; rules text and bad text refused")
def _():
    """
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    Rot = NS.Rotation
    wipe(NS.db.rules)
    function Step(f) local s = Rot.NewStep(f.spell); for k, v in pairs(f) do s[k] = v end; Rot.FillStep(s); return s end
    local r = Rot.New("AoE", 1)
    r.color, r.scale, r.guard = "red", 1.6, false
    r.steps[1] = Step({ spell = "Earth Shock", rank = 6, label = "Big shock", channel = true,
      auras = { { kind = "enemies", op = "ge", pct = 4, mine = true } } })
    r.steps[2] = Step({ spell = "Lightning Bolt", enabled = false })
    local text = NS.Share.ExportRotations({ r })
    assert(text:sub(1, 5) == "PTR1:")
    local list = assert(NS.Share.ImportRotations(text))
    local x = list[1]
    assert(x.name == "AoE" and x.color == "red" and x.scale == 1.6 and x.guard == false and x.id == nil)
    assert(#x.steps == 2 and x.steps[1].spell == "Earth Shock" and x.steps[1].rank == 6 and x.steps[1].label == "Big shock")
    assert(x.steps[1].channel == true and x.steps[2].enabled == false and x.steps[2].channel == false)
    assert(x.steps[1].auras[1].kind == "enemies" and x.steps[1].auras[1].pct == 4)
    assert(x.steps[1].color == nil, "a step has no look of its own")
    assert(Rot.AddCopies(list, 1) == 1)
    local c = Rot.List(1)[2]
    assert(c.name == "AoE 2" and c.id ~= r.id, "a copy, with a free name and a new id")
    assert(not NS.Share.ImportRotations(NS.Share.Export({ MOCK.Rule({ spell = "Purge" }) })), "rules text")
    assert(not NS.Share.ImportRotations("PTR1:{{{"), "damaged")
    assert(not NS.Share.ImportRotations("hello"), "not ours")
    -- duplicate, rename, move, remove
    local d = Rot.Duplicate(r, 1); assert(d.name == "AoE 3" and #d.steps == 2 and d.steps ~= r.steps)
    assert(Rot.FreeName("AoE 2", 1, c) == "AoE 2", "its own name is free for itself")
    assert(Rot.MoveStep(r, 1, 1) == 2 and r.steps[1].spell == "Lightning Bolt")
    Rot.Remove(r, 1); assert(Rot.Current() == nil and #Rot.List(1) == 2, "removing the active one: none on your bars")
    """

SAVED_ROT = '''
ProcThisDB = { nextRuleId = 5, nextRotationId = 7, chars = { ["Tester-Realm"] = { rules = {}, rot = {
  [1] = { active = 9, list = { { id = 5, name = "A", steps = { { spell = "Lightning Bolt" } } }, { id = 5, name = "B" }, "junk" } },
} } } }
'''

@test("rotations (2.10.0): saved rotations load complete; bad entries dropped, duplicate ids fixed, a missing active one cleared", saved=SAVED_ROT)
def _():
    """
    Rot = NS.Rotation
    local list = Rot.List(1)
    assert(#list == 2, "junk dropped")
    assert(list[1].id ~= list[2].id, "ids unique")
    assert(list[1].steps[1].usable == true and list[1].steps[1].enabled == true and list[1].steps[1].auras, "steps filled in")
    assert(list[2].color == "cyan" and list[2].guard == true, "rotations filled in")
    assert(Rot.Book(1).active == nil, "the active one no longer exists")
    """

@test("rotations (2.10.0): per talent spec - a swap brings in the other spec's rotation; next / toggle / by name and the key bindings")
def _():
    """
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    Rot = NS.Rotation
    wipe(NS.db.rules)
    function Step(f) local s = Rot.NewStep(f.spell); for k, v in pairs(f) do s[k] = v end; Rot.FillStep(s); return s end
    SPEC = 1
    C_SpecializationInfo = { GetActiveSpecGroup = function() return SPEC end }
    GetNumSpecGroups = function() return 2 end
    local said = {}
    local p0 = NS.Print; NS.Print = function(m) said[#said + 1] = m end
    MOCK.Fire("PLAYER_LOGIN")
    local a = Rot.New("Single", 1); a.steps[1] = Step({ spell = "Lightning Bolt", usable = false, ready = false })
    local b = Rot.New("AoE", 1); b.steps[1] = Step({ spell = "Earth Shock", usable = false, ready = false })
    local s2 = Rot.New("Heal", 2); s2.steps[1] = Step({ spell = "Flame Shock", usable = false, ready = false })
    G.Update(); assert(MOCK.Glow("ActionButton2") == "glow" and MOCK.Glow("ActionButton3") == "")
    SPEC = 2; MOCK.Fire("ACTIVE_TALENT_GROUP_CHANGED", 2, 1)
    G.Update(); assert(MOCK.Glow("ActionButton2") == "" and MOCK.Glow("ActionButton3") == "glow", "the other spec's")
    assert(said[#said]:find("Heal", 1, true), tostring(said[#said]))
    SPEC = 1; MOCK.Fire("ACTIVE_TALENT_GROUP_CHANGED", 1, 2)
    ProcThis_NextRotation(); assert(Rot.Current() == b)
    G.Update(); assert(MOCK.Glow("ActionButton4") == "glow" and MOCK.Glow("ActionButton2") == "")
    ProcThis_NextRotation(); assert(Rot.Current() == nil and said[#said]:find("off", 1, true), "past the last: off")
    ProcThis_NextRotation(); assert(Rot.Current() == a, "then the first")
    ProcThis_ToggleRotation(); assert(Rot.Current() == nil)
    ProcThis_ToggleRotation(); assert(Rot.Current() == a, "back on: the last one")
    SlashCmdList.PROCTHIS("rotation aoe"); assert(Rot.Current() == b, "by name")
    SlashCmdList.PROCTHIS("rotation off"); assert(Rot.Current() == nil)
    SlashCmdList.PROCTHIS("rotation nope"); assert(said[#said]:find("no rotation", 1, true))
    assert(BINDING_NAME_PROCTHIS_NEXT_ROTATION and BINDING_HEADER_PROCTHIS)
    NS.Print = p0
    """

@test("rotations (2.10.0): the page and the step window - Add step opens a draft (Apply adds it, Cancel doesn't); your bars follow the draft")
def _():
    """
    MinimalSliderWithSteppersMixin = MinimalSliderWithSteppersMixin or { Label = { Right = 2 }, Event = { OnValueChanged = "OnValueChanged" } }
    Rot = NS.Rotation
    wipe(NS.db.rules)
    function Step(f) local s = Rot.NewStep(f.spell); for k, v in pairs(f) do s[k] = v end; Rot.FillStep(s); return s end
    local p0 = NS.Print; NS.Print = function() end
    local w = NS.OpenOptions()
    w.Select(2)
    local r = Rot.New("Single", 1)
    NS.RotationUI.Refresh()
    local ed = function() return _G.ProcThisRuleEditor end
    NS.OpenStepEditor(r, nil, 1)
    assert(ed()._shown and #r.steps == 0, "a draft")
    local d = Rot.preview.step
    d.spell = "Lightning Bolt"; d.usable = false; d.ready = false
    G.Update(); assert(MOCK.Glow("ActionButton2") == "glow", "your bars follow the draft")
    ed()._scripts.OnUpdate(ed(), 1)
    ed():Hide()
    assert(#r.steps == 0 and Rot.preview == nil, "Cancel: nothing added")
    G.Update(); assert(MOCK.Glow("ActionButton2") == "")
    NS.OpenStepEditor(r, nil, 1)
    d = Rot.preview.step; d.spell = "Lightning Bolt"; d.usable = false; d.ready = false
    ed().apply._scripts.OnClick(ed().apply, "LeftButton")
    assert(#r.steps == 1 and r.steps[1].spell == "Lightning Bolt" and not ed()._shown, "Apply: added")
    assert(#NS.db.rules == 0, "not a rule")
    -- edit it: a copy, until applied
    NS.OpenStepEditor(r, r.steps[1], 1)
    Rot.preview.step.spell = "Earth Shock"
    G.Update(); assert(MOCK.Glow("ActionButton4") == "glow" and MOCK.Glow("ActionButton2") == "", "the draft in its place")
    assert(r.steps[1].spell == "Lightning Bolt")
    ed().apply._scripts.OnClick(ed().apply, "LeftButton")
    assert(#r.steps == 1 and r.steps[1].spell == "Earth Shock")
    -- the page's live status
    G.Update(); NS.RotationUI.Refresh()
    w._scripts.OnUpdate(w, 1)
    -- a plain rule still opens as a rule
    NS.OpenRuleEditor(NS.NewRule())
    ed().apply._scripts.OnClick(ed().apply, "LeftButton")
    assert(#NS.db.rules == 1 and #r.steps == 1, "a rule again")
    NS.Print = p0
    """

print(f"\n{count - len(failures)}/{count} passed")
sys.exit(1 if failures else 0)
