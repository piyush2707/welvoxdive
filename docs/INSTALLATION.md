# Installation

WelvoxDive can't be installed as an app yet. There's an agent core you can run and test, but it isn't connected to a real computer, and there's no desktop app. Anything described under "Planned" is a design, not something that works today.

## What you can do today

- Read the [architecture](ARCHITECTURE.md) and the [permission model](PERMISSIONS.md)
- Try the popup demo on the project site: https://piyush2707.github.io/welvoxdive/ (it's a simulation and doesn't control your computer)
- Check [FEATURE_STATUS.md](FEATURE_STATUS.md) to see what exists
- Run the tests and the agent demo on your own machine (below)
- Star or watch the repository to follow progress

## Run the tests and the demo

You need Python 3.10 or newer and git.

```
git clone https://github.com/piyush2707/welvoxdive.git
cd welvoxdive
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
python examples/run_mock_demo.py
```

On Windows, activate the environment with `.venv\Scripts\activate` instead of the `source` line.

The demo uses a scripted fake model and in-memory tools. It shows the agent loop, the approval step and the protection against outside content. It doesn't touch your files or your screen.

The tests also run automatically on GitHub for every change, on Python 3.10 and 3.12.

## Planned: what setup will look like

This is the intended flow and it may change.

1. Download and install the app.
2. Pick an AI provider, cloud or local, and add your own API key. Keys will be stored in the operating system's secure keychain.
3. Start at permission level 0 (chat only) and raise it when you're ready.
4. Allow screen access when you want the agent to see your screen. A visible indicator will show whenever it's on.

## Planned: requirements

Not final.

- A desktop operating system. Which one comes first will be announced when Phase 3 starts.
- An API key for a supported cloud provider, or a local model runner
- Your permission for screen capture and computer control, granted by you

## Questions or problems

Open an issue in this repository. Please don't post API keys or screenshots that show private information.
