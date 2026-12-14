---
name: care-concept-doc
description: >-
  Use when creating or updating a CONCEPT doc (the "What is…?" plain-language
  layer) for a Care EMR primitive in the Care docs site. Trigger when adding a
  concept page for a model/resource, when a Care change affects what a primitive
  IS or how access to it works (e.g. after merging a Care PR that adds a resource,
  changes a viewset's authorization, or alters permissions/roles), or when the
  user says "write a concept for X", "the concept is too thin / clustered",
  "explain X in plain language", or "the permissions table is wrong". Covers the
  quality bar (the patient concept), distilling the reference doc, the
  permission-table methodology (trace the viewset's real authorization), the Care
  design docs, link/MDX conventions, writing in 3.1 only, and build validation.
---

# Building Care concept docs

A **concept** answers _"What is…?"_ in plain language for **everyone** — clinicians, operators, implementers. It builds a mental model of a Care primitive. It is **not** a technical reference: do not dump fields, types, or API schemas (that is the reference layer's job).

Concepts live at `versioned_docs/version-3.1/concepts/<domain>/<slug>.mdx`. Write in 3.1 only: 3.0 is unmaintained, so leave its pages alone unless the user says otherwise (see the conventions). One concept per primitive — never cluster several resources into one page.

## The quality bar

The gold standard is the template at `assets/concept-template.md`. **Read it every
time.** It defines the section names and their order, and they are not negotiable.

For a worked example of the shape, read
`versioned_docs/version-3.1/concepts/medications/dispense-order.mdx` (every section of
the template) and `versioned_docs/version-3.1/concepts/clinical/patient.mdx`. Treat
these as illustrations only — where an existing page or this file disagrees with the
template, **the template wins**. Study how a great concept:

- Opens with one sharp sentence defining the thing and the role it plays, with the FHIR resource linked on the first mention.
- Lands **one clarifying insight** that prevents a common misconception (patient: _"A patient is not the same as a single visit."_). This insight is what separates a real concept from a generic summary — always find it.
- Says where the reader meets the thing in Care, and how it connects to its neighbours, so it teaches a model rather than lists fields.
- Gives something the reader cannot change one neutral sentence, and leaves API-only fields and screenless scopes to the reference page.
- Stays concise (~40–80 lines), plain, and confident — no spec jargon, no filler.

## Sources

1. **The matching reference doc** (`references/<domain>/<slug>.mdx`) — your factual backbone. Distill it into plain language; do not copy its tables.
2. **The Care backend** (sibling checkout, `../care` / `code/care`) — for the real status/type values and, critically, the permission model (see below).
3. **The Care design docs** (Confluence, space "Care Engineering", "EMR Implementation Docs", page id `15434108`, with a child page per resource). These hold the product intent and the _why_ — read the relevant page when available (via the Atlassian MCP `getConfluencePage`) for framing like governance hierarchies, user groups, lifecycle rationale. Treat them as design context, code as ground truth.

## Page structure

Take the structure from `assets/concept-template.md`. In order:

- Frontmatter: `sidebar_position: <n>` and `description:`. `description:` is required: one sentence of plain text, no Markdown or links, ideally under 160 characters. It is the page's summary in search results and in `/llms.txt`, which is how AI agents choose what to read; CI fails without it. For a concept, use the opening definition: "A patient in Care is a person who is registered to receive care."
- `# <Title>` — the resource name with no domain prefix ("Care Team", not "Clinical - Care Team").
- `## Definition` — 2–4 sentences: what it is, with its FHIR resource linked on the first mention, and the one clarifying insight. No separate FHIR section.
- `## Where to find it` — the pages, tabs or lists where the reader meets it, by their screen labels. Omit it when the resource has no screen of its own.
- `## Key Attributes` — a `| Components | What it captures |` table of what a reader can see or set, in screen terms; `###` sub-sections for attributes that need more, and `### Status` with the **real** statuses as en.json labels when it has statuses.
- `## How it connects` — what it belongs to and links to, and what it is not linked to where readers might expect it. Omit it when the Definition already says it.
- `## Permissions` — see the methodology below. This must be accurate to the code.
- `## Related` — links (always the technical reference; 2–4 closely-related concepts; a flow or a handbook page if relevant).

## Permissions: trace what the viewset actually authorizes

This is the part that is easy to get wrong. **Do not just dump a resource's permission enum** — a permission file often defines permissions a given viewset doesn't use, and clinical resources are gated by _patient_/_encounter_ permissions they don't own. Document what the **viewset actually checks**, using the Care backend as the single source of truth (use exactly the checkout/commit the user points to).

For each concept, build the template's `| Permission | What it allows |` table by tracing:

1. **Find the viewset**: `care/emr/api/viewsets/<resource>.py` (may be in a subdir like `inventory/` or `scheduling/`). Read which authorization each action (create, list, retrieve, update, destroy, custom `@action`s) applies — via base viewset `authorize_*` hooks, `AuthorizationController.call("<method>", …)`, or `get_queryset` access checks.
2. **Trace each authz method to the real permission slug**: read the handler in `care/security/authorization/<resource>.py` (and `base.py`, `encounter.py`, `patient.py` for shared/`*_obj` methods). Handler methods call `check_permission_*([SomePermissions.<slug>.name])` — `<slug>` is the real permission. (E.g. `can_update_encounter_clinical_data` → checks `EncounterPermissions.can_write_encounter_clinical_data`.)
3. **Get the roles**: read the permission's definition in `care/security/permissions/<file>.py`; expand role-list constants (`ALL_ROLES`, `CLINICAL_DATA_ACCESS_ROLES`, …) by reading them. Role constants map to display names: Admin, Administrator, Doctor, Nurse, Staff, Pharmacist, Volunteer, Facility Admin, plus role-org Admin/Manager/Member.

Then write the table: one row per **real** permission the viewset/handler checks, named by its display name ("Can Create Patient"), never the slug — the review checklist forbids slugs in concept pages. In "What it allows", say what it lets the reader do, where it must be held when that matters, and which default roles hold it. Order by action (create, list/read, update, delete, then submit/questionnaire). Add one sentence on the access model (roles granted via org/facility/patient memberships; permissions cascade down the organization tree). Call an organization by the name the screen shows for it — the facility's root organization included, never "root organization". If a resource has no permission gating (open terminology), use a short prose note instead of a table.

A `_clinical_data` split, role lists, and slug names differ between Care versions — always read the checkout in play, never assume.

## Workflow

### Creating a new concept

1. Read the template and the worked examples above.
2. Read the matching reference doc + the relevant Care design page (if available).
3. Build the permission table via the viewset-tracing methodology above.
4. Write to `versioned_docs/version-3.1/concepts/<domain>/<slug>.mdx`, then build.

### Updating for a Care change / PR

1. From the Care diff/PR, decide what changed: the resource's _nature_ (new fields/lifecycle/types → update the conceptual sections) or its _access_ (viewset/authz/permissions/roles changed → re-run the permission methodology for the affected concept(s)).
2. Map the change to concept page(s): a permissions/authz change can affect several concepts (anything whose viewset uses the changed permission). Grep `concepts/` for the slug or permission name.
3. Update only the affected sections of the 3.1 page; preserve the rest. Build, and report what changed.

## Conventions (shared with reference docs)

Read `references/conventions.md` before writing for: domains & slugs, the link rule (`.mdx` everywhere except the translated `patient`/`create-patient`), MDX safety (no `{#…}` heading ids; wrap `{ }` in backticks), which version to write in (3.1 only), and the `npm run build` (all locales) gate. Then return here.

## Language

Write every sentence in **ASD-STE100 Simplified Technical English** — read `references/ste.md`. In short: active voice, present tense, one instruction per sentence, ≤25 words in prose, one term for one thing (taken from `care_fe/public/locale/en.json`), and never a codebase literal where a user-facing label exists ("In Progress", never `in_progress`). A concept is read by clinicians and operators, so this applies to the whole page.
