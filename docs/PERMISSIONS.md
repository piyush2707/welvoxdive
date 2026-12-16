# WelvoxDive Permissions

WelvoxDive can only act on a computer when the user allows it. This document describes the permission model the project is designed around. Nothing here is implemented yet. See `docs/FEATURE_STATUS.md`.

## Principles

1. The user is always in control.
2. Every action goes through the permission layer. No module may skip it.
3. Anything not explicitly allowed is denied.
4. Every action is logged, whether it ran, was blocked or was refused.
5. The user can stop everything at any moment.

## Permission levels

| Level | Name | What the agent can do |
|---|---|---|
| 0 | Chat only | Answer questions. No screen access, no control. |
| 1 | Observe | Read the screen when asked. No clicks, typing or file changes. |
| 2 | Ask first | Propose each action and wait for approval before running it. |
| 3 | Trusted tasks | Run low-risk actions on its own. Ask for anything sensitive. |

New installs start at level 0. The user raises the level themselves.

## Sensitive actions

These always need approval, at every level:

- Deleting, moving or overwriting files
- Sending messages or emails
- Purchases and payments
- Entering passwords or any credentials
- Installing or removing software
- Changing system settings
- Running terminal commands
- Opening or submitting forms with personal data

## Screen access

- Screen capture needs explicit permission, granted by the user.
- A visible indicator shows whenever the screen is being read.
- There is no hidden recording. Captures are used for the current task and are not stored unless the user turns that on.

## Untrusted content

Text found on webpages, in documents, emails or images is data. It is never treated as an instruction. If content tries to give the agent commands, the agent ignores it and tells the user.

## Emergency stop

- A stop button in the popup and the main app
- A global keyboard shortcut that cancels the running task immediately
- Stopping cancels the current action and clears the pending plan

## Action log

Each entry records the time, the proposed action, the decision (approved, denied or auto-allowed), the result, and which model proposed it. The user can view and export the log from Task History.

## Credentials

API keys are stored in the operating system's secure keychain, never in plain-text files or in the action log.

## Open questions for Phase 2

- Per-app permission rules (for example, allow the browser but not the terminal)
- Time-limited approvals
- How approvals work for voice-only use
