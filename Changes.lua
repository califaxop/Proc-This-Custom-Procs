-- What's new (the Changelogs tab in the settings window, Suite.lua): the latest versions, newest
-- first, in players' words ("We've fixed...", "We've added..."). Updated with each release.
local _, ns = ...
ns.Suite.Changes("Proc This!", {
  { "2.10.1", {
    "We've fixed characters with the same first name sharing one list of rules: WoW: Forever names have a surname, and rules are now kept by full name. The shared list goes back to the character whose spells it's for (a Shaman's rules to the Shaman, not to a Warrior of the same name); until then it's under Settings > Copy from.",
  } },
  { "2.10.0", {
    "We've made every choice in the rule window a list: click a condition, its target, a comparison or a look setting and pick from the list that opens under it (click it again to close it). Lists are in alphabetical and number order.",
    "We've rewritten the rule window's tooltips: each one has a short title and line, then every choice on a line of its own.",
    "We've added the Enemies condition: [Enemies] [>=] [3] holds while at least 3 enemies in a fight have a nameplate showing (turn on enemy nameplates; it counts as far as nameplates show). When the game hides some nameplates from addons and they could change the answer, it says it can't tell rather than guess.",
    "We've fixed Copy to this character (Settings) running past the edge of the window; it now sits under the list, and the list is wider for long character and realm names.",
    "We've fixed a debuff's charges going down twice for one cast when two of your rules watched the same debuff.",
    "We've fixed the edges of the rule window's group boxes disappearing at some UI scales and while scrolling (they're now drawn one screen pixel thick, as Blizzard draws its own borders), and made the rule window's background solid so the settings window behind it no longer shows through.",
  } },
  { "2.9.1", {
    "We've made Proc This! ready for WoW: Forever 1.60.2 (on the test realm now): it lists both 1.60.1 and 1.60.2, so it won't show as out of date when 1.60.2 arrives. We checked what it uses against 1.60.2's code and nothing it needs changes.",
  } },
  { "2.9.0", {
    "We've added Totem and Pet conditions. [Totem] [Searing Totem] [Inactive] glows while that totem isn't down (any rank), or name an element (Fire, Earth, Water, Air) for any totem in its slot; in combat, when the game hides your totems from addons, Proc This! reads Blizzard's totem frame by your player frame instead. [Pet] [Inactive] glows while you have no pet, or it's dead.",
  } },
  { "2.8.0", {
    "We've added rules for each talent spec: with dual specialization, Primary and Secondary talents each have their own list, and your bars switch with your talents. Your rules stay with Primary; Secondary starts empty. Rules > Rules for shows either list to edit, and Settings > Copy from copies rules from one to the other.",
  } },
  { "2.7.2", {
    "We've fixed the Cooldown Manager's Tracked Buffs moving around with FlareUI: FlareUI's Growth and Proc This!'s Center CDM Tracked Buffs both placed the same icons, and FlareUI kept a slot for buffs hidden in Proc This!, so the icons moved around an empty gap when one came up. Center CDM Tracked Buffs and Hide icons and bars now turn themselves off while FlareUI's or EllesmereUI's Cooldown Manager is on, since they lay out that row themselves; your choices and hidden list are kept for when they're off, and nothing of theirs is changed. Icons another addon fades out no longer take a slot either.",
  } },
  { "2.7.1", {
    "We've fixed the addon's description at the top of the settings window running under the search box when several of our addons are installed: it now stops short of it, in a smaller font on two lines when it's long.",
  } },
  { "2.7.0", {
    "We've added Friendly Target and Enemy Target (click Any Target in a condition): the row holds only while your target is friendly, or one you can attack. Target is now called Any Target (friendly or enemy); your rules don't change. For example, Holy Shock glows while a friendly target is below 50% health.",
  } },
  { "2.6.0", {
    "We've added Spell conditions: [Spell] [Flame Shock] [Not usable] glows while Flame Shock is on cooldown or you can't cast it (not enough mana), [Usable] while you can. For example, Earth Shock glows while Flame Shock isn't usable.",
  } },
  { "2.5.0", {
    "We've added Hide icons and bars (Settings > Cooldown Manager, or /pt hide): hide a buff or debuff's icon or bar in the Cooldown Manager, such as Flame Shock you already see on your target frame. It stays tracked, so your rules still see it in combat.",
    "We've added Center CDM Tracked Buffs (Settings > Cooldown Manager): the Cooldown Manager's Tracked Buffs grow from the middle of their row, and close up when one runs out or is hidden.",
  } },
  { "2.4.2", {
    "We've added Max rank to a rule's Rank: it glows your highest rank of the spell, and follows on its own when you learn a new one.",
  } },
})
