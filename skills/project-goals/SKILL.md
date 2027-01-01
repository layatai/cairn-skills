---
name: project-goals
description: Define measurable project and subsystem outcomes or report progress against them. Use for project kickoff, priority reviews, goal setting, and status reports that distinguish missing measurements from missed targets.
license: MIT
metadata:
  author: Tai Lay
  version: "0.1.0"
  cairn-category: planning
  cairn-tags: goals,metrics,outcomes
---

# Project goals

Start with who needs a better result and what should improve for them. A shipped
feature may help achieve a goal; its completion doesn't prove anyone benefited.

## Find the existing goals

1. Read `AGENTS.md`, `docs/DECISIONS.md`, relevant `docs/agent/*.md`, and any
   goals, roadmap, or reporting docs they point to. Look at how users interact
   with the project and how it is measured today. Use the existing goals file
   when one serves this purpose; don't create a competing list.
2. Identify the users or operators and the result each needs. Cite what you
   found; label inferred users, outcomes, or priorities as assumptions. Ask the
   owner at most three questions about gaps that could change the goals. Don't
   imply a target, date, or owner is agreed if it isn't.
3. Draft two to four overall goals. Add a subsystem goal only if it has a
   distinct outcome worth tracking; name the parent goal it supports. Keep
   delivery work (such as shipping a dashboard) in a separate task list.

## Write a goal someone can check

Give each goal a stable ID and record these fields:

- **Users and outcome:** Who gains what, and which subsystem it concerns, if any.
- **Metric:** Define the unit and population, including a denominator for rates.
- **Source:** Give a specific report, dataset, or exact runnable command; if no
  source exists, state what must be collected and mark the source as missing.
- **Baseline:** Record the measured value, sample size if relevant, and period,
  or write `unknown`. Don't substitute a guess, a target, or zero for missing data.
- **Target and window:** Give the threshold, measurement period, and review or
  end date. Mark proposed targets as proposed and expired ones as `review due`.
- **Owner:** Name the role or person responsible for checking the goal; if none
  is confirmed, mark it unassigned and ask who will take it.
- **Safety limit:** Name an observable quantity that must not get worse and how
  to check its bound. If the bound or starting value is missing, say so.

Example: Support staff should spend less time clearing duplicate tickets. Measure
weekly median minutes per duplicate from the support time report (baseline: 8
minutes across 40 tickets last week); aim for at most 5 minutes over four weeks.
The support lead reviews it. The share of merged tickets that are later reopened
must stay at or below its 2% baseline. Adding a merge shortcut is a delivery task.

Show the draft, missing inputs, and destination to the owner. Wait for explicit
approval before saving. Update just the relevant section in the existing goals
file, or use `docs/agent/project-goals.md` if no suitable file exists.

## Report status without moving the target

Read the current goals and use their recorded sources for comparable periods.
For each goal, give the current value and period, baseline, target, safety limit
result, and next action. Label missing or incomparable measurements explicitly;
don't report a pass or miss from them. Mark expired targets `review due` even if
a measurement is available. Don't roll dates forward or revise targets without
approval. Keep implementation progress separate from outcome status.

`design-principles` may clarify constraints and `empirical-research` may test a
proposed way to move a metric. Neither is required: use existing decision docs
or confirm constraints with the owner, and use local evidence or mark it missing.
