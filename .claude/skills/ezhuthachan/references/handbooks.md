# Handbook pages

Read this when the pages of a session include handbook pages: a patient journey, a staff guide, an entry in "When things go wrong", a handbook's start page, or a whole new handbook. You write a handbook page only when the user asks for one (`existing-docs.md`). The stages run as for any other page. This file adds what is different.

A **handbook** answers _"How does my hospital run on Care?"_. It shows how one kind of
organisation uses Care day to day, written for that organisation's own staff: front
office, doctors, nurses, lab, pharmacy, billing, stores and their own administrator. It
is not for the deployment partner (no installing, go-live plans or server settings), and
not for developers.

The flow pages already say how to do each task. A handbook adds what no flow page says:
who does each step, when, what they hand to the next person, and what the organisation
decides for itself. It names the flows; it never repeats them.

Each handbook is its own unversioned docs plugin in `handbooks/<id>/`, served at
`/handbooks/<id>/`, and shows the flows of the current release, 3.1.

## The quality bar

The Hospital handbook, `handbooks/hospital/`, is the bar. **Read these every time**
before you write: `index.mdx`, `journeys/outpatient-visit.mdx`, `staff/front-office.mdx`
and the top of `when-things-go-wrong.mdx`. The palliative handbook predates the bar; do
not model a page on it.

A good handbook page:

- Lets a new member of staff do their part of the day without leaving the page. This is
  the reviewers' test: could a new front-office clerk, nurse or pharmacist work a shift
  from it?
- Names who does every step. The same step reads the same way in the journey, the staff
  guide and When things go wrong.
- Shows each task as a flow card or a flow link, with 1–3 sentences of context around it,
  never the task's own steps.
- Says the working path: what to do, where, and whom to ask.
- Marks the organisation's own choices as Hospital policy notes.
- Rests every statement about Care on the code, a 3.1 flow page or a named product-owner
  answer.

## Name flows, never copy them

The 3.1 flow pages are the single source for how to do a task. A handbook holds only flow
ids. That keeps one place to fix a step, keeps the repository small, and lets every card
follow its flow page when the page changes.

- `<Flow id="…" />` is a card. It shows the flow's title, its `description:` as the
  summary, and its video: the first YouTube embed in the flow's file. The video plays in
  the card at 16:10, the recordings' own shape, so the subtitles stay in view.
- **Show steps** loads the flow page into the card and shows only its `## Steps` section,
  up to the next H2. A flow with no `## Steps` heading shows in full.
- **Open the full page** goes to the flow page. There a bar offers "Back to <handbook
  page>", "Task n of N" and "Next: <task>", in the order of the cards and flow links on
  the handbook page (`src/components/Handbook/HandbookTrail.js` and `trail.js`). Any link
  from a handbook article to a docs page sets up the bar; it lasts while the tab is open.
- `<FlowLink id="…">text</FlowLink>` is an inline link with the same way back. Use it for
  related or occasional tasks.
- The id is the flow's path under `versioned_docs/version-3.1/flows/`, without `.mdx`:
  `clinical/patient/register-patient`. Only 3.1 ids. Never link a `/3.0/` page.
- Use each id **once per page**, as a card or a link, not both. Both set the same HTML id,
  and a repeat counts twice in "Task n of N".
- At most 3 cards per journey step and about 8 per staff guide (12 were agreed for the
  hospital administrator, who owns most set-up tasks). Use FlowLinks for the rest.
- A task with no 3.1 flow page: add its flow page to the plan and write it first. A flow page
  that is wrong: fix the flow page (3.1 only, in its own commit), not the handbook around
  it. The one exception so far is an optional plugin outside the 3.1 docs (Cash
  Management): its staff guide carries short steps under an "If your hospital uses …"
  heading.

`plugins/handbook-flows/index.js` scans every page under `handbooks/` for `<Flow id>` and
`<FlowLink id>`. For each id it publishes the title, description, URL and video as global
data, and writes one lazy loader, so a card loads its flow only when the reader opens it.
Three things follow:

- An id with no 3.1 flow page stops the build: `handbook-flows: no 3.1 flow page for: <ids>`.
- In `npm start`, restart the dev server after you name a new id or change a flow's title,
  description or video. The plugin watches only `handbooks/`, and a hot reload does not
  refresh its data (seen while building the Hospital handbook). Until the restart, a new
  id fails with `No flow "<id>"`.
- The plugin's `version: '3.1'` option in `docusaurus.config.js` ties the cards to 3.1.
  When a new release becomes current, change it and check every id again.

## Components

Put the imports right after the front matter, only those the page uses:

```mdx
import Flow, {FlowLink} from '@site/src/components/Handbook/Flow';
import JourneyStrip, {Who} from '@site/src/components/Handbook/JourneyStrip';
import JourneyMap from '@site/src/components/Handbook/JourneyMap';
```

| Component | Props | Where |
| --- | --- | --- |
| `<Flow id="…" />` | `id` (required). `open` (default false) shows the steps from the start, with no toggle. The Hospital handbook never uses it: open cards make very long pages. | The task a step or routine is about. |
| `<FlowLink id="…">text</FlowLink>` | `id`. The text is optional; it defaults to the flow's title. | Inside a sentence or a list item. |
| `<JourneyStrip steps={[…]} />` | `steps`: `{title, who, to}` for each step H2, in order. `to` is `'#<anchor of the H2>'`; `who` is plain text. `label` defaults to "Steps in this journey". | Top of a journey page, after the lead. |
| `<Who>Doctor, nurse</Who>` | One plain string, on one line. | The line after each step H2 of a journey. |
| `<JourneyMap stages={[…]} />` | `stages`: `{title, journeys: [{title, to, text, who}]}`. `to` is the absolute route, `/handbooks/<id>/journeys/<slug>`. | The start page only. |

How `<Who>` reads its text (`parseWho` in `JourneyStrip.js`):

- Commas separate staff groups. "or" separates alternatives inside a group: `Doctor or nurse`.
- A note in brackets after a group stays a muted note, commas and all:
  `Hospital administrator (bed), doctor or nurse (departments)`.
- A name that matches a row of `GUIDES` in `JourneyStrip.js` becomes a chip linking to that
  staff guide in the current handbook. Other names show as plain chips. Read `GUIDES` for
  the names it accepts, and write each group so that a row matches.
- Anything but one plain string (markup, or text over several lines) shows as a plain
  paragraph with no chips.

A Hospital policy note is a titled admonition:

```mdx
:::info[Hospital policy]
Decide whether the patient pays before check-in or the consultation, and tell the front office, billing and the doctors.
:::
```

## Page shapes

Every page's front matter has `sidebar_position` and a quoted `description:` (one sentence
of plain text; it is the page's entry in search and `/llms.txt`). Add `title:` only when
the H1 is long or the sidebar needs a shorter label. The start page also has `slug: /`.
The sidebar is autogenerated from the folders, so a new page appears on its own. Each
folder (`journeys/`, `staff/`) has a `_category_.json` with a label, a position and a
generated index; copy the hospital's.

### Start page (`index.mdx`)

An H1 such as "How the hospital runs on Care", and a lead that names the readers. Then:

- `## Patient journeys`: a `JourneyMap`, by stage.
- `## Staff guides`: a `| Guide | Who it is for | Their role in Care |` table.
- `## Where each staff group works in Care`: the menus, by their screen labels.
- `## How to read this handbook`: the cards, Show steps, the bar, Hospital policy notes.
  Update it when a component changes how it behaves.
- `## Before you start`: what must be set up, and by whom.
- `## Related`.

### Patient journey (`journeys/<slug>.mdx`)

1. `# <Journey>` and a lead of 2–3 sentences: who the patient is, where they start, where
   they end.
2. `<JourneyStrip …/>`, one entry per step H2.
3. `## Who is involved`: `| Staff | What they do in this journey | Their guide |`.
4. One `## <Step>` per step, in the patient's order, named as an action ("Give a token").
   Under it: `<Who>…</Who>`, then 1–3 short paragraphs of context (when it happens, what to
   check, what is handed on), then the cards, then any Hospital policy note.
5. `## Variations`: the other routes (a walk-in, an online booking, a no-show), each with a
   FlowLink or a link to another journey.
6. `## When things go wrong`: the 2–5 likeliest problems, one list item each: the symptom,
   the cause, what to do, then "See [<entry heading>](../when-things-go-wrong.mdx#<anchor>)".
7. `## Related`: the other journeys and the staff guides.

### Staff guide (`staff/<slug>.mdx`)

1. `# <Staff group>` and a lead: who the guide is for, and the role they hold in Care.
2. `## Where you work in Care`: the menus and screens they use, by their labels.
3. `## Before your first shift`: their account and role in the right department, their
   counter or location, what the administrator sets up, and what to check after signing
   in. Write other people's set-up as "Your hospital administrator …".
4. `## Your part in each journey`: `| Journey | Your steps |`, linking each step's anchor
   on the journey page.
5. `## Your routines`: `### Start of the day`, `### During the day`, `### End of the day`
   (or the group's own rhythm), with cards for the core tasks and FlowLinks for the rest.
6. `## Permissions you need`: `| Task | What your role needs | Note |`. Use the
   permission's display name from the code ("Can Write Invoice"), never a slug. Say where
   the role must be held, and which default role has the permission or lacks it.
7. `## When things go wrong`, as in a journey.
8. `## Related`.

### When things go wrong (`when-things-go-wrong.mdx`)

`## <Area>` groups (Patients and appointments, Billing and payments, …), then one entry
per problem:

```mdx
### The appointment cannot be cancelled or rescheduled

Why: <the cause, as a fact about the record or the step, with the quoted error message>.

What to do: <the working path, with FlowLinks>.
```

A card or a Hospital policy note may follow. Head each entry with **the symptom the
reader sees, or what they tried to do**: readers look for it that way, and the anchor
stays stable. Write this page last, and add every link into it in one pass, once its
headings are settled.

## Writing

Follow `writing.md` for the house rules: STE for
instructions and plain English for explanations, the words to avoid, bold only for screen
labels, one term for one thing, and no code, paths, endpoints or permission slugs. This
file does not repeat them. The handbook adds these:

- **Say the working path, never what Care lacks.** "Care has no triage screen" becomes "The
  nurse records triage on a triage form that your hospital builds." Rewrite statements
  that Care or a screen lacks something; "Care refuses X when Y" (write the condition or
  the order: "Cancel the bill first. Then cancel the appointment."); "you cannot change it
  later" (write the check: "Check the type before you save."); interface quirks.
- **Keep** quoted error messages, symptom headings, permission tables and default-role
  lines such as "By default, only the Facility Admin role can cancel a bill". They name
  what the reader sees and whom to ask (billjohnc, 14 December 2026). Facts about the
  record stay too: "A revisit does not start a new window."
- **Hospital policy notes** hold a practice that Care leaves to the organisation: paying
  before the consultation, a cancel window, who counts the cash. Phrase it as the
  organisation's decision ("Decide whether…"), never open with what Care does not check,
  and never claim Care enforces it. The organisation's own manual can suggest a note but
  never proves what Care does.
- **Superuser work is not described.** For roles, suppliers, organizations, deleting a
  patient or a user, and installation settings, write "Ask your Care administrator", with
  no steps and no "superuser". Keep two people apart: the **hospital administrator** (the
  organisation's own administrator, who holds Facility Admin in Care) and the **Care
  administrator** (who runs the installation).
- **Devices:** "on a mobile phone", "on a computer or a tablet". Never a pixel width.
- **Terms:** "hospital" (or the organisation's own word) for the real institution, and
  "facility" only for Care's screen or record ("your facility in Care"). This departs from
  writing.md's "facility, never hospital": the reader works in a hospital. Gloss once, then
  use the plain word: "bill (invoice)", "emergency (casualty)". Keep a terms list for the
  handbook and hold every page to it.
- **Names:** none of real hospitals or people, and none from the organisation's manual.
  Use the Ezhuthachan cast (`personas.md`) rarely; most sentences need no names.
- **Links:** between pages of one handbook, relative with `.mdx`
  (`../staff/front-office.mdx#before-your-first-shift`). To concepts and the intro,
  absolute routes (`/concepts/clinical/encounter`, `/intro`): a handbook is a separate
  docs plugin, so a relative path into `versioned_docs` does not resolve. To flows,
  `<FlowLink>`, not a Markdown link. No `{#custom-id}` headings.
- **No media of the page's own:** no screenshots and no video embeds. The cards carry the
  flow videos.
- **English only.** The Malayalam site shows the English pages.

## Accuracy

Every statement about Care rests on the pinned `care` or `care_fe` code (file:line), a
published 3.1 flow or concept page (what it says, not more), or a named product-owner
answer. Pin the commits before research, and record them in the PR.

- **Trace roles; never trust a role name.** Old pages, manuals and research notes can name
  the wrong role. Trace the viewset's authorization to the permission and its roles, as
  `permissions.md` describes,
  and say where the role must be held. Example (care@1711ebe): Can Write Invoice, Can
  Destroy Invoice and Can Manage Locked Invoice (`care/security/permissions/invoice.py:16-56`)
  name `FACILITY_ADMIN_ROLE` and `ADMIN_ROLE` but not `ADMINISTRATOR`; the last two go to
  those two roles alone. `ADMIN_ROLE` is named "Admin", as is the
  role-organization admin (`care/security/roles/role.py:57-67`); the sync matches roles by
  name (`care/security/management/commands/sync_permissions_roles.py:37-45`), so no
  facility can give the "Admin" role. The pages say "Facility Admin".
- **A flow page and the code disagree:** follow the code, fix the flow page in its own
  commit, and say so in the PR.
- **A product bug:** write the page as the code behaves, with what the reader sees. The
  bug goes in the session report and the PR body, not in the page.
- **A missing fact:** leave the sentence out, or make it a Hospital policy note if the
  choice is the organisation's. Never fill a gap from memory, from 3.0 pages, or from what
  seems likely.

## Updating a handbook

- **A flow is renamed, moved or removed.** `grep -rn '<old id>' handbooks`, and point each
  card or link at the new id. If the task is gone, rewrite the step's working path, or
  remove the step with its JourneyStrip entry and every link to its anchor. A flow's new
  title or description reaches its card on its own; re-read the step's context against it.
- **A Care change moves a permission or a step.** Find every page that states it (the
  journey, the staff guides, When things go wrong, the start page's tables) and change
  them together.
- **"The handbook is wrong."** Treat it as a lead. Check the code at a pinned commit. If
  the user and the code disagree, say what you see and ask. Fix every page that says the
  same thing.
- **A new staff guide.** Add a row to `GUIDES` in `JourneyStrip.js` if no row matches the
  group's name, add the guide to the start page's Staff guides table, and link it from the
  journeys' Who is involved tables.
- **A heading changes.** Update every link to its anchor, the JourneyStrip `to`, and the
  staff guides' journey tables. Run check 5 below.
- **A page moves.** Keep a published page's file name; change its H1 and description
  instead. If it must move, add a redirect stub (see Site mechanics).

## A new handbook

For another kind of organisation, such as a clinic or a lab, follow
"Adding a new handbook" at the end of this file: the eight places to change, from the `HANDBOOKS` entry in
`docusaurus.config.js` to the Malayalam navbar label.

## Site mechanics

- **Heading anchors** are hidden on handbook pages, per plugin id, in
  `src/css/care/content.css`. Links to a section still work.
- **Phone screenshots** (at least 1.6 times as tall as wide) show at phone width across
  the site, on flow pages and in Show steps (`src/theme/MDXComponents/Img`).
- **llms.txt** has a Handbooks section built from the folders
  (`plugins/llms-txt/route-rules.js`) and skips `/deployments/**`. Each page's
  `description:` is its entry, and `scripts/check_llms.py` fails a page without one.
  CI also runs `scripts/add_descriptions.py --check`, which reads the folders in its
  `DOC_DIRS`; `handbooks` is one of them, so it covers every handbook.
- **Redirects.** The site is static (GitHub Pages), so a moved route needs a stub page:
  `src/pages/<old route>.js` that returns `<MovedPage to="<new route>" />`
  (`src/components/MovedPage`). Copy one from `src/pages/deployments/`, where the old
  Playbooks routes now redirect to the handbooks. A stub outside `/deployments/` also needs
  its route in the llms-txt `excludeRoutes`, or llms.txt lists an empty page.
- **Malayalam.** Handbook pages are English only, and the ml site falls back to them.
  Navbar labels live in `i18n/ml/docusaurus-theme-classic/navbar.json`. If a handbook page
  is ever translated, links to it must be extensionless (the link rule in
  `.claude/skills/care-concept-doc/references/conventions.md`).

## How the pages get written

For a new handbook or many pages, run the stages with these steps:

1. Research into facts files, each fact numbered for markers: `[[J12]]` journeys, `[[R7]]`
   staff and roles, `[[F:<flow id>]]` a 3.1 flow page, `[[K:<concept>]]` a concept page,
   `[[M:<section>]]` the organisation's manual (practice only), `[[code:<path>:<lines>]]`,
   `[[none]]`.
2. One writer per page, from a shared writer brief: sources, markers, rules, page shapes,
   checks. Every paragraph, list item and table row ends with its markers.
3. Independent reviewers open every marker's source and run the reader test.
4. Fixers apply each finding or reject it with a reason, from the allowed sources only.
5. A lead pass makes the pages agree and adds the links into When things go wrong.
6. Publish: strip the markers (`\s*\[\[[^\]]+\]\]`), refuse any page that still has one,
   and build. For a small update, work directly, but trace each new statement.

## Checks and build

Run from the docs root. If `grep` is a wrapper such as ugrep, use `/usr/bin/grep`. Each
check must print nothing, except check 5's count.

```bash
# 1. Every flow id exists in 3.1 and has a "## Steps" section (a card shows only that)
grep -rhoE '<Flow(Link)? [^>]*id="[^"]+"' handbooks | sed -E 's/.*id="([^"]+)".*/\1/' | sort -u | while read -r id; do
  f="versioned_docs/version-3.1/flows/$id.mdx"
  [ -f "$f" ] || { echo "no 3.1 flow: $id"; continue; }
  grep -q '^## Steps *$' "$f" || echo "no ## Steps: $id"
done

# 2. A flow id at most once per page
find handbooks -name '*.mdx' | while read -r f; do grep -oE '<Flow(Link)? [^>]*id="[^"]+"' "$f" | sed -E 's/.*id="([^"]+)".*/\1/' | sort | uniq -d | sed "s|^|$f: twice: |"; done

# 3. Leftover fact markers, custom heading ids, links to 3.0
grep -rnE '\[\[|\{#|\]\(/3\.0/' handbooks

# 4. A description on every page
for f in $(find handbooks -name '*.mdx'); do sed -n '/^---$/,/^---$/p' "$f" | grep -q '^description: *[^ ]' || echo "no description: $f"; done

# 5. Every anchor resolves: Markdown links with #, and JourneyStrip "to"
python3 -I - handbooks <<'EOF'
import re, sys, pathlib
def slug(t):
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'<[^>]+>|[*`]', '', t).strip().lower()
    return re.sub(r'\s', '-', re.sub(r'[^\w\s-]', '', t))
def anchors(p):
    text, seen = p.read_text(), {}
    out = {'flow-' + re.sub(r'[^a-z0-9]+', '-', i, flags=re.I)
           for i in re.findall(r'<Flow(?:Link)? [^>]*id="([^"]+)"', text)}
    for h in re.findall(r'^#{2,6} (.+?)\s*$', text, re.M):
        s = slug(h); n = seen.get(s, 0); seen[s] = n + 1
        out.add(s if n == 0 else f'{s}-{n}')
    return out
bad = 0
for p in sorted(pathlib.Path(sys.argv[1]).rglob('*.mdx')):
    text = p.read_text()
    links = re.findall(r'\]\(([^)\s#]*?\.mdx)?#([^)\s]+)\)', text)
    links += [('', a) for a in re.findall(r"to: '#([^']+)'", text)]
    for target, anchor in links:
        t = p.parent / target if target else p
        if not t.exists() or anchor not in anchors(t):
            bad += 1
            print(f'{p}: #{anchor} not in {target or "this page"}')
print(f'{bad} broken anchors')
EOF
```

Run the words-to-avoid check from `writing.md` on each changed page too. Then build:

```bash
npm run build                            # docusaurus build: en and ml
python3 -I scripts/check_llms.py build
```

Look for `[SUCCESS]` for both `build` and `build/ml`. `onBrokenLinks: 'throw'` stops the
build on a broken page link, a JourneyMap `to` included, and the handbook-flows plugin
stops it on a missing flow id. A broken `#anchor` only warns, because the config does not
set `onBrokenAnchors`, and JourneyStrip links are plain `<a>` tags that the link checker
does not see. That is why check 5 exists.

Last, open each changed page in `npm start` (restarted after any new flow id). Open a
card's **Show steps**, follow **Open the full page** and the bar back, and check that the
Who chips link to the staff guides.

## Adding a new handbook

Read this when the site needs a handbook for another kind of organisation, such as a
clinic, a lab or a government hospital. Check each file before you edit it: the list was
taken from the code when the Hospital handbook was built, and a file may have changed.

1. `docusaurus.config.js`: add an entry to `HANDBOOKS` (`id`, `label`,
   `path: 'handbooks/<id>'`, `routeBasePath: 'handbooks/<id>'`, `sidebarPath`,
   `sidebarId`). This one entry creates the docs plugin instance, the item in the
   **Handbooks** navbar dropdown, and the `customFields.handbooks` entry. Both
   `src/utils/useActiveHandbook.js` (the navbar's back link and "<label> handbook" badge,
   `src/components/HandbookNavbarBack`) and `src/components/Handbook/HandbookTrail.js`
   (which pages are handbook pages) read that entry, so there is nothing else to wire for
   them.
2. `sidebars<Name>.js`: copy `sidebarsHospital.js` (one autogenerated sidebar) and rename
   the sidebar to the entry's `sidebarId`.
3. `handbooks/<id>/`: `index.mdx` with `slug: /`, `journeys/` and `staff/` with their
   `_category_.json`, and `when-things-go-wrong.mdx`. Write them as this file describes.
4. `plugins/llms-txt/route-rules.js`: add `'/handbooks/<id>': '<Label>'` to
   `FALLBACK_LABELS`. A handbook folder has no `_category_.json`, so without the entry
   llms.txt names the section after the folder. The `handbooks` root is already walked.
5. `src/css/care/content.css`: add `html.plugin-id-<id> .hash-link` to the rule that
   hides heading anchors in handbooks.
6. `src/components/Handbook/JourneyStrip.js`, `GUIDES`: add a row for each staff group
   that has none, and name guides `staff/<slug>.mdx`. A chip looks the doc id up in the
   handbook the reader is on, so an existing row such as `staff/front-office` also serves
   the new handbook's own front-office guide.
7. `i18n/ml/docusaurus-theme-classic/navbar.json`: add `"item.label.<Label>"` with its
   Malayalam text (ask for the wording); without it the ml navbar shows English. The
   hospital also has `i18n/ml/docusaurus-plugin-content-docs-hospital/current.json`;
   copy it for the new id.
8. `versioned_docs/version-3.1/intro.mdx`: link the new handbook in its Handbooks section.
   Check that the llms-txt `siteDescription` in `docusaurus.config.js` still describes the
   handbooks.

Nothing is needed in `plugins/handbook-flows`: it scans every folder under `handbooks/`.

Then run the checks and the full build in "Checks and build" above, and open the new handbook in
`npm start`: the navbar dropdown, the back link and badge, a card's **Show steps**, the
bar on a flow page, and the Who chips.
