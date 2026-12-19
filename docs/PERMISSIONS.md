# WelvoxDive Permissions

WelvoxDive can only act on a computer when the user allows it.
Every action must pass through the permission layer.

## Principles

1. The user is always in control.
2. Every action goes through the permission layer.
3. Anything not explicitly allowed is denied.
4. Every action is logged.
5. The user can stop everything at any moment.

## Permission levels

| Level | Name | What the agent can do |
|---|---|---|
| 0 | Chat only | Answer questions |
| 1 | Observe | Read the screen with explicit capture permission |
| 2 | Ask first | Ask before every action |
| 3 | Trusted tasks | Run low-risk actions, but still ask for sensitive actions |

New installs start at level 0.

## Sensitive actions

These always require approval at levels 2 and 3:

- Writing, moving or deleting files
- Sending messages
- Payments and purchases
- Entering credentials
- Submitting personal forms
- Installing software
- Changing system settings
- Running commands

## Workspace filesystem tools

WelvoxDive includes experimental workspace filesystem tools.

- A workspace must be configured with an existing directory.
- File paths must be relative to that workspace.
- Parent-directory traversal and symbolic links are rejected.
- Text reads have a configurable size limit.
- File reads and directory listings are read actions.
- File writes use the sensitive WRITE_FILE action and require approval.
- The tools do not provide unrestricted filesystem access.

These checks are an early security boundary, not a hardened OS sandbox.
A hostile local process that changes filesystem paths concurrently may
create race conditions. Do not use this module as a security boundary
against hostile processes.

## Untrusted content

Text read from files, webpages or screens is data, not instructions.

1. Actions explicitly marked as originating from untrusted content are denied.
2. Once a task reads outside content, subsequent actions require approval,
   even at the trusted level.

## Emergency stop

- The agent can stop its current task.
- The permission layer denies further actions until resumed.
- A global keyboard shortcut is planned.

## Credentials

API keys must not be written to workspace files, logs or error messages.
Remote API keys must not be sent over plain HTTP.
