# WelvoxDive Architecture

WelvoxDive is split into small modules that can be built and tested on their own. The core agent never talks to the operating system directly. Every action goes through the permission layer first.

## What exists today

The agent core is written and tested. It's plain Python (3.10 and up) with no runtime dependencies. It isn't connected to a real computer yet, and no real AI model has been tried with it. [FEATURE_STATUS.md](FEATURE_STATUS.md) has the exact list.

| File | What it does |
|---|---|
| `src/welvoxdive/actions.py` | The kinds of things the agent can propose, and which ones are sensitive |
| `src/welvoxdive/permissions.py` | Decides allow, ask or deny for every action, and keeps the audit log |
| `src/welvoxdive/tools.py` | The registry of tools, each marked with the kind of action it performs |
| `src/welvoxdive/engine.py` | The agent loop: ask the model, check permissions, ask the user, run the tool |
| `src/welvoxdive/providers/base.py` | The interface every AI provider follows |
| `src/welvoxdive/providers/mock.py` | A scripted provider for tests and demos |
| `src/welvoxdive/providers/openai_compatible.py` | A provider for services that use the OpenAI chat format, cloud or local |

## Planned modules

None of these are built yet.

| Module | Job |
|---|---|
| Desktop app | Main window: home, live agent, history, providers, extensions, settings |
| Popup | Global top-center floating interface for quick commands |
| Vision and OCR | Reads the screen and finds interface elements |
| Voice engine | Speech in, speech out, interruption |
| Computer adapters | Mouse, keyboard, files and browser, one adapter per operating system |
| Extensions | Plugins and skills loaded at runtime |
| Local storage | Settings, history and credentials, kept on the user's machine |

## How a task runs

1. The user gives the agent a goal.
2. The engine asks the provider for the next step. It sends the goal, the tools on offer, and what has happened so far.
3. The provider answers with either a tool call or a final answer.
4. A tool call becomes an action, and the permission layer decides: allow, ask, or deny.
5. If it has to ask, the approval handler is called. With no handler, or if the handler fails, the answer is no.
6. If the action is allowed, the tool runs and the result is recorded.
7. If the tool brought in outside content (file text or screen text), the task is marked as tainted. Every later action in that task asks first, even at the trusted level.
8. The result goes back to the provider and the loop repeats until the model gives a final answer, the user stops it, something fails, or the step limit is reached (20 by default).

Stop works at any point. It cancels the loop and makes the permission layer deny everything until the user resumes.

## Design rules

- The core engine has no operating system code. Windows, macOS and Linux will each get their own adapter.
- Providers are swappable. No feature may depend on one vendor.
- Text from webpages, files and screens is data, never instructions.
- Nothing records the screen without a visible indicator.
- API keys are never written to files, logs or error messages.

## Providers

Every provider implements one method: given the goal, the tools and the history, return the next step.

The OpenAI-compatible provider asks the model to reply with one small JSON object, either a tool call or a final answer. Tool results are wrapped in markers that tell the model they are untrusted data. It works with cloud services and with local servers that speak the same format. So far it's been tested only against a fake local server, not against a real model.

## Testing

- The tests run with pytest.
- GitHub Actions runs them on every commit, on Python 3.10 and 3.12, and also runs the agent demo in `examples/run_mock_demo.py`.

## Repository layout

    src/welvoxdive/     the agent core (the single Python package)
    tests/              automated tests
    examples/           a runnable demo and example config and skill files
    docs/               documentation
    site/               the project website
    .github/            workflows and issue templates

Folders for the desktop app, operating system adapters, vision and voice will be added when those phases start.

## Planned stack

The agent core is Python, which is settled. The desktop shell hasn't been decided. Tauri is the current idea. This will be confirmed before Phase 3 starts.
