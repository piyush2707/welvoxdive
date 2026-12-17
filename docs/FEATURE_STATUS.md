# Feature Status

This page is the single source of truth for what WelvoxDive can and can't do today. If a feature isn't marked Implemented, don't count on it.

## Status labels

- **Implemented**: built, tested and working
- **Experimental**: built, but lightly tested or untried in the real world
- **Planned**: designed, not built

The agent core is tested with a scripted fake model and a fake local AI server. It hasn't been run with a real model or on a real computer yet.

## Project foundation

| Feature | Status | Notes |
|---|---|---|
| Architecture and permissions docs | Implemented | |
| Project website | Implemented | |
| Interactive popup demo | Implemented | Website only, a simulation. It doesn't control anything. |
| Automated tests on every commit | Implemented | Python 3.10 and 3.12 |

## Agent core

| Feature | Status | Notes |
|---|---|---|
| Agent loop (ask model, check permissions, ask user, run tool) | Implemented | Tested with a scripted model |
| Step limit and stop | Implemented | In the engine. There's no stop button in a UI yet. |
| Tool execution through permission checks | Implemented | Test tools only. No real computer tools yet. |
| Step results sent back to the model | Implemented | |
| Planning with a real AI model | Experimental | Works against a fake server only |
| Task verification | Planned | |
| Error recovery beyond reporting the failure | Planned | |
| Multi-model routing | Planned | |

## AI providers

| Feature | Status | Notes |
|---|---|---|
| Scripted mock provider | Implemented | For tests and demos |
| OpenAI-compatible provider | Experimental | Tested against a fake local server, not a real model |
| Local models | Experimental | Same adapter, needs a local server such as Ollama. Not tried yet. |
| Safe key handling | Implemented | Env variable, never logged, never over plain http to a remote host |
| Other provider adapters | Planned | |
| API keys in the OS keychain | Planned | |

## Safety

| Feature | Status | Notes |
|---|---|---|
| Permission levels and approvals | Implemented | Logic and tests. Not connected to real actions yet. |
| Sensitive actions always ask | Implemented | |
| Outside-content protection (denial and taint tracking) | Implemented | |
| Emergency stop logic | Implemented | No global shortcut yet |
| In-memory action log | Implemented | |
| Saved and viewable action log | Planned | |
| Visible screen-access indicator | Planned | |

## Computer control

| Feature | Status | Notes |
|---|---|---|
| Screen capture | Planned | |
| Mouse and keyboard control | Planned | |
| File and browser control | Planned | |

## Interface

| Feature | Status | Notes |
|---|---|---|
| Global floating popup | Planned | |
| Main desktop application | Planned | |
| Task history screen | Planned | |

## Intelligence

| Feature | Status | Notes |
|---|---|---|
| Screen understanding and OCR | Planned | |
| Voice input and output | Planned | |

## Ecosystem

| Feature | Status | Notes |
|---|---|---|
| Plugin system | Planned | |
| Agent skills | Planned | |
| Windows support | Planned | The core is Python and not tied to one system. No adapter yet. |
| macOS support | Planned | |
| Linux support | Planned | |

## How this file is updated

A feature moves to Implemented only after it has been tested and the change is committed. Pull requests that add a feature must update this page.
