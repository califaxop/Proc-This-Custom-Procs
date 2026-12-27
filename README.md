# Proc This!: Custom Procs

**Make any spell light up like a proc, exactly when it matters.**

Pick a spell, set your conditions, and Proc This! puts Blizzard's own proc glow on it the moment they're met. No more watching buff bars mid-fight.

## Highlights
- **Any spell, any rank, or an item:** on Blizzard, EllesmereUI and LibActionButton bars (Bartender4, ElvUI...), macros included. Trinkets, potions and other usable items glow too.
- **Fits your UI:** EllesmereUI found by itself: the glow follows its shaped buttons and you can pick its glow styles (autocast shine, pixel lines, GCD ants...). The settings window is the game's own Settings design.
- **Buffs & debuffs:** on you or your target (any target, or only a friendly or enemy one), active or missing, as many as you like.
- **Groups with AND / OR:** e.g. *(Buff X or Buff Y) and (Debuff Z and Debuff W)*.
- **Spell usable:** glow while another spell is usable, or isn't (on cooldown, not enough mana): Earth Shock while Flame Shock is not usable.
- **Instant cast:** glow while a spell is instant (or isn't): Maelstrom Weapon at 5, Nature's Swiftness, Presence of Mind, Shadow Trance and more.
- **Health, mana, combo points, rage & energy:** compare with >, >=, <, <= or =, e.g. Healing Wave when your target's health is < 40%, Evocation when your mana is < 20%, Eviscerate at >= 5 combo points, Sinister Strike at >= 45 energy. Works in combat too: when the game hides the number, it checks it for you.
- **Rules per character and talent spec:** each character has its own rules, and with dual specialization each talent spec its own list; copy another character's (or the other spec's) in Settings.
- **Rotations:** a priority list of your spells: the next one to press glows on your bars in its own colour. Several per talent spec (single target, AoE), switched with a key binding; shared as text. Nothing is cast for you.
- **Enemies nearby:** glow while at least (or at most) N enemies in a fight have a nameplate showing.
- **Rules that depend on rules:** glow while another of your rules is active, or isn't, e.g. Earth Shock while your Flame Shock rule is inactive.
- **Each rule its own look:** colour (Blizzard's gold, red, green, blue... or any colour you pick), how it starts, steady or pulsing, size and intensity. A "Use for all rules" button copies one rule's look to every rule.
- **Extra checks:** being hit in melee, castable, off cooldown, not stunned, in combat, proc flagged.
- **Your look:** just the glow, glow + shine, or Blizzard's burst; adjustable size and intensity.
- **Live status:** each rule tells you why it is or isn't glowing, and the rules list shows each one's status at a glance.
- **Organise and share:** move rules up and down (the higher one wins), duplicate them, start from templates, and share rules as text with other players.

## Quick start
1. Type `/pt` and click **+ Add rule**.
2. Name the spell, then add your buffs and debuffs.
3. Add those auras to Blizzard's **Cooldown Manager** (Tracked Buffs/Bars) so Proc This! can see them in combat.

## Commands
| Command | Does |
|---|---|
| `/pt` (or `/proc`, `/procthis`) | Open settings |
| `/pt rotation [name]` | The next rotation of your talents on your bars, or the one named (`off`: none) |
| `/pt hide` | Hide buffs and debuffs in the Cooldown Manager (they stay tracked for your rules) |
| `/pt test` | Show every glow for 3 seconds |
| `/pt auras` | List auras and spell IDs (out of combat) |
| `/pt spell <spell>` (or `/pt cast`) | A spell's cast time right now, how long its buff or debuff lasts, and whether it has charges |
| `/pt buttons` | What each macro button (and each button with a rule's spell) reads as right now |
| `/pt power` | What the game lets Proc This! read of your mana, combo points, rage and energy |
| `/pt perf` | How long glow updates take (since the last `/pt perf`) |
| `/pt api` | Which game functions this client has |
| `/pt debug` | Print each rule's status changes as they happen (again to stop) |
| `/pt report` | Bugs & Feedback: the form's link and everything a bug report needs, as one line to paste |

## Good to know
- In combat the game hides auras from addons: **track them in the Cooldown Manager**, or the rule can't see them.
- The Cooldown Manager only tracks **your own** spells' auras.
- Stack counts are hidden in combat, so there are no stack checks: use **Instant** rows instead (e.g. Lightning Bolt is instant = 5 Maelstrom Weapon).
- A rule that **can't tell** (shown in its status) doesn't glow: the game hides that condition right now. Tracking the aura in the Cooldown Manager usually fixes it.
- Found a problem? Click **Bugs & Feedback** (top right of the settings) or type `/pt report`: you get the form's link and the line to paste into it.

## Updates
New versions come out every **Wednesday at 12:00 UTC** (8 PM Philippine time, 8 AM US Eastern). Urgent fixes ship sooner.

## Feedback
Found a bug, have feedback or want a feature? Click **Bugs & Feedback** at the top right of the settings window (or type `/pt report`): it gives you the form's link and, for a bug, a line to paste into it with everything we need. Or [open an issue](https://github.com/califaxop/Proc-This-Custom-Procs/issues/new/choose) directly: there's a short form for each.

## Recent changes
- **2.10.0:** We've added Rotations: a priority list of your spells, and the next one to press glows on your bars. And an Enemies condition (how many enemies nearby).
- **2.9.1:** Ready for WoW: Forever 1.60.2: loads on 1.60.1 and 1.60.2.
- **2.9.0:** We've added Totem and Pet conditions: glow a spell while a totem (or any totem of an element) is or isn't down, or while your pet is out or missing
- **2.8.0:** We've added rules for each talent spec: Primary and Secondary talents each have their own list, and your bars switch with your talents
- **2.7.2:** We've fixed the Cooldown Manager's Tracked Buffs moving around with FlareUI: Center CDM Tracked Buffs and Hide icons and bars now turn themselves off while FlareUI's or EllesmereUI's Cooldown Manager is on
- **2.7.1:** We've fixed the addon's description at the top of the settings window running under the search box when several of our addons are installed: it now stops short of it, in a smaller font on two lines when it's long.
- **2.7.0:** We've added Friendly Target and Enemy Target (click Any Target in a condition): the row holds only while your target is friendly, or one you can attack. Target is now called Any Target (friendly or enemy); your rules don't change. For example, Holy Shock glows while a friendly target is below 50% health.
- **2.6.0:** We've added Spell conditions: [Spell] [Flame Shock] [Not usable] glows while Flame Shock is on cooldown or you can't cast it (not enough mana), [Usable] while you can. For example, Earth Shock glows while Flame Shock isn't usable.
- **2.5.0:** New: hide a buff or debuff's icon or bar in the Cooldown Manager while it stays tracked (Settings > Cooldown Manager > Hide icons and bars, or `/pt hide`), such as Flame Shock you already see on your target frame and nameplates. Your rules still see it in combat. Also new: Center CDM Tracked Buffs, so the Tracked Buffs row grows from its middle.
- **2.4.2:** We've added Max rank to a rule's Rank: it glows your highest rank of the spell, and follows on its own when you learn a new one.
- **2.4.1:** We've added a Changelogs tab to the settings window (the note icon at the end of the icon row). New: the rule window has Apply and Cancel: "+ Add rule" adds a rule only when you apply it, and Cancel drops your changes. Fixed: the "From a template" names no longer run over their button; its tooltip says what each template does.
- **2.4.0:** New: give each rule its own name, and pick which rank of its spell glows (Any rank, or one rank: only the buttons with that rank on them). Two rules can now glow two ranks of one spell under different conditions; Castable checks that rank's own mana cost.
- **2.3.0:** New: a Cooldown Manager check at login. In combat the game hides buffs and debuffs from addons, so Proc This! follows them through Blizzard's Cooldown Manager. When it's off, or doesn't track a buff or debuff one of your rules watches, a window (in the settings' design) says what to turn on or add, and names them; nothing shows when all is set. Tick "Don't show this again" for a chat line instead (Settings > Cooldown Manager turns the window back on). `/pt check` shows it any time.
- **2.2.0:** A new settings window in the game's own Settings design (the same with any UI installed): pages down the left (Rules, Settings, Help), the game's checkboxes, buttons and text boxes, and a search box. Edit rule (or a double-click on a rule) opens the rule in its own window. Fixed: "Use for all rules" (a rule's Look) did nothing; it now asks, then gives every rule that look. The Share and Bugs & Feedback windows match. With several of the author's addons installed, each settings window shows them all as icon tabs at its top left: click one for its settings, in the same place.
- **2.1.0:** "Bugs & Feedback" now sits at the top right of the settings window, next to the ×. It opens a window (like Questie's trace export) with the form's link to copy at the top, for bug reports, feedback and feature requests, and for a bug, one line to paste into the form with your version, the game client, what Proc This! sees right now, each rule's status and your rules; never your name, realm or guild. Also `/pt report`. The Help page's button and the Share window's report are replaced by it. The settings window is now solid and comes to the front when opened or clicked: with several addons' settings open, they no longer show through each other.
- **2.0.0:** A thorough rework of how rules are worked out, in six steps, each tested in game. Conditions answer yes, no, "the game decides" or "can't tell", and "can't tell" never lights a glow (before, an unseen buff counted as missing, a hidden cooldown as ready). Hidden conditions joined by OR glow, and several rules for one spell all count, each in its look. Debuffs are kept per target, casts through mouseover / focus macros and target switches mid-cast go where they went, and buff durations are remembered (and read from tooltips). Glows on LibActionButton bars (Bartender4, ElvUI) too, with lighter updates. The rules list shows each rule's live status; move rules up and down, duplicate them, start from templates, and share rules as text. New commands: `/pt spell`, `/pt buttons`, `/pt perf`, `/pt api`, `/pt debug`, `/pt report`. Full list: CHANGELOG.md.
- **1.15.1:** Fixed: the settings window's text is readable with EllesmereUI installed (EllesmereUI's quest tracker shrinks the game's tracker fonts to 1 px, and the window used them). No EllesmereUI / FlareUI mode settings any more: Proc This! uses EllesmereUI (glows on its bars, its glow styles, its window style) or FlareUI's window style on its own whenever one is installed.
- **1.15.0:** Rules are now kept per character: each character has its own list. On each character's first login it keeps your old rules for the spells and items it has, and Settings > Rules on other characters copies another character's rules into it. New Combo Points, Rage and Energy conditions, and every number condition (Health, Mana, Combo Points, Rage, Energy) now compares with >, >=, <, <= or =: [Combo Points] [>=] [5], [Energy] [>=] [45], [Health] [Target] [<] [40] %. When the game hides the number from addons, the game itself decides whether the glow shows. `/pt power` shows what the game lets Proc This! read on your character.
- **1.14.0:** Items glow too: put a trinket, potion or any usable item in a rule (type its name or ID, or drag it from your bags) and it glows on your bars, as itself or in a /use macro; "Off cooldown" and "Castable" read the item's own cooldown and whether you can use it. Every condition now reads the same way, left to right: [Kind] [Who] [What] [State], e.g. [Debuff] [Target] [Stormstrike] [Active], [Rule] [Lightning Bolt] [Inactive], [Instant Cast] [Lightning Bolt] [Active], [Health] [Self] [Below] [40] %. Missing is now called Inactive; On me / On target are Self / Target. The "Right now" section is now "Current Rule Status".
- **1.13.0:** EllesmereUI and FlareUI modes, turned on by themselves when that UI is installed (Settings, Other UIs). EllesmereUI mode: glows on all its bars, its shape glow on shaped buttons (circle, hexagon, diamond...) in your rule's colour, its glow styles in each rule's Look (pixel lines, Action Button, autocast shine, GCD ants, Modern and Classic WoW), and the settings window in EllesmereUI's style through its own skinning API (your theme, accent colour and font). FlareUI mode: the settings window in FlareUI's style.
- **1.12.0:** Health and mana conditions (you or your target below or above a %; in combat too), "Rule X is active / inactive" conditions, a look of its own for every rule (colour, start, pulse, size, intensity), and shorter commands: `/pt` or `/proc`.
- **1.11.4:** Native look: the settings use the game's own tooltip border in bronze (without FlareUI style).
- **1.11.3:** Lighter in combat: glow checks run at most 20 times a second (still instant to the eye), and nothing runs when you have no rules.
- **1.11.2:** The "Report a bug / suggest" link box is solid now and stays put over the settings window until you close it.
- **1.11.1:** The old SpellGlow carry-over folder is gone (the CurseForge app removes it for you). If you never logged in with 1.11.0, your rules start fresh.
- **1.11.0:** The addon folder is now **ProcThis**. Your rules come over automatically on first login (a small "SpellGlow" carry-over addon shipped alongside for that).
- **1.10.1:** Login message shows `/procthis`; feedback button links to the new repo.
- **1.10.0:** SpellGlow is now **Proc This!**: same addon, same rules and settings. New command `/procthis` (the old `/sglow` still works).
- **1.9.0:** New Instant condition (a spell is instant cast right now) replaces Maelstrom Weapon stack checks; existing stack rules convert.
- **1.7.3:** New "Report a bug / suggest" button in the settings, linking to a short feedback form.
- **1.7.2:** Condition groups (All / Any, joined by AND / OR); Maelstrom Weapon stacks; other stack checks removed.
- **1.7.1:** Glows on spells cast from macros.
- **1.7.0:** New tabbed settings window; unlimited buff and debuff conditions.
