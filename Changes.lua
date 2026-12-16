-- What's new (the Changelogs tab in the settings window, Suite.lua): the latest versions, newest
-- first, in players' words ("We've fixed...", "We've added..."). Updated with each release.
local _, ns = ...
ns.Suite.Changes("Proc This!", {
  { "2.7.2", {
    "We've fixed the Cooldown Manager's Tracked Buffs moving around with FlareUI: FlareUI's Growth and Proc This!'s Center CDM Tracked Buffs both placed the same icons, and FlareUI gave a slot to buffs hidden in Proc This!, so the icons moved around an empty gap when one came up. Proc This! now sets FlareUI's Tracked Buffs Growth to Default at login (From the Middle there turns on Center CDM Tracked Buffs, so the row stays centred), and hidden buffs leave no gap. With EllesmereUI's Cooldown Manager on, Proc This! asks once whether to turn it off so Blizzard's Cooldown Manager comes back (nothing changes unless you say yes); kept on, Proc This! no longer moves or fades its icons (hide buffs in EllesmereUI's settings). Icons another addon fades out no longer take a slot either.",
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
