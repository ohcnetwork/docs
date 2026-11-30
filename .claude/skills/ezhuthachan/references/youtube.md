# YouTube

Documentation videos end up on the Open Healthcare Network YouTube channel, and each docs page plays its video from there. Read this file twice: at stage 6, for the blur pass and the thumbnails, and at stage 7, for the upload and the swap to embeds.

The team settled the way of working on 29 and 30 November 2026:

- Every documentation video is uploaded, **public**, into one playlist per release ("Care 3.1 documentation"), in the order of the version's sidebar.
- Uploads go through **YouTube Studio in the user's own Chrome**, with the Claude in Chrome tools, while the user is signed in to the channel. The YouTube API is not used: uploads from a Google Cloud project that Google has not audited are locked private.
- Each page's `<video>` becomes a YouTube embed, and the `.mp4`, `.vtt` and poster leave the pull request.
- Title: `<page title> | Care <version>`. Description: the page's first paragraph, a link to the page, and a line saying that Care comes from the Open Healthcare Network and that the narration voice is AI-generated.

The scripts are in `assets/youtube/`. They need Python 3, ffmpeg, the Xcode command line tools (`swiftc`) and Google Chrome, and nothing else. Run the Python ones with `python3 -I`.

| Script | What it does |
| --- | --- |
| `manifest.py` | Lists the videos the pull requests add, with title, description, module and sidebar position; copies each video and its subtitles out of git |
| `blur.py` + `ocr.swift` | Finds personal details on screen with on-device text recognition (macOS Vision) and blurs them for as long as they show |
| `thumbnail.py` | Makes the 1280 by 720 thumbnail from the blurred video |
| `fit.py` | Scales the video to 2560 by 1600 and keeps it under 9.8 MB |
| `upload_queue.py` | Prepares the videos, then hands them out one at a time, and records each YouTube id |
| `helpers.js` | The YouTube Studio steps, injected into the Studio tab |
| `embed.py` | Swaps a pull request's `<video>` blocks for embeds and removes the video files |

## What gets a video removed, and what the skill does

YouTube judges what it sees, not whether the data is real. On 29 and 30 November 2026 it removed five of our videos under its harassment and bullying policy, because a phone number, a home address and a medical record were on screen. The data was invented. It was not a strike, and the appeals went in the same day; a video can't be edited while its appeal is open.

| What YouTube acts on | What the skill does |
| --- | --- |
| Personal information on screen: names with phone numbers, addresses, IDs, dates of birth, records | New recordings blur in the browser (`assets/recording/blur.ts`, on unless `EZ_BLUR=0`). Older videos go through `blur.py` before upload. Use the invented cast either way |
| Graphic medical images | Blur photos and clinical images. Film something harmless when a flow needs a camera, such as a letter, never a wound |
| A title or thumbnail that does not match the video | The title is the page title; the thumbnail is the video's own result screen |
| Credentials on screen: passwords, tokens, keys | Blurred by both passes. Never record a real credential |
| Duplicates and spammy re-uploads | Upload each video once. Upload a new version only when the user says so, and leave removing the old one to them |
| Content made for children | Always "No, it's not made for kids" |

YouTube also asks whether the video contains **altered or synthetic content**. When the narration uses a cloned voice of a real person, that answer is the user's decision, not the skill's. Ask once per batch, before the first upload, and pass the answer to the queue (`batch --altered yes|no`). The description always says the voice is AI-generated.

**Never confirm a YouTube delete, strike, warning or appeal dialog automatically.** Show it to the user and let them click. On 30 November 2026 a script confirmed "Deleting this video … will prevent you from appealing" by itself, and the appeal for that video was lost. `helpers.js` has no delete helper on purpose, and it stops when such a dialog is open.

When YouTube removes or restricts a video, stop all uploads: write a file named `HOLD` next to `uploads.json`, with the date and the reason. The queue refuses to hand out videos while it exists. Tell the user what YouTube said, and remove `HOLD` only on their word.

## Stage 6: blur and thumbnails

### The blur pass

Every video goes through `blur.py` before upload. For a video recorded with the kit's in-browser blur it finds little, and its sheet is the check; a video recorded before that blur existed, or with `EZ_BLUR=0`, needs it fully:

```bash
python3 -I "<this skill>/assets/youtube/blur.py" out/<slug>.mp4 -o blurred/<slug>.mp4 --names cast.txt --personas "$EZ/personas.md"
```

It reads a frame every half second and blurs:

- **Names**: every name in `--names` (one per line, the same `cast.txt` the recording kit reads) and in the Patients tables of `--personas`, and also each first or last name of four letters or more alone. It also learns the names the video itself shows next to an avatar with the person's initials, or under a Name label, and blurs those everywhere.
- **Contact details**: phone numbers, e-mail addresses, and what is written under or beside an Address, PIN code, Location or Emergency contact label.
- **IDs and birth dates**: ABHA numbers and addresses, Aadhaar-style numbers, hospital card numbers and MRNs, any run of five or more digits, dates of birth and a year typed on its own, QR codes and barcodes, and the values of Password, Token and key fields.
- **Photos and clinical images**: faces, and areas that look like a photograph or a camera view rather than flat screen.

The blur follows the text while it moves or is typed. Then the script reads the blurred video again, at the frames between its samples, blurs anything it still finds, and reports what is left (`left_after_check`). The audio and timing do not change, so the subtitles still fit. On 30 November 2026 a one-minute video took seven to ten minutes on a busy Mac, most of it text recognition; the first run also compiles `ocr.swift` into `~/.ezhuthachan/bin/`, which can take several minutes.

What OCR cannot see, add by hand: `--box 12-20:100,200,300,80` blurs that rectangle (in video pixels) from 12 to 20 seconds; `--box 0-end:...` for the whole video. Three things can slip past: a flat image, such as a clean scan or a diagram; a name that is neither in the cast nor next to a label or avatar; and the first few digits of a number while it is being typed into a field without a label.

**Look before it goes anywhere.** The script writes `<out>-sheet.png`, frames of the blurred video with each blurred area outlined in red, and `<out>-sheet.txt`, which says what each tile blurred. Open the sheet, and read every frame for a name, number or address still readable. Then pull a few frames yourself where the sheet has gaps. Mark a video checked only after that (`upload_queue.py ... checked N`). The regions file and the sheet text hold the video's invented data: keep them in the session, never in a pull request.

### Thumbnails

The thumbnail replaces the poster frame on YouTube, and the docs page's embed shows it too. The look was set by the product team on 30 November 2026: light grey background, the module name in green capitals, the task title large on the left, a dark "CARE 3.1" pill, and the flow's result screen on the right with rounded corners and a soft shadow, running off the right edge.

```bash
python3 -I "<this skill>/assets/youtube/thumbnail.py" blurred/<slug>.mp4 -o thumbs/<slug>.jpg --title "Register a patient" --module "Patient"
```

- The screen comes from the **blurred** video, so the thumbnail shows nothing the video does not. By default it is a settled frame near the end; `--at <seconds>` picks another.
- It removes the kit's cursor, patching the spot from an earlier frame where it shows without the cursor, or filling it in from around it. The output says which; when it filled, look at that spot.
- The title is the page's title (for a page with several videos, the heading above the video), and the module is the sidebar category. A long title shrinks down to 60 px, then wraps to three lines.
- It renders with the system Chrome, headless, with its own temporary profile, and writes a JPG under 2 MB.

Look at every thumbnail. A green test pattern, a loading screen or an error toast means a bad frame or a bad recording. On 30 November 2026 a video was recorded again because Chromium's default fake camera made the frame YouTube picked a green test pattern.

## Stage 7: upload and embed

### The order of work

The team's order in November 2026:

1. The draft pull request carries the videos as `<video>` with the `.mp4`, `.vtt` and poster, so reviewers can watch them in the preview (see `publishing.md`).
2. When the user agrees to publish, each video goes through the blur pass, gets a thumbnail and is uploaded.
3. A later commit on the same branch swaps each `<video>` for its embed and removes the files. Build every language, then push.
4. The pull request is marked ready for review only after that commit, and is not merged while a page still embeds a video that is wrong or gone.

Uploading puts content in public under the team's name. Show the user the list (titles, the playlist, how many) and get a yes before the first upload of a batch.

### Build the list

Fetch each pull request's head into the docs mirror, then build the list. Keep `uploads.json` in the session, where it lasts, and the media in a folder the Chrome upload can read: the uploading conversation's scratchpad or working folder. The upload tool cannot read files from `~/.ezhuthachan`.

```bash
git -C "$EZ/repos/docs.git" fetch origin +refs/pull/<n>/head:refs/ez/pr/<n>
python3 -I "<this skill>/assets/youtube/manifest.py" --pr <n> [--pr <n> ...] -o "$S/youtube/uploads.json" --stage <scratchpad>/yt
```

Run it again after a pull request changes, or to add one: entries keep their YouTube ids and numbers, and new videos get new numbers. `--hold <mp4 path>` keeps a video out of the queue, for example one already known to be wrong.

### Prepare and check

```bash
q() { python3 -I "<this skill>/assets/youtube/upload_queue.py" "$S/youtube/uploads.json" "$@"; }
q prepare --media <scratchpad>/yt --names cast.txt --personas "$EZ/personas.md"
q checked 1 2 3           # after looking at each blur sheet and thumbnail
q status
```

`prepare` runs `blur.py`, `thumbnail.py` and `fit.py` for each video still to upload. To add a hand-drawn box to one video, put it in that video's entry in `uploads.json` as `"boxes": ["12-20:100,200,300,80"]` and run `prepare <order> --again`. `fit.py` scales to 2560 by 1600, because YouTube streams larger uploads at a higher quality (the team asked for this on 29 November 2026), and raises the compression until the file is under 9.8 MB, because the Chrome upload tool takes at most 10 MB per call. Never upload a `.part.mp4`.

### Upload in Studio

Read the `chrome-browser` skill before the first browser step. Open studio.youtube.com in a new tab in the user's Chrome; they are signed in to the channel. Check the channel name in the top right before anything else.

Once per batch:

1. Ask the user the altered or synthetic content question (above), and set the batch: `q batch --playlist "Care 3.1 documentation" --altered <their answer>`.
2. Make sure the playlist exists. If it does not, ask the user to create it, public, sorted by date added (oldest first).
3. Inject `helpers.js` with `javascript_tool` (again after any page load).

Then for each video, `q next` prints the files and the call to paste:

1. `await __yt.open()`.
2. `file_upload` the MP4 into the dialog's file input; find it with `find` ("Filedata"). Never click a file input.
3. `await __yt.details(<title>, <description>, {playlist, altered})`. It fills the title and description, ticks the playlist, sets "not made for kids" and answers the altered content question as the user said.
4. `await __yt.thumbnail()`, then `file_upload` the JPG into the thumbnail input, then `await __yt.thumbnailSet()` to see that it took. Custom thumbnails need a verified channel; if the helper says so, tell the user and carry on without one.
5. `await __yt.toSubtitles()`, then `file_upload` the VTT into the subtitle dialog's input.
6. `await __yt.finish()`. It sets Public, publishes and returns the link. Record the id: `q record <order> <id>`.

Studio's markup was read on 29 November 2026. The thumbnail step and the altered content "No" answer were added afterwards and had not yet run against a live upload: watch them on the first video. When a helper returns `{ err }`, look at the page and fix the selector in `helpers.js`. Do not click around it.

**The daily limit.** On 29 November 2026 YouTube stopped the batch at about 100 uploads with "Daily upload limit reached". The queue stops at 95 uploads in 24 hours (`--cap`) and says when to resume. After the message, check that no half-finished draft was left, and resume the next day from where `next` points.

**After the batch**, check each new id is public without opening Studio: `curl -s -o /dev/null -w '%{http_code}' "https://www.youtube.com/oembed?url=https://youtu.be/<id>"` gives 200 for a public video and 404 for a removed one. Look at the channel's Studio dashboard for notices a day later as well, because removals came hours after upload.

### The playlist order

The playlist sorts by date added, so uploading in the queue's order (sidebar order) gives the sidebar order. A video added later, for a new pull request, lands at the end. Ask the user whether to move it into place in Studio's playlist editor.

### Swap the videos for embeds

In a worktree of the pull request's branch (see `publishing.md` for the checkout and `node_modules`):

```bash
python3 -I "<this skill>/assets/youtube/embed.py" "$S/youtube/uploads.json" <checkout> <pr>
npm run build                                    # every language must pass
git commit -m "Embed the videos from YouTube and remove the video files"
```

`embed.py` replaces each `<video>` block with a `youtube-nocookie.com` iframe (16 by 10, full width on a phone) titled with the page title, and removes the `.mp4`, the `.vtt` and the poster (the poster only when no other page uses it). It skips videos without an id. Try it first with `--fake-ids` in a throwaway worktree. Push to the pull request's own branch, which may be in a fork (`gh pr view <n> --json headRepositoryOwner,headRefName`); ask before pushing to a pull request someone else opened.

A video that is recorded again is uploaded as a new video (`q replace <order>`, then the steps above), and its embed is pointed at the new id with `embed.py --replace <old id> <new id> <checkout>`. The old video stays on the channel and in the playlist until the user removes it.
