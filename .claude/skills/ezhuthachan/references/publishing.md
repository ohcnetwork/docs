# Publishing

Stage 7, plus two jobs that start from published pages: fact-checking an existing page, and finding pages that went stale. Moving the videos to YouTube is part of this stage too; read `youtube.md` when you reach it.

## The docs checkout

You publish from the session's own checkout of the docs repository, `$S/src/docs`, created in `setup.md`. Use a managed checkout for docs even when the user reads Care from their own clones: you have to write here, and their clone is not yours to write in.

Make a branch for the work:

```bash
git -C "$S/src/docs" switch -c docs/<module>-<last four characters of the session id>
```

Read `$S/src/docs/.claude/skills/care-concept-doc/references/conventions.md` again now. It governs where files go, how links are written, and what breaks the build.

## Which versions

Write a page only into the docs versions whose code you verified it against. `versions.json` in the docs checkout lists the versions the site has.

- The usual case is one version: the one the session is pinned to. Since 3 December 2026 that is 3.1. Version 3.0 is unmaintained: leave its pages alone unless the user says otherwise.
- If the module also exists on another version's branch, the page is not automatically true there. Either pin that branch too and verify each fact against it, or leave that version out and say so. Never copy a page into a version you did not verify.

The page skills (`care-concept-doc`, `care-flow-doc`, `care-reference-doc`) follow the same rule.

## Where files go

Choose the domain by the lookup in `existing-docs.md`: the folder of the existing concept this module most resembles. Ask only when two sections fit equally well. The conventions file lists the domains too.

```text
versioned_docs/version-<v>/concepts/<domain>/<slug>.mdx
versioned_docs/version-<v>/flows/<domain>/<module>/<slug>.mdx
static/media/<domain>/<module>/<file>
```

A new flow folder needs a `_category_.json`. Copy the shape of a sibling folder's file: a label, a position, and a key of the form `<domain>-<module>-flows`.

If a page already exists at the target path, you are replacing it. Read the old page first. Anything it says that your facts do not cover is a lead to check, and a possible question, before it disappears.

## Copy the pages

Remove the evidence markers as you copy. They are working notes, not content. A fact id can start with any capital letter, not only E: parallel researchers number their own facts (B for backend, F for frontend, R for runtime), so the pattern takes any of them (PR #111).

```bash
sed -E 's/ ?\[\[(none|[A-Z][0-9]+(, ?[A-Z][0-9]+)*)\]\]//g' "$S/drafts/<slug>.mdx" > "$S/src/docs/versioned_docs/version-<v>/flows/<domain>/<module>/<slug>.mdx"
mkdir -p "$S/src/docs/static/media/<domain>/<module>"
cp "$S/media/out/<slug>"-*.png "$S/src/docs/static/media/<domain>/<module>/"
grep -rn '\[\[' "$S/src/docs/versioned_docs/version-<v>/flows/<domain>/<module>/"   # must print nothing
cd "$S/src/docs" && python3 -I scripts/webp.py static/media/<domain>/<module>
```

Screenshots are committed only as WebP, at most 1440 pixels wide. `scripts/webp.py` converts every PNG in the folder, deletes the PNGs, and changes the pages' `/media/...png` links to `.webp`. Write the drafts with `.png` links as before; the script fixes them. For a re-shot screenshot, copy the new PNG in and run the script again; it replaces the WebP of the same name. It needs `cwebp` (`brew install webp`). A 2x screenshot comes to about 40% of its PNG size this way, and the text stays sharp. Every image ever committed stays in every clone of the repository, so a PNG must not reach a commit, not even one that a later commit fixes: the Media guard check refuses a pull request that adds one (December 2026).

The `.api.json` files stay in the session. They are evidence, not content.

Videos never go into the pull request. Each page that has one carries its hidden marker instead (`media.md`, "Put the media in the pages"); the video stays in the session until it is uploaded. See "Videos on YouTube" below.

## The flow sidebar

Concept pages appear in the site on their own. Flow pages do not: the flow sidebar is a hand-kept list, and a flow that is missing from it builds without error and is invisible.

The file is `versioned_sidebars/version-<v>-sidebars.json`. Inside the "Flows" category there is one category per domain (key `<domain>-flows`), and inside that one per module (key `<domain>-<module>-flows`) whose `items` are document ids:

```json
{
  "type": "category",
  "label": "Workspace",
  "key": "platform-workspace-flows",
  "items": ["flows/platform/workspace/create-a-workspace", "flows/platform/workspace/share-a-workspace"]
}
```

Add the module category if it is new, and list the flows in the order of `plan.md`. Edit the file by hand, changing only the lines you need. Do not load and re-save it with a JSON tool; that reformats the whole file and buries your change.

## Validate

```bash
cd "$S/src/docs"
grep -rlE '</?(content|invoke|parameter)\b|antml:|\{#' versioned_docs --include='*.mdx'    # must print nothing
find static/media -iname '*.png' -o -iname '*.jp*g' -o -iname '*.mp4' -o -iname '*.webm'   # must print nothing
npm ci
"$EZ/bin/withheavy.sh" <session id> npm run build
rm -rf node_modules/.cache/rspack
```

The build is the judge. It builds every language the site has and fails on broken links, broken anchors and MDX errors. Require success for every language. Fix what it reports and build again. Never open a pull request on a failing build, and never validate with a single language.

`npm ci` installs about 1 GB into the docs checkout; tell the user before the first run. The build itself takes under a minute. It runs through `withheavy.sh`, like every heavy job (`media.md`, "One heavy job at a time on the machine"). Clear the rspack cache after each build: it grew to about 6 GB in each docs worktree and filled the disk on 30 November 2026.

When another docs worktree on this Mac already has `node_modules` and the same `package-lock.json`, a copy-on-write clone skips `npm ci` and takes almost no disk. Check first that `./node_modules` does not exist: if it does, `cp` puts the copy inside it, as `node_modules/node_modules`, two copies of Docusaurus load, and every page fails with `ReactContextError at useNavbarMobileSidebar` (Service Request session, 28 November 2026).

```bash
cmp -s package-lock.json <other worktree>/package-lock.json && [ ! -e node_modules ] && cp -cR <other worktree>/node_modules ./node_modules
```

## Record what each page was built from

For each published page, write `$EZ/provenance/<version>/<domain>/<module>/<slug>.md`: the session, the pinned commits, and the facts the page used, each with its claim, repository, commit, path, lines and quote. Copy them from `facts.md`. This is what makes the drift check possible later.

That folder is on this machine only. Ask the user once whether the docs repository should carry this record too, and where; that is a decision for whoever owns the docs site. Remember the answer.

## Open the pull request

This is a gate. Show the user the list of files and the summary below, and push and open the pull request only when they say so.

```bash
cd "$S/src/docs"
git add -A && git commit -m "Add <Module> docs for <version>"
git push origin HEAD
gh pr create --draft --title "[docs] <Module> for <version>" --body-file "$S/pr-body.md"
```

If the push is refused, the user may contribute through a fork. Ask how they normally open pull requests to the docs repository and follow that.

The pull request body says:

- Which pages were added and which replaced an existing page, for which versions.
- The pinned commits of `care` and `care_fe` the pages were verified against.
- How they were verified: from code, by recording against which environment, and which permission paths were confirmed by execution.
- Where the pages differ from the house style on purpose: the language tiers, the full permission path, and any media markup that is new.
- If the pages carry video markers: that the videos are not in the pull request, and that a follow-up pull request adds the embeds once they are on YouTube.
- If the videos are narrated: that the voice is AI-generated, with which service and model, and whose voice it is (see the end of `narration.md`).
- What was left out because it could not be verified, and the questions still open.
- Suspected product bugs found on the way, and flows a defect stops (`writing.md`, "Drafting"). A security finding never goes in a pull request body, which anyone can read: it is reported privately, as `issues.md` says.
- Other open pull requests that touch the same pages, and how they overlap (`existing-docs.md`). When the user asked for several modules at once, the sibling pull requests of the other modules.
- **Links after merge.** A link to a page that exists only in another open pull request breaks this build. Leave the link out, and list it here, with the page and the pull request it waits for, so it is added once both are merged (December 2026).

Then set the pages to `published` in `plan.md`, note the pull request in `session.md`, and go to wrap-up.

When a reviewer asks for changes on the pull request, treat each request like a redo in `writing.md`: check it against the pinned code, change only what it needs, and re-verify any fact you touch. A request that would make the page say something the code does not support is not followed; explain why in the reply.

A pull request branch can be shared: the user, a reviewer or another session may push to it too. Before every push, fetch and rebase on the branch (`git pull --rebase`). Never force-push. Re-read the pull request body just before you edit it (`gh pr view <n> --json body`), and change only your part: another session may have changed the rest since you last read it (December 2026).

## Videos on YouTube

Documentation videos end on the Open Healthcare Network YouTube channel, embedded in the pages; `youtube.md` has the whole procedure. The user's order of work (2 December 2026, confirmed 9 December):

1. The pull request carries the pages with a hidden marker for each video, and no video files.
2. When the user agrees to publish them, each video gets its thumbnail and is uploaded, with the thumbnail set during the upload.
3. A follow-up pull request swaps each marker for its YouTube embed. Build every language before you push it, and push only when the user asks.
4. A page that embeds a removed or wrong video must not be merged.

The upload can come days after the pull request opens, in a later session. Until it does, keep a line in `session.md` saying which videos still wait.

## Verify an existing page

When the user asks you to check a page that already exists, written by a person or by an earlier session:

1. Set up a session and pin the code as usual, for the version the page belongs to.
2. Go through the page and list every statement about Care: each label, step, status, permission, role, shortcut and condition.
3. Check each one at the pinned commit, as in research. Record what you find as facts.
4. Report three lists: confirmed, wrong (with what the code says instead), and could not verify (with what you looked for).
5. Change the page only if the user asks. Then it is a redo.

## Drift

Code changes after a page is published. To find the pages that may now be wrong:

1. Start a session pinned to the current commit of the version's branch.
2. For each provenance file of that version, compare each fact's file between the old commit and the new one:

   ```bash
   git -C "$EZ/repos/care_fe.git" diff --quiet <old commit> <new commit> -- <path> || echo "changed: <path>"
   ```

3. For each changed file, open the cited lines at the new commit and compare them with the quote. The file may have changed somewhere else and left the fact intact.
4. Report per page: still supported, or affected, with the facts that changed and what they say now. List affected screenshots too: a changed label or layout means a re-shoot.
5. With the user's agreement, redo only the affected pages.

A page with no provenance file cannot be checked this way. Offer to verify it as an existing page instead.
