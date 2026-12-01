-- What's new (the Changelogs tab in the settings window, Suite.lua): the latest versions, newest
-- first, in players' words ("We've fixed...", "We've added..."). Updated with each release.
local _, ns = ...
ns.Suite.Changes("Proc This!", {
  { "2.4.2", {
    "We've added Max rank to a rule's Rank: it glows your highest rank of the spell, and follows on its own when you learn a new one.",
  } },
  { "2.4.1", {
    "We've added Apply and Cancel to the rule window, so \"+ Add rule\" no longer leaves an empty rule behind: a rule is saved only when you apply it.",
    "We've fixed the issue where template names ran outside their button. Hover it to see what each template does.",
    "We've added a Changelogs tab to the settings window (the note icon at the end of the icon row): the latest changes to each of our addons you have installed.",
  } },
})
