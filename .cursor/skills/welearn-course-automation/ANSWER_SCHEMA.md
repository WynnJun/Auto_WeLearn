# Answer Pack Schema

Use UTF-8 JSON. Keep one answer pack per course or per assignment batch.

## Top-Level Format

```json
{
  "schema_version": 1,
  "course": {
    "cid": "4452",
    "name": "Course name"
  },
  "source": {
    "name": "User-provided answer key",
    "provided_at": "2026-12-12"
  },
  "tasks": []
}
```

## Task Base Fields

Every task requires:

- `scoid`
- `title`
- `type`

Supported `type` values:

- `fill`
- `choice`
- `recording`
- `media_upload`

## Fill Task

```json
{
  "scoid": "m-1-1-1",
  "title": "Pre-Reading Task",
  "type": "fill",
  "questions": [
    {
      "id": "blank-1",
      "prompt": "A security blanket is something that provides psychological 1)",
      "answer": "support"
    }
  ]
}
```

For inputs without stable DOM IDs, `id` and `prompt` must together identify the
blank. Ordered arrays are accepted only when the pack explicitly sets:

```json
{
  "ordered": true
}
```

## Choice Task

```json
{
  "scoid": "m-1-1-2",
  "title": "Words & Expressions in Text A",
  "type": "choice",
  "questions": [
    {
      "id": "q1",
      "prompt": "请选出「in the first place」的词义",
      "answer": "首先",
      "aliases": []
    }
  ]
}
```

Matching order:

1. exact normalized prompt
2. normalized `question_id`
3. explicit answer index only if `position_is_stable` is true

Option matching uses normalized text. If two options normalize to the same text,
the answer is ambiguous and submission must stop.

## Recording Task

```json
{
  "scoid": "m-1-1-24",
  "title": "Speaking Practice",
  "type": "recording",
  "recordings": [
    {
      "id": "recording-1",
      "audio_file": "audio/speaking-1.mp3",
      "text": "Optional transcript used to generate TTS",
      "max_seconds": 120
    }
  ]
}
```

At least one of `audio_file` or `text` is required. Prefer `audio_file` for
scored read-aloud tasks.

## Media Upload Task

```json
{
  "scoid": "m-1-1-24",
  "title": "Group Work",
  "type": "media_upload",
  "outputs": [
    {
      "kind": "audio",
      "file": "audio/group-work.mp3"
    }
  ]
}
```

Valid `kind` values are `audio`, `video`, and `photo`.

## Validation Rules

Reject the pack when:

- `schema_version` is missing or unsupported
- `scoid` is empty
- duplicate question IDs exist within one SCO
- two questions have the same normalized prompt
- a choice answer is empty
- a choice answer matches zero or multiple visible options
- an audio file is missing, empty, or over the task limit
- a task type is unsupported

Do not silently repair or remove invalid entries. Report them and stop the affected
SCO.
