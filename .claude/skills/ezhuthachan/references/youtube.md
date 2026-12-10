# YouTube

Documentation videos end up on the Open Healthcare Network YouTube channel, and each docs page plays its video from there. Read this file twice: at stage 6, for the thumbnails, and at stage 7, for the upload and the swap to embeds.

The team settled the way of working between 29 November and 9 December 2026:

- Every documentation video is uploaded, **public**, into one playlist per release ("Care 3.1 documentation"), in the order of the version's sidebar.
- Uploads go through **YouTube Studio in the user's own Chrome**, with the Claude in Chrome tools, while the user is signed in to the channel. The YouTube API is not used: uploads from a Google Cloud project that Google has not audited are locked private.
- **Videos are never committed.** The pull request with the pages carries a hidden marker for each video (`media.md`, "Put the media in the pages"). The video is uploaded from the session, and a follow-up pull request swaps each marker for its YouTube embed.
- **Nothing is blurred.** All data on camera is invented (4 December 2026). The blur scripts are kept for a video YouTube removes; see "When YouTube removes a video".
- Title: `<page title> | Care <version>`. Description: the page's first paragraph, a link to the page, and a line saying that Care comes from the Open Healthcare Network and that the narration voice is AI-generated.
- Every video gets its custom thumbnail during the upload. A separate thumbnail pass is only for videos that hit YouTube's daily limit on custom thumbnails.

The scripts are in `assets/youtube/`. They need Python 3, ffmpeg and Google Chrome, and nothing else; `blur.py` also needs the Xcode command line tools (`swiftc`). Run the Python ones with `python3 -I`.

| Script | What it does |
| --- | --- |
| `manifest.py` | Lists the videos whose markers a pull request (or a branch) adds, with title, description, module and sidebar position; finds each finished video and its subtitles in the session |
| `thumbnail.py` | Makes the 1280 by 720 thumbnail from the video |
| `fit.py` | Scales the video to 2560 by 1600 and keeps it under 9.8 MB |
| `upload_queue.py` | Prepares the videos, then hands them out one at a time, records each YouTube id, and keeps the lists of waiting thumbnails and removed videos |
| `helpers.js` | The YouTube Studio upload steps, injected into the Studio tab |
| `thumb_check.js`, `thumb_save.js` | The thumbnail pass on a video's edit page, for thumbnails the daily limit stopped |
| `embed.py` | Swaps the markers in a docs checkout for embeds |
| `blur.py` + `ocr.swift` | Only for a video YouTube removed: finds personal details on screen with on-device text recognition (macOS Vision) and blurs them for as long as they show |

## What gets a video removed, and what the skill does

YouTube judges what it sees, not whether the data is real. On 29 and 30 November 2026 it removed five of our videos under its harassment and bullying policy, because a phone number, a home address and a medical record were on screen. The data was invented. It was not a strike, and the appeals went in the same day; a video can't be edited while its appeal is open. On 4 December 2026 the user decided that nothing is blurred, because all the data is invented.

| What YouTube acts on | What the skill does |
| --- | --- |
| Personal information on screen: names with phone numbers, addresses, IDs, dates of birth, records | Every person and detail on camera is invented, from the cast in `personas.md`. Fixture users' phone numbers may be real, so they stay off screen. Never type a government identifier (`media.md`, "Data on camera") |
| Graphic medical images | Film something harmless when a flow needs a camera, such as a letter, never a wound |
| A title or thumbnail that does not match the video | The title is the page title; the thumbnail is the video's own result screen |
| Credentials on screen: passwords, tokens, keys | Never record a real credential |
| Duplicates and spammy re-uploads | Upload each video once. Upload a new version only when the user says so; see "Replaced and duplicate videos" |
| Content made for children | Always "No, it's not made for kids" |

YouTube also asks whether the video contains **altered or synthetic content**. When the narration uses a cloned voice of a real person, that answer is the user's decision, not the skill's. Ask once per batch, before the first upload, and pass the answer to the queue (`batch --altered yes|no`). The description always says the voice is AI-generated.

**Never confirm a YouTube delete, strike, warning or appeal dialog automatically.** Show it to the user and let them click. On 30 November 2026 a script confirmed "Deleting this video … will prevent you from appealing" by itself, and the appeal for that video was lost. `helpers.js` has no delete helper on purpose, and it stops when such a dialog is open.

### When YouTube removes a video

Keep going: do not stop the run or the other uploads (the user, 1 and 2 December 2026). Log the removal and tell the user:

```bash
q removed <order> --reason "<what Studio says, word for word>"
```

It adds a line to `removed.txt` next to `uploads.json`: the order, the id, the title, the time and the reason. The queue carries on, and `embed.py` leaves that video's marker in place. An appeal comes first; the user decides about the appeal and about everything after it. If YouTube keeps the video removed after the appeal and the user wants it published again blurred, re-record it with `EZ_BLUR=1` (`media.md`, "No blur"), or blur the finished video:

```bash
"$EZ/bin/withheavy.sh" <session id> python3 -I "<this skill>/assets/youtube/upload_queue.py" "$S/youtube/uploads.json" prepare <order> --media <scratchpad>/yt --blur --names cast.txt --personas "$EZ/personas.md"
```

`prepare --blur` runs `blur.py` (see its header for what it finds), and the thumbnail and the upload then come from the blurred file. It writes a sheet, `sheets/<order>-sheet.png`: frames of the blurred video with each blurred area outlined in red. Open it, read every frame for a name, number or address still readable, and pull a few frames yourself where the sheet has gaps. Only then `q checked <order>`; the queue does not hand out a blurred video before that. What OCR cannot see, add by hand as `"boxes": ["12-20:100,200,300,80"]` in that video's entry (a rectangle in video pixels, from 12 to 20 seconds) and run `prepare <order> --blur --again`. A one-minute video took seven to ten minutes on a busy Mac on 30 November 2026. The sheet and its text hold the video's invented data: keep them in the session, never in a pull request. Upload the blurred video as a new one (`q replace <order>`) only on the user's word.

## Stage 6: thumbnails

The thumbnail replaces the poster frame on YouTube, and the docs page's embed shows it too. The look was set by the product team on 30 November 2026: light grey background, the module name in green capitals, the task title large on the left, a dark "CARE 3.1" pill, and the flow's result screen on the right with rounded corners and a soft shadow, running off the right edge.

`upload_queue.py prepare` makes one for each video (stage 7). To make or redo one by hand:

```bash
python3 -I "<this skill>/assets/youtube/thumbnail.py" "$S/media/narration/out/<slug>.mp4" -o thumbs/<slug>.jpg --title "Register a patient" --module "Patient"
```

- The screen comes from the video that is uploaded, so the thumbnail shows nothing the video does not. By default it is a settled frame near the end; `--at <seconds>` picks another, and `--frame <png>` uses a screenshot instead.
- It removes the kit's cursor, patching the spot from an earlier frame where it shows without the cursor, or filling it in from around it. The output says which; when it filled, look at that spot.
- The title is the page's title (for a page with several videos, the heading above the video), and the module is the sidebar category. A long title shrinks down to 60 px, then wraps to three lines.
- It renders with the system Chrome, headless, with its own temporary profile, and writes a JPG under 2 MB.

Look at every thumbnail. A green test pattern, a loading screen or an error toast means a bad frame or a bad recording. On 30 November 2026 a video was recorded again because Chromium's default fake camera made the frame YouTube picked a green test pattern.

## Stage 7: upload and embed

### The order of work

The user's order of work (2 December 2026, confirmed 9 December):

1. The pull request carries the pages, each with a hidden marker where its video goes, and no video files. Its body says that the embeds follow in a later pull request.
2. When the user agrees to publish, each video gets its thumbnail and is uploaded, with the thumbnail set during the upload.
3. A follow-up pull request swaps each marker for its YouTube embed (`embed.py`). Build every language before you push it, and push only when the user asks.
4. A page that embeds a video YouTube removed, or a wrong one, is not merged.

The upload can come days after the pull request opens, in a later session. Until it does, keep a line in `session.md` saying which videos still wait.

Uploading puts content in public under the team's name. Show the user the list (titles, the playlist, how many) and get a yes before the first upload of a batch. The yes is given in the session that uploads: a tool's permission check refuses an approval that another session passes on (December 2026).

### Build the list

Keep `uploads.json` in the session, where it lasts, and the media in a folder the Chrome upload can read: the uploading conversation's scratchpad or working folder. The upload tool cannot read files from `~/.ezhuthachan`. The finished videos are in `$S/media/narration/out/` once narrated.

For a pull request, fetch its head into the docs mirror first:

```bash
git -C "$EZ/repos/docs.git" fetch origin +refs/pull/<n>/head:refs/ez/pr/<n>
python3 -I "<this skill>/assets/youtube/manifest.py" --pr <n> [--pr <n> ...] --videos "$S/media/narration/out" -o "$S/youtube/uploads.json" --stage <scratchpad>/yt
```

For a branch with no pull request yet, read it from the session's checkout: `--branch <branch> --mirror "$S/src/docs"`. It takes the markers in the pages the pull request or branch changes; `--all-markers` takes every marker in the version, for markers already on `main`.

Run it again after a pull request changes, or to add one: entries keep their YouTube ids and numbers, and new videos get new numbers. It says which markers have no video or no subtitles in the `--videos` folders. `--hold /media/<domain>/<module>/<slug>.mp4` keeps a video out of the queue, for example one already known to be wrong.

A re-recorded video keeps the marker path of the video it replaces, so `manifest.py` matches it to the old entry, counts it as uploaded and does not stage it ("new": 0). On the user's go-ahead, run `q replace <order>` for each such order first, then run `manifest.py` again with `--stage`: it stages the new file for every entry that has no id. The page's marker then becomes the new embed through `embed.py`, with no `--replace` (clinical session, 10 December 2026).

### Prepare

```bash
q() { python3 -I "<this skill>/assets/youtube/upload_queue.py" "$S/youtube/uploads.json" "$@"; }
"$EZ/bin/withheavy.sh" <session id> python3 -I "<this skill>/assets/youtube/upload_queue.py" "$S/youtube/uploads.json" prepare --media <scratchpad>/yt
q status
```

`prepare` runs `thumbnail.py` and `fit.py` for each video still to upload. `fit.py` scales to 2560 by 1600, because YouTube streams larger uploads at a higher quality (the team asked for this on 29 November 2026), and raises the compression until the file is under 9.8 MB, because the Chrome upload tool takes at most 10 MB per call. Never upload a `.part.mp4`. Look at each thumbnail before the upload.

Every change to `uploads.json` goes through `upload_queue.py` or `manifest.py`, which re-read it and write it under the lock `uploads.lock` beside it, so several sessions can record into one list. A script of your own that writes the file takes the same lock (`fcntl.flock`) and re-reads the file first.

### Upload in Studio

Read the `chrome-browser` skill before the first browser step. When Claude in Chrome lists more than one browser, pick the one on this computer. Open studio.youtube.com in a new tab in the user's Chrome; they are signed in to the channel. Check the channel name in the top right before anything else. If Studio asks for a sign-in, stop and ask the user.

While you are in Studio:

- Never type an Aadhaar or ABHA number, or another government identifier.
- Do not change channel settings, do not click Promote, and leave other videos and playlists alone.

Once per batch:

1. Ask the user the altered or synthetic content question (above), and set the batch: `q batch --playlist "Care 3.1 documentation" --altered <their answer>`.
2. Make sure the playlist exists. If it does not, ask the user to create it, public, sorted by date added (oldest first).
3. Inject `helpers.js` with `javascript_tool` (again after any page load).

Then for each video, `q next` prints the files and the call to paste:

1. `await __yt.open()`.
2. `file_upload` the MP4 into the dialog's file input; find it with `find` ("Filedata"). Never click a file input.
3. `await __yt.details(<title>, <description>, {playlist, altered})`. It fills the title and description, ticks the playlist, sets "not made for kids" and answers the altered content question as the user said.
4. `await __yt.thumbnail()`, then `file_upload` the JPG into the thumbnail input, then `await __yt.thumbnailSet()` to see that it took. `{ limit: true }` means the channel reached YouTube's daily limit on custom thumbnails: carry on without one. Custom thumbnails need a verified channel; if the helper says so, tell the user and carry on without one.
5. `await __yt.toSubtitles()`, then `file_upload` the VTT into the subtitle dialog's input.
6. `await __yt.finish()`. It sets Public, publishes and returns the link. Record the id: `q record <order> <id>`, with `--thumb-pending` when step 4 did not take. An id can start with "-"; pass it as it is.

Studio's markup was read on 29 November 2026 and fixed during the runs up to 3 December. When a helper returns `{ err }`, look at the page and fix the selector in `helpers.js`. Do not click around it.

**The daily limits.** On 29 November 2026 YouTube stopped the batch at about 100 uploads with "Daily upload limit reached". The queue stops at 95 uploads in 24 hours (`--cap`) and says when to resume. After the message, check that no half-finished draft was left, and resume the next day from where `next` points. Custom thumbnails have a lower daily limit of their own, shared by every session that uploads to the channel: on 3 December 2026 one session reached it at its first thumbnail, after another session had set thumbnails that morning.

**A run that is scheduled.** A run that is scheduled inside a session, such as a session-only cron, dies with that session: keep the session open until the run ends, and keep the Mac awake for it (`caffeinate -i -t <seconds> &`).

**After the batch**, check each new id is public without opening Studio: `curl -s -o /dev/null -w '%{http_code}' "https://www.youtube.com/oembed?url=https://youtu.be/<id>"` gives 200 for a public video and 404 for a removed one. Look at the channel's Studio dashboard for notices a day later as well, because removals came hours after upload. Check the playlist for duplicates after each batch: the same title twice means a video went up twice.

### The thumbnail pass

Only for videos whose custom thumbnail could not be set during the upload (`--thumb-pending`). Once the daily limit has passed (Studio says it can take up to 24 hours):

```bash
q thumbs              # the waiting videos: order, id, edit page, JPG
```

For each, one video at a time:

1. Open its edit page, `https://studio.youtube.com/video/<id>/edit`.
2. Paste `thumb_check.js` with `javascript_tool`. It waits for the page to settle and returns `AUTO <file>` or `CUSTOM <file>`. Check that `<file>` is the video's order (`NNN.mp4`).
3. `CUSTOM`: the video already has a custom thumbnail. Run `q thumbset <order>` and go on to the next.
4. `AUTO`: `file_upload` the JPG into the page's thumbnail file input (find it with `find`), then paste `thumb_save.js`. It saves and waits for "Changes saved".
5. `{ saved: true }`: `q thumbset <order>`. `{ limit: true }`: stop the pass and resume after the limit resets.

Never leave the page before `thumb_save.js` returns. Save turns grey at once, but Studio confirms "Changes saved" only 4 to 5 seconds later, and leaving earlier drops the change: on 3 December 2026 about half of 71 thumbnails were lost that way. Afterwards, reload one or two of the pages and run `thumb_check.js` again: it should say `CUSTOM`.

### The playlist order

The playlist sorts by date added, so uploading in the queue's order (sidebar order) gives the sidebar order. A video added later, for a new pull request, lands at the end. Ask the user whether to move it into place in Studio's playlist editor.

### Swap the markers for embeds

In a worktree of the branch for the follow-up pull request, made from `main` once the pages are merged, or from the pages' own branch while they are not (see `publishing.md` for the checkout and `node_modules`):

```bash
python3 -I "<this skill>/assets/youtube/embed.py" "$S/youtube/uploads.json" <checkout> --dry   # what it would change
python3 -I "<this skill>/assets/youtube/embed.py" "$S/youtube/uploads.json" <checkout>
"$EZ/bin/withheavy.sh" <session id> npm run build    # every language must pass
git commit -m "Embed the videos from YouTube"
```

`embed.py` replaces each marker whose video has an id with a `youtube-nocookie.com` iframe (16 by 10, full width on a phone) titled with the page title, the same markup as the pages on `main`. It leaves a marker in place when its video is not uploaded yet or YouTube removed it, and lists those. `--pr <n>` limits it to the videos of one pull request, and `--fake-ids` tries it before any upload, in a throwaway worktree. Push to the branch and open the pull request only when the user asks; ask before pushing to a pull request someone else opened.

### Replaced and duplicate videos

A video that is recorded again is uploaded as a new video (`q replace <order>`, then the steps above), and its embed is pointed at the new id with `embed.py --replace <old id> <new id> <checkout>`.

The old video, and any duplicate, is deleted from the channel, not only taken out of the playlist (the user, 30 November and 4 December 2026). Do it only once the pull request that embeds the replacement is merged and live on docs.ohc.network, so the site never embeds a deleted video. Open the delete dialog in Studio and leave the click to the user.
