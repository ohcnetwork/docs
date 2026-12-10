---
name: care-flow-doc
description: >-
  Use when creating or updating a FLOW doc (the "How do I…?" task layer) for the
  Care docs site. Trigger when adding a walkthrough for a user task (register a
  patient, close an encounter, dispense a medication), when a Care UI change alters
  the steps of an existing task, or when the user says "write a flow for X",
  "document how to do X", "the steps are out of date", or "this flow is missing".
  Covers the quality bar (create-patient), the page structure, sourcing steps from
  care_fe rather than guessing, the manual flow sidebar, link/MDX conventions,
  writing in 3.1 only, and build validation.
---

# Building Care flow docs

A **flow** answers _"How do I…?"_ — it walks a user through one task in the product,
start to finish. It is neither a concept (what a thing _is_) nor a reference (what
fields it _has_). A reader arrives at a flow with a job to do.

Flows live at `versioned_docs/version-3.1/flows/<domain>/<module>/<slug>.mdx`. Write in
3.1 only: 3.0 is unmaintained, so leave its pages alone unless the user says otherwise
(see the shared conventions). One task per page.

A flow is **strictly user-facing**. Clinicians and operators read it. Never put code,
file paths, class names, API endpoints, payloads, database columns or permission slugs
in a flow.

## The quality bar

The gold standard is the template at `assets/flow-template.md`. **Read it every time.**
It defines the section names and their order, and they are not negotiable.

`versioned_docs/version-3.1/flows/clinical/patient/register-patient.mdx` is a worked
example of the shape. Where any page disagrees with the template, **the template wins
and that page is wrong**. Study how a good flow:

- Opens with one sentence naming the task and its end state ("the minimum path from
  search to a saved record ready for an encounter").
- Pulls the conceptual background out into a `:::info Prerequisite` admonition linking
  the concept, so the steps stay uncluttered.
- Separates **what you need before you start** from **the steps themselves**.
- Numbers steps as `### 1. <imperative>` and keeps each one to a single decision.
- Uses a table when a step has a set of fields, not a wall of prose.
- Ends with what the user can do next.

Some older flows still carry an `## API equivalent` section. Do not copy it: flows are
strictly user-facing, and the technical surface belongs in the reference doc.

## Naming

The slug is a kebab-case verb phrase: `register-patient`, `close-an-encounter`,
`record-a-symptom`. A new page's H1 matches it in sentence case: `# Close an encounter`.
Flows sit in a `<module>` folder inside the same `<domain>` folders as concepts and
references: `flows/clinical/encounter/complete-encounter.mdx`.

When you rename an existing flow, change its H1 and its `description:`, but keep its file
name and URL. The site has no redirects and builds with `onBrokenLinks: 'throw'`, so a
moved page breaks every link to it, here and on other sites.

## Page structure

Take the structure from `assets/flow-template.md`. In order:

- Frontmatter: `sidebar_position: <n>` and `description:`. `description:` is required: one sentence of plain text, no Markdown or links, ideally under 160 characters. It is the page's summary in search results and in `/llms.txt`, which is how AI agents choose what to read; CI fails without it. For a flow, start it with "How to": "How to change the performer, unit price, quantity, discounts or note of a Billable charge item from the account."
- Then a plain H1 that names the task as in
  Naming above: `# Close an encounter`, never `# How to …`.
- `## Overview` — one or two sentences saying what the flow does, linking the concept.
- `## Pre-requisites` — what must be true before the user starts, in the user's terms.
  Conditional items start with "If".
- `## Permissions` — a `| Permission | Access |` table, using the human-readable
  permission name ("Can Create Patient"), never the slug.
- `## Steps` — `### 1. <imperative>`, one decision per step. Give the real navigation
  path and the real button labels. Use a table for form fields. Mention a keyboard
  shortcut only if `care_fe/src/config/keyboardShortcuts.json` actually defines one for
  that action.
- `## Expected Outcome` — what the user sees, or what the system creates.
- `## Related` — concepts and sibling flows.

Do **not** add an API or payload section. Flows are user-facing; the technical surface
belongs in the matching reference doc, which the flow can link to.

## Sources

1. **`care_fe`** — the flow is a UI walkthrough, so the frontend is primary. Trace the
   route in `src/routes/` (file-based routes), the page component, the form schema, and the
   navigation labels. Take every user-visible string from `public/locale/en.json`;
   enum display labels use keys shaped `PREFIX__value` (`encounter_status__in_progress`
   → "In Progress"). Never print a raw codebase value in a flow.
2. **`care`** — for the permission the task needs. Trace the viewset's `authorize_*`
   hook to the permission slug the way the concept skill describes, then state it in
   plain words ("a role with **patient create** permission"), never as a slug.
3. **The matching concept doc** — for the framing you link to, not to repeat.

If the UI does not match what you expected, the flow is wrong or the product changed.
Report the mismatch; do not write steps you have not verified.

## The flow sidebar is manual

This is the easiest thing to get wrong. Concepts and references are `autogenerated`
from their folders, so a new file appears on its own. **Flows are not.** The sidebar file
is `versioned_sidebars/version-3.1-sidebars.json`. Inside its "Flows" category there is one
category per domain (key `<domain>-flows`), and inside that one per module (key
`<domain>-<module>-flows`). After adding a flow, add its doc id to its module's `items`,
in the order a user meets the tasks, and add the module category if it is new.

```json
{ "type": "category", "label": "Encounter", "key": "clinical-encounter-flows",
  "items": ["flows/clinical/encounter/create-encounter", "flows/clinical/encounter/complete-encounter"] }
```

Edit the file by hand, changing only the lines you need: a JSON tool that loads and
re-saves it reformats the whole file.

A flow that is not listed there builds cleanly and is invisible on the site.

## Linking

Follow the shared link rule. A flow sits three folders below the version root, so a
concept is `../../../concepts/<domain>/<slug>.mdx` and a sibling flow `./<slug>.mdx`.
Links **to** a translated doc must be extensionless: in December 2026 that included the
patient concept (`../../../concepts/clinical/patient`). Every other internal link keeps
`.mdx`. The set of translated docs changes as locales are added — check the current list
as the shared conventions describe rather than assuming.

## Workflow

### Creating a new flow

1. Read the `assets/flow-template.md` gold standard.
2. Trace the task through `care_fe`, and the permission through `care`.
3. Write to `versioned_docs/version-3.1/flows/<domain>/<module>/<slug>.mdx`.
4. Add the doc id to its module in `versioned_sidebars/version-3.1-sidebars.json`.
5. Build.

### Updating for a product change

1. Decide what changed: the steps (UI moved, labels changed), the prerequisites
   (permission or configuration), or the outcome.
2. Update only the affected sections of the 3.1 page; preserve the rest.
3. Build, and report what changed.

## Conventions (shared with concept and reference docs)

Read `../care-concept-doc/references/conventions.md` before writing for: domains &
slugs, the link rule, MDX safety (no `{#…}` heading ids; wrap `{ }` in backticks),
which version to write in (3.1 only), and the `npm run build` (all locales) gate. That file is the
single copy — do not fork a third version of it here, and do not restate its rules.

## Language

Write every sentence in **ASD-STE100 Simplified Technical English** — read
`../care-concept-doc/references/ste.md`. Flows are the strictest case:

- Steps are commands: "Select **Patients**.", not "The user should select Patients."
- One instruction per sentence, ≤20 words. Never chain with "and then".
- Condition first: "If the appointment has no linked encounter, select **Start
  Consultation**."
- One term for one thing, taken from `care_fe/public/locale/en.json`.
- Write the user's situation, not the data model: "The patient is registered in Care",
  not "The patient record exists".
