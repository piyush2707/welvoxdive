# WelvoxDive Permissions

WelvoxDive can only act on a computer when the user allows it. This page describes the permission rules. The decision logic is written and tested (`src/welvoxdive/permissions.py` and `engine.py`), but it isn't connected to real computer actions yet, because nothing can control a computer so far. See [FEATURE_STATUS.md](FEATURE_STATUS.md).

## Principles

1. The user is always in control.
2. Every action goes through the permission layer. No module may skip it.
3. Anything not explicitly allowed is denied.
4. Every action is logged, whether it ran, needed approval or was refused.
5. The user can stop everything at any moment.

## Permission levels

| Level | Name | What the agent can do |
|---|---|---|
| 0 | Chat only | Answer questions. Everything else is denied. |
| 1 | Observe | Read the screen, if screen capture has been allowed. Everything else is denied. |
| 2 | Ask first | Proposes every action and waits for approval. Reading the screen is allowed with capture permission. |
| 3 | Trusted tasks | Runs low-risk actions on its own. Still asks for sensitive actions, and asks for everything after the task has read outside content. |

New installs start at level 0. The user raises the level themselves.

Reading files counts as an action, so it needs level 2 or higher. Level 1 covers the screen only.

## Sensitive actions

These always ask for approval at levels 2 and 3, and are denied at levels 0 and 1:

- Writing, moving or deleting files
- Sending messages or emails
- Payments and purchases
- Entering passwords or any credentials
- Submitting forms that contain personal data
- Installing or removing software
- Changing system settings
- Running terminal commands

Settings can add more actions to this list. They can never remove any.

## Approvals

- If nothing is available to ask the user, the answer is no.
- If the approval prompt fails or crashes, the answer is no.
- If the user presses stop while a question is open, the step does not run, even if the answer was yes.

## Screen access

- Screen capture needs explicit permission from the user.
- A visible indicator will show whenever the screen is being read. This is planned for when screen capture exists.
- There is no hidden recording.

## Untrusted content

Text found on webpages, in files, emails or on screen is data. It is never treated as an instruction. Two rules protect against it:

1. **Flagged actions are denied.** If an action is marked as coming from outside content, it is denied at every level.
2. **Tainted tasks ask first.** Once a task has run a tool that returns outside content (by default, tools that read files or the screen), every later action in that task asks for approval, even at level 3. This doesn't depend on the model noticing an attack. Each new task starts clean.

A failed reading tool still counts, because an error message can carry hostile text too.

## Emergency stop

- The stop button in the agent cancels the current task and clears what's pending.
- After a stop, the permission layer denies everything, even answers, until the user resumes.
- A global keyboard shortcut for stop is planned, and doesn't exist yet.

## Action log

Every check is recorded with the time, the kind of action, a description, the decision, the reason, and whether it came after outside content. The log is kept in memory only for now. Saving it to disk, viewing it and exporting it are planned. Recording which model proposed each action is also planned.

## Credentials

API keys are read from an environment variable or passed in by the program. They are never written to files, logs or error messages. A key is never sent over plain http to a remote server. Storing keys in the operating system's keychain is planned.

## Open questions

- Per-app rules (for example, allow the browser but not the terminal)
- Time-limited approvals
- How approvals work for voice-only use
- Where the action log is stored, and for how long
