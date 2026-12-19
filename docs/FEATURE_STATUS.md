# Feature Status

This page is the single source of truth for what WelvoxDive can and
can't do today. If a feature isn't marked Implemented, don't count
on it.

## Status labels

- **Implemented**: built and covered by automated tests
- **Experimental**: built, but real-world testing is incomplete
- **Planned**: designed, not built

The agent core has automated tests using a scripted mock provider
and a fake local AI server. Real-model execution has not yet been
verified.

## Project foundation

| Feature | Status | Notes |
|---|---|---|
| Architecture and permissions docs | Implemented | |
| Project website | Implemented | |
| Interactive popup demo | Implemented | Website simulation only. It doesn't control anything. |
| Automated tests | Implemented | CI tests Python 3.10 and 3.12. |

## Agent core

| Feature | Status | Notes |
|---|---|---|
| Agent loop | Implemented | Model, permission checks, approval and tool execution |
| Step limit and stop | Implemented | Engine logic; no UI stop button yet |
| Tool execution through permission checks | Implemented | Test tools only; no real computer tools yet |
| Step results sent back to model | Implemented | |
| Planning with a real AI model | Experimental | Fake-server tested; real-model testing pending |
| Required-tool verification | Experimental | Checks recorded successful tool outcomes |
| Expected-output verification | Experimental | Checks recorded output text |
| Independent evidence verifier | Experimental | Uses separately configured read-only inspection callbacks |
| Real filesystem and screen verification | Planned | Requires actual computer-runtime tools and platform testing |
| Error recovery beyond reporting failure | Planned | |
| Multi-model routing | Planned | |

## AI providers

| Feature | Status | Notes |
|---|---|---|
| Scripted mock provider | Implemented | For tests and demos |
| OpenAI-compatible provider | Experimental | Fake-server tested; real service testing pending |
| Local model provider | Experimental | Loopback-only adapter for OpenAI-compatible local servers |
| Ollama endpoint helper | Experimental | Uses the OpenAI-compatible API endpoint |
| LM Studio endpoint helper | Experimental | Uses the OpenAI-compatible API endpoint |
| Local API-key handling | Implemented | Local provider sends no API key |
| Remote API-key transport protection | Implemented | Existing provider rejects keys over plain HTTP to remote hosts |
| Real local-model execution | Planned | Must be tested with an actual running model |
| Other native provider adapters | Planned | |

## Safety

| Feature | Status | Notes |
|---|---|---|
| Permission levels and approvals | Implemented | Logic and tests; no real computer actions yet |
| Sensitive actions always ask | Implemented | |
| Outside-content protection | Implemented | Denial and taint tracking |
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
| Windows support | Planned | No platform adapter yet |
| macOS support | Planned | |
| Linux support | Planned | |

## Verification limitation

Independent evidence checks depend on callbacks supplied by the application.
The current example uses simulated in-memory state, not the real filesystem.
Production integrations must provide safe, read-only inspectors and test them
against their actual platform.

## How this file is updated

A feature moves to Implemented only after it has been tested and the
change is committed. Pull requests that add features must update this page.
