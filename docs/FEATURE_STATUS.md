# Feature Status

This page is the single source of truth for what WelvoxDive can and
can't do today.

## Status labels

- **Implemented**: built and covered by automated tests
- **Experimental**: built, but real-world testing is incomplete
- **Planned**: designed, not built

## Project foundation

| Feature | Status | Notes |
|---|---|---|
| Architecture and permissions docs | Implemented | |
| Project website | Implemented | |
| Interactive popup demo | Implemented | Website simulation only |
| Automated tests | Implemented | CI targets Python 3.10 and 3.12 |

## Agent core

| Feature | Status | Notes |
|---|---|---|
| Agent loop | Implemented | |
| Step limit and stop | Implemented | |
| Tool registry | Implemented | |
| Permission checks and approvals | Implemented | |
| Required-tool verification | Experimental | |
| Expected-output verification | Experimental | |
| Independent evidence verifier | Experimental | Callback-based |
| Error recovery | Planned | |
| Multi-model routing | Planned | |

## Filesystem

| Feature | Status | Notes |
|---|---|---|
| Workspace path restriction | Experimental | Rejects traversal and symlinks |
| Read UTF-8 text files | Experimental | Configurable size limit |
| Write UTF-8 text files | Experimental | Permission layer must approve |
| List workspace directories | Experimental | |
| Real-world filesystem security review | Planned | Race-resistant OS-level path handling is still needed |

## AI providers

| Feature | Status | Notes |
|---|---|---|
| Scripted mock provider | Implemented | |
| OpenAI-compatible provider | Experimental | Fake-server tested |
| Local model provider | Experimental | Loopback-only |
| Real-model execution | Planned | |

## Safety

| Feature | Status | Notes |
|---|---|---|
| Sensitive actions always ask | Implemented | |
| Outside-content protection | Implemented | |
| Emergency stop logic | Implemented | |
| In-memory action log | Implemented | |
| Saved action log | Planned | |
| Visible screen-access indicator | Planned | |

## Computer control

| Feature | Status | Notes |
|---|---|---|
| Screen capture | Planned | |
| Mouse and keyboard control | Planned | |
| Browser control | Planned | |

## Interface

| Feature | Status | Notes |
|---|---|---|
| Global floating popup | Planned | |
| Main desktop application | Planned | |
| Task history screen | Planned | |

## Intelligence and ecosystem

| Feature | Status | Notes |
|---|---|---|
| Screen understanding and OCR | Planned | |
| Voice input and output | Planned | |
| Plugin system | Planned | |
| Agent skills | Planned | |
| Windows, macOS and Linux adapters | Planned | |

## Filesystem security limitation

The workspace module checks paths and rejects symbolic links, but ordinary
path checks cannot eliminate every race condition if another local process
can modify the workspace at the same time. It is an early development
boundary, not a hardened security sandbox.

## How this file is updated

A feature moves to Implemented only after automated tests pass and the
change is committed.
