# Roadmap

WelvoxDive is built in six phases. Each phase has to work before the next one starts. There are no release dates, because dates for a project this early would be guesses.

Current status: **Phase 2, in progress.** See [FEATURE_STATUS.md](FEATURE_STATUS.md) for what actually exists.

## Phase 1: Public foundation (done, except the README)

Get the project ready for people to read, question and contribute to.

- [x] GitHub repository
- [x] Architecture document
- [x] Permission model
- [x] Project website with an interactive popup demo
- [x] Contribution, security and conduct files
- [x] Installation, extension and example docs
- [x] Issue and pull request templates
- [ ] README (written last, at the very end of the project)

Done when: someone new can understand what WelvoxDive is, what exists and how to help.

## Phase 2: Agent core (in progress)

The planning and decision-making part, with no computer control yet.

- [x] Permission layer: levels, approvals, audit log, emergency stop
- [x] Tool registry
- [x] Agent loop with a step limit and a stop
- [x] Provider interface and a scripted mock provider
- [x] OpenAI-compatible provider (cloud or local), tested against a fake server
- [x] Protection against outside content: flagged actions are denied, and a task that read outside content asks before acting
- [x] Automated tests on every commit
- [ ] Try the provider with a real model, cloud and local
- [ ] Task verification
- [ ] Error recovery beyond reporting the failure
- [ ] A second provider adapter
- [ ] Saved and viewable action log

Done when: the agent can take a request, plan it, and report a result in a safe test environment, using a real model.

## Phase 3: Desktop runtime

Connect the agent to a real computer, behind the permission layer.

- Operating system integration for the first supported platform
- Screen capture with a visible indicator
- Mouse and keyboard control
- Connecting the permission system to real actions, plus a global stop shortcut

Done when: the agent can complete a simple task on a real machine, and every action asks for or follows the user's permissions.

## Phase 4: Floating popup

The signature interface.

- Global keyboard shortcut
- Top-center floating popup
- Text and voice commands
- Live task status
- Expand into the full application

Done when: a user can trigger the popup from anywhere and run a task from it.

## Phase 5: Advanced intelligence

Make it smarter and more reliable.

- Screen understanding and OCR
- Voice interaction
- Error recovery
- Routing between multiple models

Done when: the agent handles failed steps on its own and can read what's on screen.

## Phase 6: Open ecosystem

Open it up to everyone.

- Plugins and agent skills
- Community extensions
- Plugin marketplace
- More operating systems

Done when: someone outside the core team can build and share an extension.

## First working version (MVP)

The first release will aim for a small set of things that really work rather than many that half work:

1. A working desktop application
2. The floating top-center popup
3. Natural-language commands
4. At least one working AI provider
5. Basic screen understanding
6. One controlled computer action
7. Visible task progress
8. Stop and approval controls

## How the roadmap changes

Phases may be reordered or split as we learn. Any change will be made in this file and explained in the commit message. A phase is only marked done after its features are tested and [FEATURE_STATUS.md](FEATURE_STATUS.md) is updated.
