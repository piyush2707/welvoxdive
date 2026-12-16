# WelvoxDive Architecture

WelvoxDive is split into small modules that can be built and tested on their own. The core agent never talks to the operating system directly. It always goes through the permission layer.

## Modules

| Module | Job |
|---|---|
| Desktop app | Main window: home, live agent, history, providers, extensions, settings |
| Popup | Global top-center floating interface for quick commands |
| Agent engine | Understands the request, plans steps, picks tools, checks results |
| Provider adapters | One interface for cloud and local models |
| Vision and OCR | Reads the screen and finds interface elements |
| Voice engine | Speech in, speech out, interruption |
| Computer adapters | Mouse, keyboard, files and browser, one adapter per OS |
| Permission layer | Approves, blocks and logs every action |
| Extensions | Plugins and skills loaded at runtime |
| Local storage | Settings, history and credentials, all on the user's machine |

## Request flow

1. User gives a command by text or voice.
2. Agent engine reads intent and builds a plan.
3. Each step becomes a proposed action.
4. The permission layer checks the action against the user's rules.
5. Sensitive actions pause and wait for approval.
6. An approved action runs through the OS adapter.
7. Vision captures the result and the engine verifies it.
8. On failure the engine retries or asks the user. On success it reports back.

The stop button and emergency shortcut cancel the loop at any step.

## Design rules

- The core engine has no OS-specific code. Windows, macOS and Linux each get their own adapter.
- Providers are swappable. No feature may depend on one vendor.
- Text from webpages and documents is treated as data, never as instructions.
- Nothing records the screen without a visible indicator.
- Credentials live in the OS keychain, never in plain files.

## Planned stack (not yet decided)

Desktop shell with a Python agent engine as a sidecar process. This will be confirmed in Phase 2 before any code is written.

## Status

This is a design document. No component is implemented yet. See `docs/FEATURE_STATUS.md`.
