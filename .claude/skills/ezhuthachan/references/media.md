# Media

Stage 6, when the user asked for screenshots or videos. A recording does three jobs at once: it produces the media, it proves the written steps can really be followed, and it shows which API calls the flow makes, which completes the permission path.

Every recording drives a real Care instance and creates real records in it. So the first part of this stage is a conversation, not a command.

When the session's job is deck videos (see `SKILL.md`), read "Videos for the deck" at the end of this file first. The parts about pages, such as step titles that match a page, the API log, and putting media in pages, do not apply to it.

## Agree on an environment

People run Care in different ways, and some do not run it at all. Ask; do not pick. Offer what you saw in the setup check as context ("something is listening on ports 9000 and 4000; is that a Care you want me to use?").

The options:

- **A stack you start for this session**, from the pinned checkouts, natively or in Docker, whichever they prefer. It matches the researched commit exactly, and you can reset its database. It takes the longest to set up.
- **A stack they already run locally.**
- **A provisioned instance**, a hosted Care kept for demos and testing.

A plugin may need a key that the local stack lacks. Then record those flows on demo.ohc.network, with the user signing in there themselves, and say in the pull request body which videos come from it (29 November 2026). demo.ohc.network rotates its refresh tokens: each use of a saved sign-in replaces the token in it. So every script that uses the saved sign-in there saves the session back when it finishes (`await context.storageState({ path: ".auth/<user>.json" })`), or the next run starts signed out (December 2026).

For any instance you did not start yourself, settle two things before you open it.

**1. Which commit is it running?** If the instance runs different code from what you researched, the screenshots will contradict the text. Look at what it reports:

```bash
curl -s https://<backend>/app_version/      # {"version": "<commit>"} when the deployment sets it; "unknown" otherwise
curl -s https://<frontend>/build-meta.json  # when the frontend was built; it does not say which commit
```

The frontend never reports its commit, and the backend does only when the deployment was built to. Whatever is missing, ask the user. If the instance differs from your pin, tell them what that means and let them decide: record anyway and accept the risk, point you at another instance, or move the pin to match the instance and re-verify the facts.

**2. What may you do there?** Get a clear answer from a person, by name, to both of these:

- Does this instance hold any real patient data? If yes, or if nobody can say, do not use it.
- Which data policy applies?
  - **Disposable.** You may create, change and delete anything, and the database can be reset.
  - **Create allowed.** You may create records, and you list them in `session.md` so you can tell yours apart; their names still look real (see "Own your data"). You do not change or delete anything you did not create.
  - **Read only.** You save nothing. Only flows that end before a save can be recorded; say which flows that excludes.

Also ask for an account to sign in with, and what role it has. Each flow is recorded as an account with a real role that can do the task. A page about a task that only a superuser can do is recorded as the superuser, because no role can do it (3 December 2026). Pass the credentials as environment variables for the run. Do not write them down anywhere.

Write the environment into `session.md`: the kind, both URLs, the commit it runs and how you know, the data policy, and who approved it and when. At wrap-up, offer to remember the instance and its policy, never the credentials.

### Starting a stack yourself

Do not follow remembered commands; the repositories document how to run themselves and that changes between versions. Read these at the pinned commit and follow them:

```text
$S/src/care/README.md and $S/src/care/Makefile
$S/src/care_fe/README.md, $S/src/care_fe/tests/README.md and $S/src/care_fe/scripts/playwright-db.sh
```

Before you start a service, install dependencies, or reset a database, tell the user what you are about to run and get their agreement. Installing frontend dependencies takes about 1 GB.

Give a Docker stack its own Compose project name, for example `docker compose -p ez-<session id> -f docker-compose.yaml -f docker-compose.local.yaml up -d --build --wait`, run in `$S/src/care`. Without `-p`, Compose names the project after the folder, `care`, and would share containers and volumes with a stack the user runs from their own clone; a `teardown` would then delete their database. Use the same `-p` for every later command, including `exec`, `stop` and `down`. If the build stops with `DeadlineExceeded` while loading the base image's metadata, pull that image first (the `FROM` line of `docker/dev.Dockerfile`) and build again.

One trap to check every time: the frontend decides which backend to call from its own configuration (`REACT_CARE_API_URL` in its env files, read in `care.config.ts`), and the default in the repository points at a shared hosted backend. A frontend started without changing that talks to the hosted backend, not to your local one. After signing in, confirm which backend the app is calling before you create anything.

Record from a production build of the frontend, not the dev server: build it at the pin with the backend set (`REACT_CARE_API_URL=<backend> npm run build`) and serve `build/` with `npx vite preview --port <port> --strictPort`, on a port no other session uses. The dev server is slow to open a page under load, and it draws TanStack devtools buttons over the app; the kit hides those, but only as a safety net (November 2026).

`manage.py load_fixtures` prints the fixture users' password. Send its output to `/dev/null`; never keep it in a session file.

To pass a secret into a container, export it and name it with no value: `docker exec -e EZ_PASSWORD <container> ...`. Docker then takes the value from your environment. `-e EZ_PASSWORD=<value>` puts the value on the command line, where `ps` shows it to anyone on the machine (December 2026).

A second dependency sits outside the stack. Searches for coded values, such as diagnoses, medicines and the codes in a value set, go from the backend to a SNOMED terminology server, set by `SNOWSTORM_DEPLOYMENT_URL` (`config/settings/base.py` in `care`; read the default at your pin, which in November 2026 was a public server). When that server is down, those searches fail and every flow that uses one breaks, which looks like a product bug. Before you report one, or change a spec, check that it answers:

```bash
curl -s -m 15 -o /dev/null -w '%{http_code}\n' "<SNOWSTORM_DEPLOYMENT_URL>/metadata"   # 200 when it is up
```

If it does not, record the other flows and come back to these later. Your tool may refuse the check itself, because the server is an outside address. Do not work around that refusal: record anyway, and a failed search or save shows in the recording and in `<slug>.api.json`, where you check it.

A third is file storage. The browser uploads a file straight to an S3-style bucket (the `BUCKET_*` and `FILE_UPLOAD_BUCKET` settings in `config/settings/base.py`). Docker provides one; a stack started without Docker has none, and every upload fails. Before recording a flow that uploads, check one upload end to end. Without a bucket, give the stack one with the user's agreement, its keys in environment variables, never in a session file; or record the other steps and say in the pull request which were checked only in the code (November 2026).

### One take at a time per stack

Several sessions often share one stack, and two writing to it at once spoil each other's data and videos. So every recording run, and every off-camera write to a shared stack (a setup script, an API call that creates records), goes through `withlock.sh` from `assets/finishing/`:

```bash
./withlock.sh npx playwright test <spec>      # one take
./withlock.sh python3 ../probes/seed.py       # one off-camera write
```

It holds the stack's lock, `$EZ/locks/<host>-<port>`, named from `EZ_API_URL`, for that one command. It waits while another session holds it, writes your session id into `owner`, and on exit removes the lock only if `owner` still holds your id. Sessions take turns take by take, so run one spec per call; do not hold the lock for a whole stage. Never take the lock with `mkdir -p`, and never remove another session's lock: if the script says the holder's process has ended, tell the user.

Note in the stack owner's `session.md` every session that uses the stack. The owner never stops, resets or rebuilds a stack while another session is noted there; it asks in that session first, or leaves the stack running and says so at wrap-up.

### One heavy job at a time on the machine

Many sessions share one Mac, and on 30 November 2026 they overloaded it until Docker stopped answering. The user's rule since then is to take turns:

- Every heavy job runs through `withheavy.sh`: a recording run, an ffmpeg render, a narration stitch, a docs build, a bulk seed. It holds one lock for the whole machine, `$EZ/locks/heavy`, and first waits for the load to drop. Every session uses the one copy in `$EZ/bin/`; install it from `assets/finishing/` if it is missing (`mkdir -p "$EZ/bin" && cp "<this skill>/assets/finishing/withheavy.sh" "$EZ/bin/"`).
- A take needs both locks. The machine lock goes outside and the stack lock inside, so no session holds a stack while it waits for the machine: `"$EZ/bin/withheavy.sh" <session id> ./withlock.sh npx playwright test <spec>`.
- Run one helper at a time per session.
- Start the frontend (`vite preview`) only while you record, and stop it after.
- Never restart Docker or a container that another session may use. If a stack stops answering, tell the user.

## Set up the recording kit

Copy the kit into the session and install Playwright at the version the product uses, so the two agree on browser builds:

```bash
cp "<this skill>/assets/recording/"* "<this skill>/assets/finishing/withlock.sh" "$S/media/"
[ -x "$EZ/bin/withheavy.sh" ] || { mkdir -p "$EZ/bin" && cp "<this skill>/assets/finishing/withheavy.sh" "$EZ/bin/"; }
cd "$S/media"
node -p "require('$S/src/care_fe/package-lock.json').packages['node_modules/@playwright/test'].version"   # the version to install
npm init -y >/dev/null && npm install --save-dev @playwright/test@<that version>
npx playwright install chromium
```

`ffmpeg` and `ffprobe` must be installed; the kit uses them for the video and the screenshot outlines. Run only tools the session has installed: `npx <tool>` quietly downloads a package when the tool is missing, and `npx tsc` without TypeScript fetches an unrelated one (28 November 2026).

The kit takes its settings from the environment:

```bash
export EZ_FE_URL=<frontend URL>
export EZ_API_URL=<backend URL>            # exactly the URL the frontend calls
export EZ_LOCALE_FILE="$S/src/care_fe/public/locale/en.json"
export EZ_USERNAME=<account>  EZ_PASSWORD=<password>   # per run; each account keeps its own sign-in
```

What is in the kit:

- `kit.ts`: `startRecording(page, slug)` returns a recording with `step()`, `shot()`, `ready()`, `pointer` and `finish()`. `t(key)` gives the text of a label from the pinned locale file and fails on an unknown key. `package.json` gives only a version range; the lock file gives the version care_fe really installs, which is the one the command above reads. `startRecording` also hides the dev server's devtools buttons.
- `blur.ts`: blurs what identifies a person, only with `EZ_BLUR=1`; see "No blur" below.
- `pointer.ts`: a visible cursor that moves along eased paths, clicks with a ripple, and types at human speed. `pointer.type(field, text, { clear: true })` replaces a value.
- `capture.ts`: with `EZ_CAPTURE=1`, the kit records through the browser's screencast at device pixels (2x, so 2880 by 1800 at the default window) instead of Playwright's own video, and logs every mouse move, click, key and page change to `<slug>.events.json`. Playwright's video is too soft to zoom into. Use this when the video will be zoomed or shown large, as deck videos are. It writes no poster and the files are large, so a docs page keeps Playwright's video.
- `login.setup.ts`: signs in through the login page and saves the sign-in as `.auth/<EZ_USERNAME>.json`, so one session can record some flows as a facility admin and others as a nurse. Compare its selectors with `tests/setup/auth.setup.ts` in the pinned `care_fe` before the first run.
- `playwright.config.ts`: 1440 by 900 at device scale 2, video on, one worker. A flow that shows a PDF overrides the scale; see "Report templates and PDFs".
- `example.demo.ts`: the shape of a flow spec. Its keys and URL are placeholders.
- `fakecam.js`: a camera for flows that use one; see "A flow that uses the camera".
- `withlock.sh`: runs one command under the stack's lock; see "One take at a time per stack".

## No blur

Videos, screenshots and thumbnails are not blurred. Every name, number and address on camera is invented, so there is nothing to hide (the user's decision of 4 December 2026, which replaced the "blur everything" rule of 30 November). What keeps a video safe is the data itself: see "Data on camera" below. The one number that is not invented is a fixture user's phone number, which is random and may belong to someone: keep it off screen.

The blur tooling stays for one case. When YouTube removes a video and keeps it removed after an appeal, the user decides what happens to it; if they want it published again blurred, re-record it with `EZ_BLUR=1`, or blur the finished video with `blur.py` (`youtube.md`, "When YouTube removes a video"). Never blur a video before that happens. With `EZ_BLUR=1`:

- The kit blurs, in the browser while it records: patient names; contact details (phone numbers, e-mail addresses, addresses); IDs and birth dates (ABHA and Aadhaar numbers, MRNs and record IDs, dates of birth, QR codes, passwords and tokens); and photos and clinical images (uploaded photos, document previews, a camera view).
- Names come from `EZ_BLUR_NAMES` (comma-separated), or from `cast.txt` in the media folder, one name per line: list every cast patient. Add a patient a spec creates off camera with `startRecording(page, slug, { blur: { names: [name] } })`.
- It names no Care component, so it survives UI changes. It judges each text, field and image as it appears, before it is painted: number and e-mail patterns, the cast's names, and the value next to a label such as "Date of Birth", "Address" or "MRN". It reads labels in English; add other label words with `{ blur: { labels: [...] } }`.
- Screenshots from `rec.shot()` and the poster come from the same page, so they are blurred too.
- The blur is a safety net, not a check. A name missing from the list, or a value in a layout the rules miss, stays readable: look at the frames.

## Write one spec per flow

Name it `<flow-slug>.demo.ts`. Start from `example.demo.ts`.

**Keep the spec and the page in step.**

- Each `rec.step()` title is the step heading from the flow page, word for word. The captions come from these titles.
- Find elements by label key with `t()`, taken from your facts. Never type the English text into the spec. The same spec can then record in another language by pointing `EZ_LOCALE_FILE` at that locale file.
- Take a screenshot at each step that a reader would want to see, with `rec.shot({ highlight: <the element the step is about> })`.

**Record only what a person can do.** A viewer must be able to repeat everything they see.

- Sign in as an account with a real role that can do the task. Only a page about a task that only a superuser can do is recorded as the superuser, and its page opens with "Only a superuser can …" (3 December 2026).
- One `page.goto`, at the start, to the screen where the flow begins. Reach every later screen by clicking: the sidebar, a tab, a row, a breadcrumb.
- Call `rec.ready()` once that first screen has loaded, before the first pointer move. The video and the captions then start there, not on the app's loading screen. Wait for `networkidle` first: the app refreshes its sign-in after the first paint and shows the loading screen again for about a second (29 November 2026).
- Use `pointer.click()` and `pointer.type()`, so the cursor travels and text appears as typed. Plain `click()` and `fill()` are for setup the camera never sees.
- Never use `page.evaluate` or a direct API call to do a step of the flow.
- After typing into a search or picker, wait for the options and click one. Do not press Enter blind.
- Use only keyboard shortcuts that the page documents.
- Rehearse a flow that saves: put the final click behind `if (process.env.EZ_DRY === "1") return;` and run with `EZ_DRY=1 EZ_SHOTS_ONLY=1` until it passes. A failed take after a save leaves records behind, and some links cannot be undone in the product.

**Selectors that mislead** (Care 3.1, November 2026):

- A button with a shortcut badge has the letter in its accessible name ("Add Item A"). Match it with a regex anchored at the label, ``new RegExp(`^${t("add_item")}( |$)`)``, not `exact: true`; the error context's snapshot shows the real name.
- Picker popups also have the dialog role. Find a side form by its title heading, not by the role alone.
- Some names render twice, one copy hidden: add `.filter({ visible: true })`.
- In a coded search, an option's name can start with the synonym that matched ("Appendectomy Appendicectomy"), and the added row can show the synonym. Use the name a dry run shows.
- When a search opens in a popover with its own input, wait for that input and type into it. A click can land while the popover still moves, and the typing is lost.
- A combobox keeps its search text after Add. Clear it before typing the next name.

**Own your data.**

- Do the preparation off camera: if the flow needs a record that another flow creates, make it before the recorded page opens, in a separate browser context or through the API.
- Each flow creates what it changes. Do not rely on what another recording left behind.
- Respect the data policy. Under "create allowed", list what you create in `session.md`.
- Before the final takes, clear what dry runs and failed takes left behind, and record in an order where earlier records belong in later lists. The first Referral takes showed 22 near-identical referrals on one encounter (27 November 2026).

**Data on camera.** Viewers anywhere should read it as real, and nothing in it may point at a real person.

- Every name a viewer can see looks real and is easy to read anywhere: patients, staff, the facility, and usernames, which show in the sidebar. Fixtures too: rename them off camera with a script in `$S/probes/`. Never "Demo" or "Test"; the product team had a set of videos re-recorded for that (27 November 2026).
- Rename every fixture account when you seed the stack, not flow by flow, and the superuser too. Use globally familiar names, agree them with the user, and add them to `personas.md`. Change each account through its own profile and keep the usernames. An account you never sign in as still shows up in other people's lists: a responsibility's Users list showed "Department Member", "Department Manager", "Department Admin", "Care Administrator" and "System Administrator" in three published videos until they were renamed and retaken (11 December 2026).
- Fixture users' phone numbers are random and may be real. Keep them off screen: when a flow shows a user's profile, contact details or a member list with numbers, record as, or show, an invented staff member instead of a fixture user (4 December 2026).
- A phone number you enter is one of the placeholders in `personas.md` (`+91 90000 000NN`), which look reserved; otherwise leave the field empty. Never invent another number: it may belong to someone. Invent addresses down to the town: a real street, town or PIN code can still point at someone's house.
- Never type an Aadhaar or ABHA number, or another government identifier, even an invented one. Leave the field empty, or leave that step out of the recording.
- Do not tag demo patients with the module's name. Tags show in the patient header.

**Report templates and PDFs** (3 December 2026):

- A report template on camera looks like Care's own printouts, with data in every section: facility name and logo, the document title, a label and value block for the patient, sections under rules, tables, and a footer. An empty section reads as a broken template.
- The report renderer loads fonts and images only as `data:` URIs: a font or logo from a URL does not load. Embed them in the template.
- A PDF must fill the report viewer. At device scale 2 the headless PDF viewer lays the page out at half size in a corner. Record a flow that shows a PDF at scale 1, in the full Chromium, which has the PDF viewer (the default headless shell shows "PDF Preview Not Available"): `test.use({ channel: "chromium", deviceScaleFactor: 1 })` in that spec.
- A print preview may start from the patient list.

**The cast.**

- Use invented people, the same small cast in every recording, from `$EZ/personas.md`. If it has none that fit, propose a few authentic, globally understandable names, get the user's agreement, and add them. The file is shared by every session: add lines, never rewrite it.
- Copy the names you use into `session.md` and `cast.txt`, and brief helpers from that copy, with the standing rules about names and addresses. A helper reads neither memory nor `personas.md` reliably (28 November 2026).
- On a shared stack, look up each cast name first. A name that is taken, or exists several times, belongs to another session: leave that patient alone, and ask the user before adding to the cast.

**Known traps when seeding data, as of care ddfd840 / care_fe 5e02f9a.** Re-check each against the pinned code before you rely on it, and drop the ones that no longer hold.

- Give each cast patient two patient tags, such as "Regular follow-up" and "Outpatient clinic". With none or one, the 3.1 patient header wraps the name. Look at the header in the first screenshot.
- The fixture superuser shows in member pickers and member lists ("Admin User", "System Administrator"). Give it a realistic name when you seed (11 December 2026), or remove its facility membership.
- Usernames refuse dots: only letters, digits, "-" and "_". Renaming a user in the database to get one makes Care's lookup by username return 404, so that user's profile page breaks on camera.
- A patient may have only a few active encounters per facility (`MAX_ACTIVE_ENCOUNTERS_PER_PATIENT_IN_FACILITY`, 5 by default). Close the encounters a recording opens once its take is accepted.
- Set the level types on the fixture government organizations (the state: `govt_org_type` "state" and `govt_org_children_type` "district"; the district: "district"), or area labels read "State" or "Government".
- A location created through the API ignores `organizations` in the body. Link its departments with `POST .../location/{id}/organizations_add/`, as the UI does.
- After a take changes a location's **Inventory Usage** in Settings through the pencil on the location's row, the location's own pages first act on the old value: **View Prescriptions** lands on the Overview with the "aren't available here" notice. Open the location and use **Edit** next to its details instead, which keeps the location read live (care_fe 3362288, 11 December 2026).
- Facility staff cannot read a patient until it has an open encounter. Create its first encounter before tagging it, and keep one open before recording a flow that opens a completed encounter.
- A role held only in the facility's root organization does not pass checks that walk up from a department, such as the organization of a tag, a questionnaire or a location: the root is not above the departments. Give a recording account its role in the department the flow uses.
- In the frontend's `.env.local`, `REACT_CARE_URL_MAP` must be valid JSON (`{}`); an empty value stops the frontend at start.
- An order made off camera through `service_request/apply_activity_definition/` needs `title`, `category` (the activity definition's `classification`) and `code` in its `service_request` body, as the form sends them. Without `category` the save rolls back with a 500 (care e76d620, 9 December 2026).
- `schedule/{id}/set_charge_item_definition/` needs `re_visit_allowed_days` as a whole number (0 for none) and `re_visit_charge_item_definition` (null), as well as the definition's slug. Booking on that schedule then adds the charge item to the appointment.
- Care checks overlapping hours only within one schedule, so a second schedule for a shared practitioner can sit beside another session's template without editing it. Put it on a day that session does not record (9 December 2026).

**A flow that uses the camera.** The recording browser has no camera, and Chromium's own fake camera shows a green test pattern with a running timecode, which then fills the video, the screenshots and the uploaded photo (30 November 2026). Use `fakecam.js` from the kit instead:

- Render an invented, realistic document from HTML, such as a referral letter for a cast patient photographed on a desk, and save it as JPEG.
- Inject it before the first page loads: `page.addInitScript({ content: fs.readFileSync("fakecam.js", "utf8").replace("__IMG__", "data:image/jpeg;base64," + jpg) })`. The page then has two cameras that film the image with a slight drift.
- Care shows the camera picker only when there is more than one camera, so a step that chooses a camera can now be shown.
- Name the photo after what it shows.

**A flow that uses the microphone.** Give the browser a spoken WAV file as its fake microphone, with an invented line in a synthetic voice, such as a dictated set of vitals for a cast patient. In that spec: `test.use({ permissions: ["microphone"], launchOptions: { args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-audio-capture=<absolute path>.wav%noloop"] } })`. `%noloop` plays the file once (Filly, 29 November 2026).

**A video call on camera** (3 December 2026):

- A face on camera comes only from a generic photo the user provides, shown through `fakecam.js`. Never generate a face, and never show a patient's.
- Leave the call page through `about:blank` before the page closes, or the next take shows ghost participants. `rec.finish()` does this; do the same in any helper that opens a call off camera.

**Keep it watchable.** Aim for under a minute: record the essential path and leave optional steps out. Never split a flow into two pages to shorten its video; the user's goal sets where a flow ends ("Finding the flows" in `research.md`). Assert only what you need in order to wait for the screen to settle.

## Run and inspect

```bash
H="$EZ/bin/withheavy.sh $(basename "$S")"
$H ./withlock.sh npx playwright test create-a-workspace                  # one flow, one take
EZ_SHOTS_ONLY=1 $H ./withlock.sh npx playwright test create-a-workspace  # screenshots only, no video, faster
```

Before a final take, check `uptime`; `withheavy.sh` also waits for the load to drop. A loaded machine slows the app and stretches the video: flows of about 50 seconds took 80 to 110 at a load average of 30 to 70 (27 November 2026). Retake long videos when the load has dropped.

Each flow writes to `$S/media/out/`:

| File | What it is |
| --- | --- |
| `<slug>.mp4` | The video |
| `<slug>.poster.png` | Its poster frame |
| `<slug>.vtt` | Captions, one cue per step; narration replaces them with subtitles of the spoken words |
| `<slug>.api.json` | The API calls the flow made, with status codes |
| `<slug>-1.png`, `<slug>-2.png`, ... | Step screenshots, with the target outlined |

Look at the results before you call them done. Open every screenshot. Pull frames from the video at a few caption times and look at those too:

```bash
ffmpeg -loglevel error -y -ss 4 -i out/<slug>.mp4 -frames:v 1 out/check.png
```

Check that the cursor is visible, the right element is outlined, nothing is half-loaded, and no fixture user's phone number or other real detail is in the frame.

An error toast that has nothing to do with the flow, such as a "Not Found" from a request in the background, can be cut from a documentation video: cut its frames as for magnified frames below, and move the later captions back. A toast the page describes, such as the message after a save, stays (27 November 2026).

Two traps when a live video, such as a camera view, is on screen:

- **Magnified frames.** A `rec.shot()` over the playing video made Playwright's recording show a magnified corner of the page for about a second. Find it as a large change from one frame to the next that changes back, cut those frames (`select='not(between(n,A,B))',setpts=N/30/TB`), and move the later captions back by the same time.
- **Heavy screenshots.** A photo compresses badly as a PNG: a camera screenshot came to 4.7 MB at 2x. Leave it as the kit saved it. At publishing, `scripts/webp.py` turns every screenshot into a WebP at most 1440 pixels wide, and that photo comes to about 0.1 MB (`publishing.md`, "Copy the pages").

An empty `api.json` after a flow that clearly loaded data means the app is calling a backend other than `EZ_API_URL`. Stop and find out which. The kit matches API calls by the text of `EZ_API_URL`, so `localhost` and `127.0.0.1` do not match each other: set it to exactly the URL the frontend calls.

## Finish: speed up, zoom and frame

A deck video, or any video the user wants with the zoom-in look, is finished from a 2x recording (`EZ_CAPTURE=1`) with the scripts in `assets/finishing/`. Documentation videos are not: they stay Playwright's plain video, narrated and subtitled.

```bash
cp "<this skill>/assets/finishing/"* "$S/media/"
cd "$S/media"
"$EZ/bin/withheavy.sh" <session id> ./finish.sh out/<slug>.mp4   # or out/<slug>.mp4:<final name>, several at once
```

Each step runs through `withlock.sh`, so a render waits for a take on the same stack and never slows one down; `withheavy.sh` around it keeps it from running beside another session's heavy job. Set `EZ_API_URL` as you did for recording.

- `retime.py` speeds the recording up. Movement plays 1.8 times faster, a stretch where nothing changes is cut to 0.8 seconds, and the last screen holds 1.5 seconds. Pass `--speed`, `--still` or `--end` after a second colon: `out/x.mp4:x:--speed 1.5`. Each applies to the whole video: `--still` cannot shorten one stretch and leave the others; cut that one stretch from the finished file instead. When the user asks for a brisker cut, `--speed 2.4 --still 0.65 --end 1.2` is the one they approved for deck videos (December 2026).
- `zoom.py` puts the app in a rounded window with a light shadow, 1920 by 1304, over the deck slide's own grey (#f2f2f2), so on a slide only the window and its shadow show. Any window is scaled to leave 48 px around it; 1600 by 1000 shows at 1822 by 1140. `--theme` picks another background: `white` for a white slide, or the wallpapers `care` (Care UI's emerald) and `blue`. It zooms in where the clicks, the typing and a resting cursor are, follows the cursor, and zooms back out when the screen is replaced. `--plan-only` prints the zoom shots, `--skip N` leaves out a shot that looks wrong, and `--plain` frames without zooming.
- `frame.py` frames a 1x video the same way (it takes the look from `zoom.py`, so copy both), and scales a phone recording (taller than wide) to 884 by 1920 without a frame.
- `cut_blank.sh` cuts, from a finished plain video, the frames where the page is blank or a loading skeleton: `./cut_blank.sh final-plain/<name>.mp4`. It keeps the uncut file in `out/fast/` and prints the frames it cut. Check that list: an empty state meant to be on screen would be cut too. `CROP` sets the area it measures for a layout other than an encounter or history page. It cuts the finished file, so run it again after a re-render. It merges each run of frames into one cut, `between(n,a,b)`: one cut per frame ran out of memory at about 100 cuts (December 2026).

`finish.sh` writes `final-zoom/<name>.mp4` and `final-plain/<name>.mp4`, and a contact sheet, `out/fast/<name>-sheet.png`. `MODE=plain` renders only the plain one, as deck videos need now. A phone recording gets only the plain one. Look at the sheet and at a few full frames before you call a video done: it opens on a settled screen, shows no error toast or spinner, and each result stays on screen for about a second.

If you change these scripts, three ffmpeg traps:

- A still image looped as an input (`-loop 1`) runs at 25 frames a second unless you pass `-framerate`. Combined with 30 fps video through `zoompan`, the result plays 1.2 times too fast and freezes at the end. The scripts pass `-framerate 30`. After a change, check that a finished video lasts exactly as long as the sped-up one.
- Current ffmpeg (9.0 when this was written) no longer has `-filter_complex_script`. Pass a filter file as `-/filter_complex <file>`.
- ffmpeg and Playwright read standard input. In a `while read` loop they swallow the rest of the list. Give ffmpeg `-nostdin`, and give both `< /dev/null`.

## Several recorders at once

When many videos are wanted, hand them to helpers (subagents), each with a batch of videos. Since 30 November 2026 a session runs one helper at a time ("One heavy job at a time on the machine"), so a helper starts when the one before it has finished:

- Write a brief in `$S/media/` that every helper reads first: the URLs, the accounts by role (credentials stay in the environment), the cast and the standing rules about names and addresses, the story of each video, the data rules in "Own your data", how to check the result, and what to report. A helper knows nothing else.
- Record one at a time. Browsers recording at once make one another's videos stutter. Every take, off-camera write and render goes through `withheavy.sh` and `./withlock.sh`, which also queue other sessions' helpers behind one another: `EZ_OUT=out/<run> "$EZ/bin/withheavy.sh" <session id> ./withlock.sh npx playwright test <spec>`. Tell helpers that waiting for a lock is expected, and that they never remove one.
- Give each run its own output folder (`EZ_OUT=out/<run>`), so runs do not overwrite one another's files.
- Each helper uses cast patients it has checked are free on the stack, creates their encounters off camera, and changes nothing it did not create.
- Anything created on camera gets a real-sounding name, the kind a hospital would use for a form, a workspace, a schedule or a value set.

## When the screen does not match the page

If a step cannot be performed as written, the page is wrong or the instance runs different code. Do not quietly bend the spec until it passes.

1. Find out which it is: compare the instance's commit with your pin, check the terminology server (see "Starting a stack yourself") when the step searches for a code, and re-read the code for that step.
2. If the page was wrong, correct the fact, then the page, then the spec, and send the page through review again.
3. If the instance differs from the pin, tell the user.
4. If one flow fails, carry on with the others and report the failure.

## Use the API log

Take each `<slug>.api.json` back to the permission path of that flow, as "Confirming at runtime" in `permissions.md` describes. This is where missed gates are caught. If the user agreed to proof runs, do them now.

## Narration

Documentation videos are narrated and subtitled, and stay plain (no zoom). Do it now, before the media goes into the pages; see `narration.md`.

## Put the media in the pages

Decide the domain and module folder first; they are set in `publishing.md`. Screenshots are published under `/media/<domain>/<module>/`.

Videos are never committed (the user's decision, 2 and 9 December 2026): every file ever committed stays in every clone. The page gets a hidden marker where its video will play, directly under the Overview heading, where existing flow pages have their embed:

```mdx
{/* video: /media/<domain>/<module>/<slug>.mp4 (YouTube embed follows in a later PR) */}
```

It is an MDX comment, so the built page shows nothing there. The path ends in the video's slug: the finished video stays in the session, in `$S/media/narration/out/<slug>.mp4` with its `.vtt` once it is narrated, and `manifest.py` finds it there by that name. The video is uploaded to YouTube, and a follow-up pull request swaps each marker for its embed; `youtube.md` says how, and when. Leave the poster out: YouTube shows the thumbnail.

A screenshot goes right after the step it shows:

```mdx
![The Create workspace button in the workspace list](/media/<domain>/<module>/<slug>-1.png)
```

The draft links the PNG the kit wrote. The published page links a `.webp`; `scripts/webp.py` changes the link when it converts the file.

Write alt text that says what the image shows, for readers who cannot see it. Leave quote marks (' and ") out of it: the build escapes them twice, and the page shows the escape codes (Questionnaire Response session, 28 November 2026).

The screenshot markup passed the docs build for every language on 20 November 2026, and the marker on 3 December 2026. The build is still the judge each time: if it rejects something here, fix or remove it and say so in the pull request.

Set each recorded flow to `recorded` in `plan.md`.

## Videos for the deck

When the session's job is videos for the deck at deck.ohc.network, the same kit records them. The user set these rules between 24 and 27 November 2026; follow all of them:

- **What to make.** The deck's existing videos, remade on the current Care screens (ask which slides; in November 2026 they were slide 16 onward of the Canva deck), and one video for each main new feature of the release when asked. Each tells one small story that shows what a feature is for, to hospital decision makers. When the user asks for a comparison, show the variants first: for workspaces, two or three different workspaces before the work in one of them.
- **Data that looks real.** Realistic invented names for people, patients and everything created on camera; no real hospital or person, and never "Test" or "Demo". Nothing is blurred.
- **Silent.** No voice and no captions, unless the user asks for them (`narration.md`).
- **Sped up like the originals.** About 15 to 30 seconds after the speed-up; the raw recording is usually 1.5 to 2.5 times longer. `retime.py` does this; the brisker settings above are for when the user asks for a faster video.
- **Sharp.** Record with `EZ_CAPTURE=1` and a 1600 by 1000 viewport (set `viewport` in `playwright.config.ts`).
- **On the slide's grey.** The app in a window with rounded corners (28 px, `CORNER` in `zoom.py`) and a light shadow, as large as the frame allows, over the slide's own background colour, 1920 by 1304: no coloured border or wallpaper. The slides were #f2f2f2 in November 2026; check the slide in Canva before rendering (sample a screenshot), and use `--theme white` for a white slide. The shadow must fade out inside the frame, or the video's edge shows on the slide. `zoom.py` does all this by default. Coloured wallpapers (a blue-to-mint gradient, Care emerald, muted blue) were tried and set aside on 27 November.
- **Plain only.** No zoom version unless the user asks for one again: render with `MODE=plain` into `final-plain/`. A phone video (a phone-sized viewport, 442 by 960 worked, with `isMobile: true`) is a plain screen recording with no frame, like the deck's original.
- **Show one first.** When the look changes, render one video and show it, with a mock-up of it in its slide, before rendering the rest. Then send each video as soon as it is ready, with where the file is. The user takes the files straight from the output folders. A re-render reuses the sped-up file and plan (`RETIME=0`), so the timing stays as approved; keep the previous files in a dated folder.
- **File names.** The feature name only, in lower case, such as `bed-management.mp4`: no product, version or slide prefix such as `care31-` or `slide-22-`. A file that is not finished starts with `in-progress-`.
- **Clean frames.** Each video opens on a settled screen and shows no error, spinner or flash. Cut a flash that only the recording caught (a code or a message that appears for a moment) from the raw recording before finishing, and shift the times in `<slug>.events.json` by the length removed. Tabs and pages show a loading skeleton for a fraction of a second as they open, even when every screen was visited off camera, because the app refetches; after the plain render, run `cut_blank.sh` on the video. A file preview's loading spinner is not caught by it: look for it on the sheet and cut its frames by number.
- **Real roles.** A facility administrator for facility settings, a doctor or nurse for clinical work. Never the superuser.

Several videos usually go to several helpers; see "Several recorders at once". There is no pull request.
