# Acceptance Checklist

## Answer Pack

- [ ] Valid UTF-8 JSON
- [ ] Schema version supported
- [ ] No duplicate question IDs
- [ ] No duplicate normalized prompts in one SCO
- [ ] Every target question has exactly one answer
- [ ] Every recording references an existing non-empty file or transcript

## Task Detection

- [ ] Main URL, global `scoid`, and iframe URL agree
- [ ] Task type classified as supported
- [ ] Correct answer source visible or available
- [ ] Unsupported controls are reported and never auto-submitted

## Dry Run

- [ ] No answer submitted
- [ ] No audio recorded
- [ ] Matched and unmatched question counts are accurate
- [ ] Ambiguous options are rejected
- [ ] Screenshot or DOM summary is saved for review

## Real Run

- [ ] User explicitly enabled real submission
- [ ] One SCO is active at a time
- [ ] Every question is filled before submit
- [ ] Each click/fill is confirmed by DOM state
- [ ] CAPTCHA or anti-automation warning stops the run
- [ ] Recording upload completes before submission

## Verification

- [ ] Immediate score or feedback captured
- [ ] `cmi.completion_status` checked
- [ ] Course tree confirms completion after reload
- [ ] Failed SCOs are listed with reasons
- [ ] Successful SCOs are not re-run unintentionally

## Security

- [ ] No password in logs
- [ ] No cookie in logs
- [ ] No user token in logs
- [ ] No answer pack committed with private course credentials

## Regression Tests

- [ ] Unicode and punctuation normalization
- [ ] Duplicate prompt rejection
- [ ] Choice answer ambiguity rejection
- [ ] Missing audio rejection
- [ ] Unknown task type rejection
- [ ] Dry run never calls submit
- [ ] Browser disconnect produces a clear error
- [ ] Result log redacts secrets

## Manual Integration

- [ ] One video/fill SCO
- [ ] One 20-question vocabulary exercise
- [ ] One open recording upload
- [ ] One deliberately unmatched answer
- [ ] One page with a changed selector or unknown task

The feature is not complete until all five manual integration cases behave as
specified.
