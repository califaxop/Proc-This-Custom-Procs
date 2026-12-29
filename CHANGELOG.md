# Changelog

## 2.10.1

- We've fixed characters with the same first name sharing one list of rules: WoW: Forever names have a surname, and rules are now kept by full name. The shared list goes back to the character whose spells it's for (a Shaman's rules to the Shaman, not to a Warrior of the same name); until then it's under Settings > Copy from.

## 2.10.0

- We've made every choice in the rule window a list: click a condition, its target, a comparison or a look setting and pick from the list that opens under it (click it again to close it). Lists are in alphabetical and number order.
- We've rewritten the rule window's tooltips: each one has a short title and line, then every choice on a line of its own.
- We've added the Enemies condition: [Enemies] [>=] [3] holds while at least 3 enemies in a fight have a nameplate showing (turn on enemy nameplates; it counts as far as nameplates show). When the game hides some nameplates from addons and they could change the answer, it says it can't tell rather than guess.
- We've fixed Copy to this character (Settings) running past the edge of the window; it now sits under the list, and the list is wider for long character and realm names.
- We've fixed a debuff's charges going down twice for one cast when two of your rules watched the same debuff.
- We've fixed the edges of the rule window's group boxes disappearing at some UI scales and while scrolling (they're now drawn one screen pixel thick, as Blizzard draws its own borders), and made the rule window's background solid so the settings window behind it no longer shows through.

## 2.9.1

- We've made Proc This! ready for WoW: Forever 1.60.2 (on the test realm now): it lists both 1.60.1 and 1.60.2, so it won't show as out of date when 1.60.2 arrives. We checked what it uses against 1.60.2's code and nothing it needs changes.

## 2.9.0

- We've added Totem and Pet conditions. [Totem] [Searing Totem] [Inactive] glows while that totem isn't down (any rank), or name an element (Fire, Earth, Water, Air) for any totem in its slot; in combat, when the game hides your totems from addons, Proc This! reads Blizzard's totem frame by your player frame instead. [Pet] [Inactive] glows while you have no pet, or it's dead.

## 2.8.0

- We've added rules for each talent spec: with dual specialization, Primary and Secondary talents each have their own list, and your bars switch with your talents. Your rules stay with Primary; Secondary starts empty. Rules > Rules for shows either list to edit, and Settings > Copy from copies rules from one to the other.

## 2.7.2

- We've fixed the Cooldown Manager's Tracked Buffs moving around with FlareUI: FlareUI's Growth and Proc This!'s Center CDM Tracked Buffs both placed the same icons, and FlareUI kept a slot for buffs hidden in Proc This!, so the icons moved around an empty gap when one came up. Center CDM Tracked Buffs and Hide icons and bars now turn themselves off while FlareUI's or EllesmereUI's Cooldown Manager is on, since they lay out that row themselves; your choices and hidden list are kept for when they're off, and nothing of theirs is changed. Icons another addon fades out no longer take a slot either.

## 2.7.1

- We've fixed the addon's description at the top of the settings window running under the search box when several of our addons are installed: it now stops short of it, in a smaller font on two lines when it's long.

## 2.7.0

- New: Friendly Target and Enemy Target. Click a condition's Who to switch: Self, Any Target,
  Friendly Target, Enemy Target. Target is now called Any Target (saved rules don't change). The row then also needs your target to be friendly (UnitIsFriend)
  or one you can attack (UnitCanAttack); a neutral you can't attack is neither. For buff, debuff,
  health and mana rows; rechecked when your target changes sides (UNIT_FACTION).

## 2.6.0

- New: Spell conditions. [Spell] [Flame Shock] [Not usable] holds while Flame Shock is on cooldown or
  you can't cast it (not enough mana, not known); [Usable] while it's castable and off cooldown. The
  global cooldown doesn't count. Blank spell: the rule's own. Hidden in combat, the game decides,
  as for a rule's own Castable and Off cooldown checks.

## 2.5.0

- New: hide buffs and debuffs in the Cooldown Manager without untracking them (Settings > Cooldown
  Manager > Hide icons and bars: Choose..., or `/pt hide`). Tick one and its icon or bar disappears, for
  something you already see elsewhere (Flame Shock on your target frame and nameplates). It stays
  tracked, so your rules still see it in combat; removing it in the Cooldown Manager's own settings
  would leave them guessing. Its slot stays where it was: drag hidden ones to the end of the Cooldown
  Manager's order and no gap shows.
- New: "Center CDM Tracked Buffs" (Settings > Cooldown Manager). The Cooldown Manager's Tracked Buffs
  grow from the center of their row, and close up around the center when one runs out or is
  hidden above. Its spacing and
  Icon Direction are kept. Turning it off takes a /reload.

## 2.4.2

- New: "Max rank" in a rule's Rank. It glows your highest rank of the spell and follows on its own
  when you learn a new one (put the new rank on your bars). A spell without ranks glows as with Any
  rank. Shared rules keep it.

## 2.4.1

- New: a Changelogs tab in the settings window (the note icon at the end of the icon row): the
  latest changes to each of the author's addons you have installed.
- New: the rule window has Apply and Cancel. "+ Add rule" (or a template) no longer adds an empty
  rule straight away: it's added when you apply it, and Cancel (or closing the window) leaves your
  list as it was. Changes to a rule are saved on Apply too. While the window is open your bars glow
  as the rule you're editing would.
- Fixed: "From a template" names ran over the edges of their button. They're shorter now (Buff
  missing, Debuff missing, Target below 20%, You below 40%, Instant cast, Proc flagged), and the
  button's tooltip says what each one does.

## 2.4.0

- New: each rule has a name of your own (Rule name, in the rule's window), shown in your rules list
  and in Rule conditions. Blank: its spell and rank, as before.
- New: Rank. Pick which rank of the spell glows: Any rank (every button with that spell, as before)
  or one rank (only the buttons with that rank on them). Two rules can glow two ranks of one spell
  under different conditions. Castable checks that rank's own mana cost. The rule's status says when
  its rank isn't on your bars, and /pt buttons shows each button's rank.
- Rules without a name are no longer numbered "Earth Shock (#6)" unless two of them glow the same
  spell and rank.

## 2.3.0

- New: the Cooldown Manager check at login. When the Cooldown Manager is off, or doesn't track a buff or debuff one of your rules watches, a window (in the settings' design) says what to turn on or add, naming them; nothing when all is set. "Don't show this again" makes it a chat line (Settings > Cooldown Manager turns the window back on). `/pt check` shows it any time.

## 2.2.0

- A new settings window in the game's own Settings design, the same with any UI installed: the pages down the left (Rules, Settings, Help), the game's checkboxes, buttons and text boxes, white section headings, a search box. Rules: the list with its buttons beside it; click a rule to select it, Edit rule (or a double-click) opens it in its own window, the editor's full width.
- Fixed: "Use for all rules" in a rule's Look did nothing (its question window was missing); it now asks, then gives every rule that look.
- The Share and Bugs & Feedback windows match.
- FlareUI no longer changes Proc This! (it only styled the window). EllesmereUI's glows and shaped buttons are as before.
- With several of the author's addons installed, each settings window shows them all as icon tabs at its top left: click one for its settings, in the same place.

## 2.1.0

- "Bugs & Feedback" now sits at the top right of the settings window, next to the ×. It opens a window (like Questie's trace export) with the form's link to copy at the top, for bug reports, feedback and feature requests, and for a bug, one line to paste into the form with your version, the game client, what Proc This! sees right now, each rule's status and your rules; never your name, realm or guild. Also `/pt report`. The Help page's button and the Share window's report are replaced by it. The settings window is now solid and comes to the front when opened or clicked: with several addons' settings open, they no longer show through each other.

## 2.0.0 (the development plan: Milestones 1-6)

The first release of the development plan. 1.16.0 to 1.20.0 below were test builds of its
milestones (not published); 2.0.0 is all of them, plus Milestone 6:

- New: `/pt report` puts everything a bug report needs into one text to copy: version and client,
  what the game lets Proc This! see right now, the buttons, each rule's status, the last errors
  caught, and your rules; its "Bug report page" button gives the link to the bug report form.
- New: `/pt debug` prints each rule's status changes as they happen.
- Errors while working out a rule are kept (for `/pt report`) besides showing as "error".

## 1.20.0 (Milestone 5: user experience; test build)

- Each rule in the list shows its live status as a dot (green glowing, yellow the game decides,
  orange can't tell, red error); hover it for why.
- Move rules Up and Down: when several rules glow one spell, the higher one comes first (its look).
- Duplicate a rule; start a rule from a template (buff missing, debuff missing on target, target
  below 20%, you below 40%, instant cast, proc).
- Share rules: export a rule (with the rules it uses) or all of them as text, and import rules
  someone sent you. Imported text is checked field by field and never run.
- Fixed: with no target, a "debuff missing on target" rule glowed.

## 1.19.0 (Milestone 4: button discovery and rendering; test build)

- Glows on action bars built on LibActionButton (Bartender4, ElvUI and others), besides Blizzard's
  and EllesmereUI's.
- Fixed: a button whose bar was turned off could keep its glow.
- Lighter updates: only rules whose spell is on a shown button are worked out, a glow's look is
  set when it starts instead of on every update, and out of combat the safety check runs once a
  second instead of four times (everything has its own event there).
- An item's glow follows the end of its cooldown at once.
- New: `/pt perf` shows how long glow updates take; `/pt buttons` starts with how many buttons each
  kind of bar has.

## 1.18.0 (Milestone 3: spell, item and aura tracking; test build)

- Fixed: a debuff cast at another unit (a mouseover or focus macro) counted as on your target.
- Fixed: switching targets while casting put the debuff on the new target.
- Fixed: a buff cast on someone else counted as on you.
- How long buffs and debuffs last is remembered per character across sessions, and taken from the
  spell's tooltip until it's been seen: a buff cast in combat right after logging in is no longer
  "can't tell".
- Macros with modifier conditions ([mod:shift]) switch their glow at once.
- New: `/pt spell <spell>` (cast time, duration, charges), `/pt buttons` (what each macro reads as),
  `/pt api` (which game functions this client has).
- Every game function is read through one compatibility layer, always protected.

## 1.17.0 (Milestone 2: advanced condition evaluation; test build)

- Conditions the game hides now work when joined by OR ("any one" groups, rules joined by OR):
  the glow shows when any of them holds. Before, two or more of them gave "can't tell" and no glow.
- Several rules for one spell now all count when the game decides them: it glows when any of
  them holds (before, only the first one), in that rule's look, never two glows on top of each
  other.
- More hidden conditions fit in one rule (6 together, up to 4 alternatives).
- Fixed: "Rule X is inactive" could glow when X was active through a branch that couldn't be told.
- A rule used by other rules is worked out once per update.
- Several rules for one spell show their place in the rules list ("Lightning Bolt (#3)"), as
  Rule rows name them.
- A loop between rules names them (A > B > A), and the rule picker no longer offers a rule that
  would make one.

## 1.16.0 (Milestone 1: condition engine reliability; test build)

- Every condition now answers yes, no, "the game decides" (hidden values), "can't tell" or
  "error". "Can't tell" and "error" never light a glow, and never count as yes or as no.
- Fixed: a buff not tracked in the Cooldown Manager counted as **missing** in combat when it had
  never been seen, so a "buff missing" rule could glow while the buff was on.
- Fixed: casting a spell marked the buff of that name as on until combat ended, so "missing" rules
  stopped glowing after it ran out. It's now an estimate that ends with the buff's known duration
  (learned from reads out of combat).
- A buff with charges (e.g. Lightning Shield) isn't estimated as on once you've been hit since the
  cast: the hit may have used it up. It says "can't tell" (no glow); track it in the Cooldown
  Manager for an exact answer.
- Fixed: a spell cooldown the game hides counted as ready, so a rule could glow a spell on
  cooldown. The hidden cooldown now switches the glow itself.
- Fixed: your debuffs on a target were forgotten when you switched targets: switching back to a
  target you'd dotted counted as "not on it". They're now kept per target.
- Fixed: unreadable cooldowns, control or usability no longer count as yes.
- "Rule X is inactive" on a rule that can't be told is now "can't tell" (it counted as inactive).
- The live status says "can't tell" or "error" apart from a plain no, and for each buff or debuff
  where its answer came from: read directly, the Cooldown Manager, or an estimate (with how old).
- Developer docs (DEVELOPMENT.md, API_COMPATIBILITY.md) and offline tests (`tests/`).

Earlier versions: see "Recent changes" in README.md.
