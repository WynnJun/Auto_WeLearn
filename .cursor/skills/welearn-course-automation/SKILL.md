---
name: welearn-course-automation
description: Automate WeLearn SCO tasks in a logged-in Edge session through Playwright and CDP, including video and fill-in tasks, vocabulary quizzes, general exercises, and audio-recording uploads. Use when implementing or operating answer-driven WeLearn completion, classifying courseware task types, importing answer packs, filling or submitting activities, or verifying platform completion results.
disable-model-invocation: true
---

# WeLearn Course Automation

## Purpose

Build and operate a browser-driven automation layer for WeLearn courseware.

Use direct `requests` calls only for metadata and SCORM state that is already proven:

- course and unit discovery
- `scoLeaves`
- real time limits from `startsco160928`
- final SCORM save validation

Use the real logged-in browser for interactive courseware inside `contentFrame`.
Do not reimplement video, exercise, recording, or file-upload behavior with direct
requests unless the browser workflow is unavailable and the endpoint is proven.

## Required Session

1. Start Edge with a dedicated persistent profile and remote debugging:

   ```text
   msedge.exe --remote-debugging-port=9223 --user-data-dir=<profile> https://welearn.sflep.com
   ```

2. Let the user log in manually. Never store or print the password.
3. Attach with Playwright:

   ```python
   browser = playwright.chromium.connect_over_cdp("http://127.0.0.1:9223")
   context = browser.contexts[0]
   page = context.pages[0]
   frame = page.frame_locator("#contentFrame")
   ```

4. Do not close the browser or context while attached. The user owns the session.

## Non-Negotiable Rules

1. Never guess answers or choose random choices.
2. Never submit when any question lacks a mapped answer.
3. Match answers by stable question ID first, normalized prompt second, and option
   text last. Do not rely on option position unless the answer pack explicitly
   records a stable position for that exact SCO.
4. Run a dry run by default. Real submission requires an explicit run mode.
5. Stop on unknown task type, ambiguous answer, missing audio, failed validation,
   login loss, interruption dialog, or CAPTCHA.
6. Never display or log cookies, passwords, user tokens, or authorization headers.
7. Keep one SCO active at a time. Do not run concurrent `startsco160928` calls.
8. Verify completion after submission by reloading the SCO or course tree.
9. Treat platform feedback as authoritative. Local click success is not completion.
10. A missing real duration is an error. Never replace it with a default value.

## Task Progress

Copy this checklist into the work log:

```text
Task Progress:
- [ ] Load and validate answer pack
- [ ] Discover target SCO and task type
- [ ] Build question-to-answer mapping
- [ ] Run dry-run and report unmatched items
- [ ] Obtain explicit run approval
- [ ] Execute in browser
- [ ] Read immediate score or submission state
- [ ] Reload and verify platform state
- [ ] Write structured result log
```

## Execution Workflow

### 1. Discover

For each target:

- read `cid`, `classid`, `scoid` from the course or runtime
- switch with the page's existing `SelectSCO(scoid)` function
- wait for `#contentFrame` to load the requested SCO
- classify the task before interacting

Do not navigate directly to a new `StudyCourse.aspx?sco=...` URL when the current
page has a valid `SelectSCO` function. WeLearn may keep the previous SCO in its
server-side state and render the wrong iframe.

### 2. Validate Answers

- Parse the answer pack using [ANSWER_SCHEMA.md](ANSWER_SCHEMA.md).
- Reject duplicate question IDs.
- Normalize Unicode, whitespace, punctuation, and case for comparison only.
- Preserve the original answer text for display and debugging.
- Verify every referenced audio file exists and is non-empty.
- Compute a SHA-256 hash for each audio file.

### 3. Dry Run

The dry run must:

- inspect the DOM without clicking submit
- report question count and matched count
- list unmatched or ambiguous questions
- list detected unsupported controls
- capture a screenshot for review when useful

Do not start recording during dry run.

### 4. Execute

Use task-specific executors from [TASK_PATTERNS.md](TASK_PATTERNS.md):

- video and fill
- vocabulary or general choice exercises
- recording or open media upload
- unknown task: stop

After each question:

- confirm the selected/filled state changed
- detect error dialogs immediately
- save the immediate score or feedback

After each SCO:

- wait for the page's own submit or SCORM commit
- read completion, progress, score, and elapsed time
- reload the course or SCO and verify completion persisted

### 5. Record Results

Write JSON Lines with one record per action or question:

```json
{
  "time": "ISO-8601",
  "cid": "4452",
  "classid": "789678",
  "scoid": "m-1-1-2",
  "task_type": "choice",
  "question_id": "q1",
  "answer_source": "answer-pack.json",
  "action": "select",
  "result": "success",
  "platform_feedback": "correct",
  "error": null
}
```

Redact all credentials and tokens.

## Task Classification Summary

- `video_fill`: `video`, media buttons, text inputs, `.cmd_submit`
- `choice_exercise`: `.question`, `.spanEx`, `.pItem0` through `.pItem3`
- `recording`: `.record_voice`, `[data-controltype=record]`, recorder.js
- `open_media`: `[data-xcontainer=audio|video|photo]`
- `unsupported`: anything that cannot be mapped confidently

Detailed selectors and observed behavior are in [TASK_PATTERNS.md](TASK_PATTERNS.md).

## Recording Rules

Preferred method:

1. Accept an MP3/WAV file from the answer pack or generate TTS externally.
2. Inject a per-task `getUserMedia` replacement in the page through Playwright.
3. Play the supplied audio into a `MediaStreamDestination`.
4. Click the courseware record control and wait for real-time playback duration.
5. Click stop and let the courseware create and upload its own MP3 Blob.
6. Verify the page shows an uploaded recording item.

Fallback:

- Use the courseware's own `cci.service.record.uploadurl` only after capturing and
  testing the exact form fields. Never print `cci.service.user.token`.

For speech-scored tasks, report the platform score. A successful upload is not a
successful speech response.

## Failure Handling

- Unknown answer: do not submit
- Missing audio: do not record
- Wrong iframe/SCO: stop and rediscover
- CAPTCHA or anti-automation warning: stop immediately
- Network error: retry only idempotent navigation or read operations
- Partial completion: save progress and list completed/uncompleted SCOs
- Native page error: keep browser open for inspection and write a log

## Implementation

Follow [IMPLEMENTATION.md](IMPLEMENTATION.md) for module boundaries and the
preferred order of implementation.

Definition of done is in [ACCEPTANCE.md](ACCEPTANCE.md). Do not call the feature
complete until every required acceptance item passes.

## References

- [ANSWER_SCHEMA.md](ANSWER_SCHEMA.md)
- [TASK_PATTERNS.md](TASK_PATTERNS.md)
- [IMPLEMENTATION.md](IMPLEMENTATION.md)
- [ACCEPTANCE.md](ACCEPTANCE.md)
- [ANSWER_PACK.example.json](ANSWER_PACK.example.json)
