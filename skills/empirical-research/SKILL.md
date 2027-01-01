---
name: empirical-research
description: Check whether a proposed change is worth pursuing using project goals, existing alternatives, and a small reproducible experiment. Use to evaluate feature requests, new dependencies, workflow changes, or claims about an improvement before committing to them.
license: MIT
metadata:
  author: Tai Lay
  version: "0.1.0"
  cairn-category: planning
  cairn-tags: research,evidence,experiments
---

# Empirical research

Test the claim that would change the decision. This is an evaluation, not
permission to implement the proposal.

## State the choice

1. Restate the idea, who would benefit, and the goal or metric it should move.
   Read `AGENTS.md`, `docs/DECISIONS.md`, relevant `docs/agent/*.md`, and any
   linked goals or decision records. Cite the applicable goal, principle, and
   safety limit. If they're not documented, use existing project instructions
   and label the working goal and constraints as assumptions, not policy. Ask
   the owner if an unresolved assumption would invalidate the comparison.
2. Inspect the affected code, dependencies, and tools already in use. Find out
   whether current behavior, an existing option, or a small adjustment already
   addresses the need. Compare the proposal with leaving things as they are,
   including the cost of doing nothing. Explain any conflict with project rules.

## Plan the smallest discriminating check

Use existing trustworthy measurements if they can settle the question. Otherwise
pick the cheapest safe observation, fixture, or local trial whose result could
change your recommendation. Before collecting the measurements, write down:

- **Prediction and decision rule:** Expected result, metric, and how much of a
  difference would justify acting. State what would count against the idea.
- **Baseline and comparison:** Current behavior and candidate measured with the
  same inputs and conditions; state which sources or commands you'll use.
- **Stopping point:** Time, sample, or work cap, plus a stop condition if a
  guardrail fails. Say what you won't learn within this bound.

Share the plan in the conversation before measuring; don't revise the threshold
in response to the results. Use a disposable copy, a local fixture, or approved
non-production data. Ask the owner before any production change or use of paid
resources. If the check needs approval or cannot run safely, don't run it.

## Measure and recommend

Record baseline and candidate observations with sources, exact commands or steps,
conditions, and sample sizes when meaningful. Separate results from inferences.
Report unavailable baselines or failed checks as such; don't treat missing data as
zero or as support for the idea. Leave the real project unchanged.

Give exactly one recommendation: **proceed**, **limited trial**, **change**, or
**drop**. Explain the evidence against the baseline and the agreed or assumed
constraints, the main uncertainty, and the cost of proceeding (e.g. time,
maintenance, or rollback). If evidence is weak, keep the recommendation narrow
and name the result that could change it. Don't start implementing it.

Example: Before adding an index to a local search tool, compare it with the
current search on the same fixture. Predict at least 20% lower median latency
without changing results. Stop after ten matched queries or on a result mismatch.
Report whether the fixture reflects real workloads and what maintaining the index
would cost, even if the comparison meets the latency threshold.

`project-goals` and `design-principles` can help locate relevant commitments;
this workflow doesn't need them. Existing repository guidance plus explicit
assumptions and a bounded check are enough to begin.
