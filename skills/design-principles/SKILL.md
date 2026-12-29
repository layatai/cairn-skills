---
name: design-principles
description: Draft, revise, or apply project design principles that resolve recurring tradeoffs. Use when a team is defining how it makes decisions, reviewing an architectural choice, or clarifying when to make an exception.
license: MIT
metadata:
  author: Tai Lay
  version: "0.1.0"
  cairn-category: planning
  cairn-tags: design,decisions,tradeoffs
---

# Design principles

Write down choices the team expects to face again. A principle is useful if
it changes the answer to a plausible proposal and explains why.

## Find the record before drafting

1. Read `AGENTS.md`, `docs/DECISIONS.md`, and any relevant `docs/agent/*.md`,
   including `docs/agent/design-principles.md`. Follow pointers to the project's
   actual decision or architecture docs. Reuse the existing home for principles;
   don't create a parallel source. If sources disagree, ask which takes precedence.
2. Look at the affected code, tests, and a few recent changes if history is
   available. Look for recurring choices, rejected alternatives, and costs the
   team has actually accepted. Cite a path or change for each observed pattern.
   One implementation choice is not necessarily policy.
3. Ask the owner at most three focused questions about unresolved tradeoffs, not
   facts the files already answer. For example: “When preserving the old format
   adds recurring maintenance, who can approve a breaking change?” Label any
   inference as a candidate. Leave unsupported details open rather than guessing.

## Draft and review

Propose four to six principles in total, retaining approved ones where they still
fit. If there isn't enough evidence, flag gaps instead of padding the list. Give
principles short, stable identifiers so reviews can cite them. For each, include:

- **Situation:** The recurring choice and where it applies.
- **Preferred choice:** Which way to decide when the options compete.
- **Reason:** The project-specific benefit or cost, with evidence or owner input.
- **Exception:** A concrete condition that can justify another choice.
- **Violating example:** A realistic change you'd reject under the normal rule.

For example, in a command-line importer: **DP-01 — Keep old input readable.**
When two input formats express the same data, extend the reader before requiring
users to convert their files, so old automation still works. An announced format
retirement is an exception once migration is available. Reject a new required
header that makes yesterday's valid files fail without a migration path.

If the project has no starting point, offer these as candidates, not policy:
reuse suitable code and libraries already in use; prefer small, reviewable
changes; for a recurring defect, capture the failure in a test before fixing it.
Tie any candidate to a real tradeoff before asking the owner to adopt it.

Show the draft, open questions, and proposed destination. Wait for explicit
approval of that draft before writing anything. Then update only the relevant
section of the existing document and preserve unrelated content. If no suitable
record exists, use `docs/agent/design-principles.md`. Report what was saved.

## Apply an approved principle

Read the current record and cite the relevant identifier or section and path.
Explain how it changes the choice and whether a named exception applies. If no
approved principle covers the decision, or two point in opposite directions, ask
the owner rather than silently adding a rule or choosing an undocumented exception.

`project-goals` can supply intended outcomes and `empirical-research` can test a
contested assumption. Both are optional: use existing outcome docs or ask the
owner what matters, and suggest a small local check if evidence is missing.
