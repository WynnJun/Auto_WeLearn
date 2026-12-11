# Implementation Plan

## Recommended Stack

- Python 3.13+
- PyQt5 for import and control UI
- Playwright Python attached to an existing logged-in Edge session
- `requests` for proven metadata operations only
- `edge-tts` or equivalent optional TTS provider

Do not download a second browser. Attach Playwright to Edge through CDP:

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.connect_over_cdp(
        "http://127.0.0.1:9223"
    )
    context = browser.contexts[0]
```

## Module Boundaries

Suggested structure:

```text
core/automation/
├── __init__.py
├── models.py
├── answer_loader.py
├── answer_matcher.py
├── browser_session.py
├── task_detector.py
├── result_log.py
└── executors/
    ├── fill.py
    ├── choice.py
    ├── recording.py
    └── media_upload.py
```

Responsibilities:

- `models.py`: typed answer-pack and result models
- `answer_loader.py`: JSON loading, schema validation, hashes
- `answer_matcher.py`: normalization and unambiguous matching
- `browser_session.py`: CDP connection and frame lifecycle
- `task_detector.py`: classify SCO pages from DOM and metadata
- `result_log.py`: JSONL result log with secret redaction
- executors: one task category per module

Keep the existing targeted-completion metadata logic separate. Do not add
courseware DOM automation to `core/api.py`.

## UI Integration

Add a dedicated automation dialog rather than expanding the current account
detail layout again.

Suggested workflow:

1. Import answer pack
2. Validate pack
3. Discover selected SCOs
4. Preview task type and answer coverage
5. Show unmatched questions
6. Run dry-run
7. Ask for explicit real-run confirmation
8. Show per-SCO progress and result

The dialog should expose:

- task list
- task type
- matched counts
- audio readiness
- dry-run mode
- start and stop
- platform score/status
- result-log path

## Browser Session

Required helper operations:

- find the main page
- switch SCO with `SelectSCO`
- wait for iframe readiness
- execute JavaScript in main or iframe context
- take screenshots on failure
- detect dialogs before interacting

Playwright frame access:

```python
frame = page.frame_locator("#contentFrame")
```

Avoid calling `browser.close()` or `context.close()` for an attached user session.

## Answer Matching

Normalize for comparison:

- Unicode NFKC
- trim
- collapse whitespace
- normalize full-width punctuation
- case-fold Latin text

Preserve original values for display.

Escalate ambiguity instead of selecting the first possible match.

## Fake Microphone for Recordings

The preferred recording approach is a per-task `getUserMedia` replacement:

1. Load the audio file in the browser or inject it as base64.
2. Create an `AudioContext`.
3. Create a `MediaStreamAudioDestinationNode`.
4. Connect an `AudioBufferSourceNode` to the destination.
5. Override `navigator.mediaDevices.getUserMedia` for audio to return the
   destination stream.
6. Trigger the courseware record button.
7. Wait for the actual audio duration.
8. Stop recording and verify the file appears.

Use a Playwright init script or page-level evaluation for the current frame.
Restore the original function after each recording.

## Submission Verification

Immediate checks:

- selected option count
- filled input count
- visible score
- uploaded recording item
- visible success or error text

Platform checks:

- `cmi.completion_status`
- `cmi.progress_measure`
- `cmi.score.scaled`
- course-tree completion icon after reload

Only mark success when both the UI and persisted platform state agree.

## Logging

Write structured JSONL. One record per question, file, or submission.

Include:

- task and SCO identifiers
- task type
- normalized question key
- answer source
- action and result
- platform feedback
- screenshot or dump path on failure

Exclude:

- passwords
- cookies
- user token
- authorization headers
- raw SCORM payloads containing private data
