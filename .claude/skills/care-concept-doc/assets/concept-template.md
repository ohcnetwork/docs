---
sidebar_position: {N}
description: "A {resource} in Care is {one plain-language sentence: the same definition the page opens with}."
---

{/*
This template is the standard for every concept doc. Match its section names and
their order exactly. Delete every comment block before you save.

The H1 is a plain Markdown heading — never centered HTML, which does not render
in MDX. The title is the resource name in sentence case, with no domain prefix:
"Care Team", not "Clinical - Care Team".
*/}

# {Resource}

## Definition

{/*
A clear and concise definition of the resource.
- Explain what it is, its purpose, and how it fits into the overall system.
- Bold the resource name and link its FHIR R5 resource page on the first mention.
  Example: A **[patient](https://build.fhir.org/patient.html)** in Care is a person
  who receives care through your facility or program.
- Link the FHIR page, but never narrate the mapping. Do not write "as per FHIR" or
  "this maps to the FHIR X resource". The link is enough.
- 2-4 sentences. STE rules apply.
- No separate section on FHIR alignment: the link is enough.
*/}

## Where to find it

{/*
Where the reader meets this resource in Care: the pages, tabs or lists that show or
open it, named with their labels from public/locale/en.json. One short paragraph.
Omit the section when the resource has no screen of its own.
*/}

## Key Attributes

{/*
The key attributes the resource stores. Source them from the backend resource spec
(care/emr/resources/<domain>/spec.py) and the frontend form.
Use user-facing names from public/locale/en.json, never code field names.
List only what a reader can see or set on a screen. Fields that only the API uses, and
scopes that no screen shows, belong in the reference page. Something the reader cannot
change gets one neutral sentence, not a row or a section.
*/}

| Components | What it captures |
| --- | --- |
| {Attribute} | {What it captures, in one plain sentence} |

{/*
Add a sub-section (###) for any attribute that needs more explanation, for example
Identifier or Tags. Keep each sub-section short.
*/}

### Status

{/*
Only include this section if the resource has statuses or states.
Describe them in user-readable form, from the en.json display labels, never the
codebase literals. Example: "In Progress", not `in_progress`.
*/}

| Status | Description |
| --- | --- |
| {Status label} | {What the status means} |

## How it connects

{/*
How the resource relates to its neighbours: what it belongs to, what it links to, and
what it is not linked to where readers might expect a link. Example: "A dispense order
belongs to a patient and a pharmacy location, not to an encounter or a prescription."
One or two short paragraphs or a short list. Link each neighbour's concept page.
Omit the section when the Definition already says it.
*/}

## Permissions

{/*
Trace what the viewset actually checks, as "Permissions" in SKILL.md describes. Do
not copy the resource's permission file.
Name each permission by its display name ("Can Create Patient"), never the slug;
the review checklist forbids slugs. Say where it must be held when that matters, and
which default roles hold it.
*/}

| Permission | What it allows |
| --- | --- |
| {Permission name} | {What it lets the reader do} |

## Related

{/*
Link related documentation. Follow the link rule in the shared conventions for
extensions and translated docs. Only link files that exist, or that are being
created in the same run. Omit any line with no target.
*/}

- Flow: [{Flow name}](../../flows/{domain}/{flow-slug}.mdx)
- Concept: [{Other resource}](../{domain}/{other-slug}.mdx)
- Reference: [{Resource}](../../references/{domain}/{slug}.mdx)
