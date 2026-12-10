# Narration

Stage 6, after the videos are recorded and checked. Each video gets a voice that reads a short script, one line per step, and subtitles that show what the voice says. Where a line takes longer to say than its step takes on screen, the video holds a frame until the voice finishes, and the subtitles are timed to match. The pages do not change.

Documentation videos are narrated and subtitled, and never zoomed: that is how the product team wants them (26 November 2026). Do not ask whether; ask only about the voice, below. Deck videos are silent unless the user asks for a voice.

## What the voice says

One line per step, each a little more than the bare step: the step itself, then one or two short sentences of context, such as what the step is for, what to look for on the screen, or what happens next. A viewer should understand why they are doing each step, not only which button to press.

The script is spoken to someone watching, not read off a numbered list:

- **Never say step numbers.** No "Step 3", no "First", "Second". On 30 November 2026 the team asked for this: 959 of the 989 lines narrated until then opened with "Step N.", which made every video sound like a list being read out.
- **Let each line lead on from the one before.** Open with what the viewer does, in plain words, and now and then with a short link to what just happened: "Once the form opens, …", "With the patient selected, …", "Care saves it and …". Vary how lines open; a script where every line starts with "Next" or "Now" is a list again.
- The first line says what the whole flow achieves, in one sentence from the page's Overview, then does the first step. The last line says the result and where it shows.
- A caption is a label for the eye. Say it as a sentence ("Open the question editor" becomes "Select Edit Questions to open the question editor"), and say screen labels exactly as the screen shows them.
- The context comes only from the page's own text for that step (its explanation, a note, the result it describes) or from a fact in `facts.md`. A spoken sentence is a statement about Care like a written one, and nothing in it may go beyond what is verified.
- Keep each line to about 15 to 35 words. A line longer than its step on screen makes the video hold a frame until the voice finishes; a few short holds are fine, long ones feel stuck. "Stitch" below says when a script must be shortened.
- Speak to the viewer as "you".
- Read the whole script aloud, top to bottom, before you send it to the user. It should sound like one person showing a colleague how it is done.

For example, two lines from a questionnaire flow:

```text
Before: Step 1. Open the questionnaire. In Settings, under Forms, select Questionnaires, and select it in the list.
        Step 2. Open the question editor. Select Edit Questions.
After:  To change a form's questions, start in Settings: under Forms, select Questionnaires, and open the questionnaire from the list.
        Select Edit Questions to open the editor. You can also start from Add Question in the Questions list.
```

Without a script, a line says only its caption, without the number ("3. Select Cancel Token" is read as "Select Cancel Token."). That is the fallback, not the goal.

The subtitles are the spoken words, split into pieces of at most 84 characters, two short lines, and timed along the voice.

## Agree on the voices

Speech comes from the ElevenLabs connector: `creative_list_voices`, `creative_create_flow`, `creative_generate_speech`, `creative_get_flow_run_status` and `account_get_usage`. If the session has no such connector, say so and stop here.

Ask in one round:

1. **Which voice?** List what the account has with `creative_list_voices`, searching by name when the user names one. Its labels give the language, and whether a voice is premade, from the library, or cloned. A voice id comes only from that list or from the user.
2. **More than one voice?** One voice reads a whole video; never change voices inside one. On 23 November 2026 the team chose two cloned voices taking turns flow by flow, in sidebar order.
3. **Another language?** That needs the scripts translated and checked by a speaker of the language, and a translated page to show the video on: a language build without a translated page shows the English page, with the English video. Each is its own piece of work. Say so, and ask before starting either.

A cloned voice is a real person's voice. Use one only when the user chooses it, and name that person in the pull request.

Check the budget with `account_get_usage`. A line costs about one credit per character. The 52 caption-only lines of ten Token flows came to about 1,700 characters per voice; lines with context are several times longer. `stitch.py --lines` prints the total. Tell the user how many characters the run needs before you start it.

## Set up

Copy the scripts into the session and make the plan from the recorded captions:

```bash
mkdir -p "$S/media/narration" && cp "<this skill>/assets/narration/"*.py "$S/media/narration/"
cd "$S/media/narration"
python3 make_plan.py --draft          # script/<slug>.txt for each flow: one caption-only line per caption
```

The scripts read `../out/<slug>.vtt` and `../out/<slug>.mp4`. When the recordings ran with `EZ_OUT=out/<slug>` (one folder per flow, as "Several recorders at once" in `media.md` has it), link the files up first: `cd "$S/media/out" && ln -sfn <slug>/<slug>.vtt <slug>.vtt && ln -sfn <slug>/<slug>.mp4 <slug>.mp4`. A re-recording is then picked up with no copying.

Write the script of each flow in `script/<slug>.txt`: rewrite each drafted line as spoken English with its context, as "What the voice says" describes, and keep one line per caption, in order. Send the scripts to the user before you make any speech: a changed line costs a new clip. Then make the plan:

```bash
python3 make_plan.py --order <slug>,<slug>,... <voice>=<voice id> [<voice>=<voice id> ...]
```

- `<voice>` is a short folder name you choose, such as `gauri`.
- `--order` is the order of the flow sidebar (see "The flow sidebar" in `publishing.md`). With several voices, the first reads the first flow, the second the second, and so on. Change `assign` in `plan.json` to give a flow to another voice.
- `plan.json` holds every line, the voice of each flow, and `hold_frame` (see "Stitch"). Running `make_plan.py` again keeps `hold_frame`, and takes the lines from the scripts again, so change a line in its script, not in `plan.json`.

## Make the clips

```bash
python3 stitch.py --lines
```

prints each voice with its id and the lines it still needs. A line that two flows of one voice share is made once.

For each line, call `creative_generate_speech` with:

- `prompt`: the line exactly as printed.
- `voice_id` from the list, and `model_id: eleven_v4`.
- `generations_count: 1`. The default is 2, which pays for a second take nobody hears.
- `flow_id`: one flow for the whole run, made first with `creative_create_flow`.

As each call returns, add a row to `sessions.txt`: `<voice>|<session id>|<line>`. The clips are fetched by session id, and a context reset in the middle of a run loses whatever was not written down.

- Never call generate again for a line that is still pending. It starts, and charges, a second generation.
- On a free plan, several calls at once fail with "Free generations are busy … Nothing was charged." Send two to four at a time, and send again only the lines that failed. A paid plan took ten at a time on 23 November 2026.
- Ask `creative_get_flow_run_status` about up to 20 session ids per call, until all are completed. Its answers are long: copy out only each session id and its `content_url`.
- A `content_url` is signed and stops working within a few hours. Fetch the clips straight away:

```bash
python3 fetch.py <<'EOF'
<session id>|<content_url>
EOF
```

It saves `audio/<voice>/<file>.mp3` and prints each clip's length. `stitch.py --lines` should then have nothing left to make.

## Stitch

```bash
python3 stitch.py --dry       # which steps hold a frame, for how long, and which frame
"$EZ/bin/withheavy.sh" <session id> python3 stitch.py --frames    # check/<slug>-holds.png for each flow
"$EZ/bin/withheavy.sh" <session id> python3 stitch.py             # out/<slug>.mp4 and out/<slug>.vtt
```

The frame sheets and the stitch are ffmpeg renders, so they take their turn on the machine (`media.md`, "One heavy job at a time on the machine").

Read the `--dry` output for the length of each video. If the held frames make a video longer than about 2.5 times its recording, shorten that flow's script: each line becomes the step plus one short sentence. Then make the clips of the changed lines and run `--dry` again (the user, 28 November 2026).

How the voice is fitted to the video:

- Each clip is trimmed of silence and starts 0.25 s after its caption.
- When a line takes longer than its step allows, with 0.5 s to spare, the video holds one frame for the missing time. The voice is never sped up, and nothing is cut.
- The subtitles move by the same amounts. Each step's subtitle pieces are numbered `<step>.<piece>` in the `.vtt`.

A held frame must show a settled screen. Open every `check/<slug>-holds.png`. Each row is one held step: the frame it holds, then the step's first frame, the frame 0.5 s in, and its last frame. Look at the first one for a loading screen, grey skeleton rows, a dialog sliding in or a page fading. When you find one, choose a settled frame and set it in `hold_frame` in `plan.json`, keyed `"<slug> <step>"`: `"last"` for the last frame, or a number of seconds into the step. Then make the sheets again and look again.

A line that describes a result ("Care adds the member and shows …") wants the result on screen while the voice says it: hold its last frame, not its first.

On 24 November 2026, 4 of 27 held steps in the Token flows needed this: two held their last frame, and two held the frame 0.5 s in. An earlier look at only the first and last frames had passed a loading screen and a list of skeleton rows.

A different voice changes how long the holds are, and sometimes which steps hold. After any change, run `--dry`, make the sheets again, and look at every row.

## Check

```bash
python3 check.py
```

For each video it checks that the sound and the picture are the same length, that each voice starts just after its caption and ends before the next one, and that the peak level stays at or below -1 dB. Do not judge overlaps by counting the gaps in the sound: a cloned voice can pause inside a line, which splits it in two.

`stitch.py` ends the picture and the sound together and runs the voice through a limiter at -2 dB, so these two checks pass on their own. If either fails, look at the clip, not the check.

Then send the user one finished video per voice. Their ear is the last check: a wrong stress or a mispronounced label is not something the scripts can catch.

## Where the narrated videos go

The narrated videos stay in `$S/media/narration/out/`, `<slug>.mp4` with its `<slug>.vtt`: the subtitles of the spoken words replace the step captions. They never go into the docs checkout. The page keeps its hidden video marker, and `manifest.py` takes the video from this folder for the upload (`youtube.md`, "Build the list"). When you change the voice, keep the earlier result in `out-<voice>/`, so the user can compare the two or go back.

In the pull request body, under the differences from the house style, add a Narration item: the voice reads a short spoken script, each step with a sentence or two of context from the page, and the subtitles show what it says; it is AI-generated, with the service and model; whose voice it is (a premade voice by its name, a cloned voice by the person it was cloned from); and that frames are held and subtitles timed to match where a line is longer than its step.

## Tools

Homebrew's `ffmpeg` may come without the `drawtext` filter (it is built without freetype). The scripts do not need it; the frame sheets carry no labels, and their columns are always in the order given above.
