# Observed WeLearn Task Patterns

These patterns come from real WeLearn courseware. Treat all selectors as
versioned observations, not universal contracts. Re-run discovery before batch
submission.

## Page and Frame Structure

Main SCO page:

```text
https://welearn.sflep.com/student/StudyCourse.aspx?cid=<cid>&classid=<classid>&sco=<scoid>
```

Courseware iframe:

```html
<iframe id="contentFrame" name="contentFrame">
```

Main page globals:

- `courseid`
- `classid`
- `scoid`
- `userid`
- `API_1484_11`
- `SelectSCO(id)`

Switch SCO with `SelectSCO(id)` on the main frame. Wait until all of these agree:

- main URL `sco` query
- main global `scoid`
- iframe URL

## Real Duration

Do not read required duration from `scoAddr`.

`scoAddr` returns the content address. The real values come from
`startsco160928`:

```json
{
  "ret": 0,
  "timelitsec": 1800,
  "useSeconds": 879,
  "enableview": "false"
}
```

Inspection may call `startsco160928` sequentially to read these values. Do not
send keepalive or final save during inspection. Never start multiple SCOs
concurrently.

## Video and Fill

Observed example: `m-1-1-1`, Pre-Reading Task.

Signals:

- `<video>`
- Video.js controls such as `.vjs-big-play-button`
- `input[type=text]`
- `textarea`
- `.cmd_submit`
- text `Submit`, `Check`, `Reset`

Execution:

1. Read the prompt and all blanks in DOM order.
2. Map each answer by prompt or explicit blank ID.
3. Fill values.
4. Prefer `Submit`; use `Check` only when the task distinguishes checking from
   final submission.
5. Read displayed score and correctness.

Do not assume every video task requires watching the full video in real time.
Capture the task's own completion requirements first.

## Choice Exercise

Observed example: `m-1-1-2`, Words & Expressions in Text A.

Signals:

- clickable parent with `data-id="exercisecmd"`
- `.question`
- `.spanEx`
- `.pItem0`, `.pItem1`, `.pItem2`, `.pItem3`
- `data-exec`
- text such as `重新操练` or `本次操练已完成`

Observed page contains the correct label inside `.spanEx`, for example:

```html
<span class="spanEx"> (<label>首先</label>)</span>
```

Execution:

1. Enumerate visible question items.
2. Extract normalized prompt and correct answer label.
3. Match the answer pack.
4. Find the visible `.pItemN` whose normalized text equals the answer.
5. Click one option at a time.
6. Advance only after the UI confirms the selection.
7. Detect final score and completion.

Never match by option index unless the answer pack explicitly marks the position
as stable.

## Recording Control

Observed examples:

- `m-1-1-24`, Speaking Practice
- `[data-xcontainer="audio"]`
- `[data-xbindclick="record"]`
- `.record_voice`
- `[data-controltype="record"]`

Recording runtime:

- `welearn.sflep.com/Script/recorder/recorder.js`
- `MP3Recorder`
- `navigator.mediaDevices.getUserMedia({audio: true})`
- Web Audio + LAME worker
- output MIME type `audio/mp3`

The recorder upload form fields:

- `email`: `API_1484_11.GetValue('cci.service.user.token')`
- `name`: URI-encoded `<filename>.mp3`
- `blob`: MP3 Blob

Upload URL:

```text
API_1484_11.GetValue('cci.service.record.uploadurl')
```

Observed current value:

```text
https://welearn.sflep.com/app/record.aspx
```

Courseware flow:

1. Set `cci.service.record.init` to a generated filename.
2. Record through the fake microphone or supplied audio stream.
3. Stop recording and let the courseware upload the MP3.
4. Verify an uploaded recording item appears.
5. Submit through the courseware UI.

Prefer the courseware's own recorder flow so SCORM file metadata is populated.
Direct upload is a fallback only after live capture and response verification.

## Open Media Upload

Observed example: `m-1-1-24`, group work.

Signals:

- `[data-xcontainer="audio"]`
- `[data-xcontainer="video"]`
- `[data-xcontainer="photo"]`
- `[data-xbindclick="record"]`
- `[data-xbindclick="choiceVideo"]`
- `[data-xbindclick="choicePhoto"]`

Supported automated outputs:

- audio from file or TTS
- video from a user-supplied file
- photo from a user-supplied image

Do not invent realistic person video or photo evidence.

## Unknown or Risky Pages

Stop when:

- the iframe origin is not `centercourseware.sflep.com`
- no known task control appears
- a captcha or anti-automation warning appears
- the SCO title does not match the answer pack
- iframe and main-page `scoid` disagree
- answer labels are duplicated and ambiguous
- platform returns an unexpected SCORM error code
