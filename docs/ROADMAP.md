# WelvoxDive — Roadmap

> From an early desktop-agent foundation
> toward an intelligent, permission-controlled
> computer experience.

WelvoxDive is an open-source desktop AI
agent project under active development.

The roadmap describes intended priorities,
milestones, and future capabilities.

A roadmap item is not a guarantee that
the corresponding feature is currently
available or production-ready.

For current implementation maturity, see
[FEATURE_STATUS.md](FEATURE_STATUS.md).

---

## Current direction

**Development stage:** Early desktop-agent
foundation.

**Current documented release:** V0.1.0

**Primary priorities:**

- Desktop reliability
- Agent integration
- Permission enforcement
- Provider connectivity
- Real-world validation
- Transparent documentation

**Official resources:**

- [Website](https://piyush2707.github.io/welvoxdive/)
- [GitHub](https://github.com/piyush2707/welvoxdive)
- [Releases](https://github.com/piyush2707/welvoxdive/releases)

---

## Development milestones

| Milestone | Status |
|---|---|
| Public repository | Available |
| Agent-core foundation | Implemented |
| Permission-policy foundation | Implemented |
| Desktop runtime foundation | Implemented |
| Floating-popup foundation | Implemented |
| Windows installer | Published |
| macOS disk image | Published |
| Integrated desktop-agent MVP | In progress |
| Physical-device validation | Not established |
| Production-ready desktop release | Planned |
| Extension ecosystem | Planned |

Status reflects documented development
evidence rather than a claim of complete
end-to-end functionality.

---

# Phase 1 — Public foundation

**Status:** Established

The foundation introduces WelvoxDive as
a publicly accessible open-source project.

### Deliverables

- [x] Public GitHub repository
- [x] Architecture documentation
- [x] Feature-status documentation
- [x] Permission documentation
- [x] Project website
- [x] Contribution documentation
- [x] Security documentation
- [x] Extension documentation
- [x] Public development direction

### Success criteria

A new contributor should be able to:

1. Understand the project.
2. Identify implemented capabilities.
3. Understand security limitations.
4. Explore the source repository.
5. Follow development progress.

### Documentation improvement

Keep public documentation aligned with
the actual repository and releases.

---

# Phase 2 — Agent core

**Status:** Foundation implemented;
integration and validation ongoing.

The agent core provides the reasoning,
action-selection, permission, and
verification foundations.

### Existing development areas

- [x] Agent-engine source
- [x] Action representation
- [x] Tool infrastructure
- [x] Permission-policy infrastructure
- [x] Provider abstraction
- [x] Automated test infrastructure
- [x] Untrusted-content protection
- [x] Verification infrastructure
- [x] Recovery infrastructure
- [x] Action-history infrastructure

Checked items indicate repository
foundations, not production maturity.

### Remaining priorities

- [ ] Validate complete agent lifecycle
- [ ] Connect real provider responses
- [ ] Validate tool execution outcomes
- [ ] Improve recovery behavior
- [ ] Improve task cancellation
- [ ] Improve error reporting
- [ ] Validate permission enforcement
- [ ] Improve action-context classification
- [ ] Strengthen independent verification
- [ ] Document supported agent workflows

### Success criteria

The agent should be able to:

1. Receive a natural-language request.
2. Produce a structured action proposal.
3. Evaluate permissions.
4. Request approval when necessary.
5. Execute an authorized action.
6. Verify the outcome.
7. Report success or failure honestly.
8. Stop safely when requested.

---

# Phase 3 — Desktop runtime

**Status:** Foundation implemented.

WelvoxDive includes desktop-runtime,
launcher, popup, and packaging
infrastructure.

### Existing development areas

- [x] Desktop runtime source
- [x] Desktop launcher
- [x] Desktop-popup foundation
- [x] Application lifecycle infrastructure
- [x] Desktop-platform abstraction
- [x] Windows packaging
- [x] macOS packaging

### Remaining priorities

- [ ] Validate Windows installation
- [ ] Validate macOS installation
- [ ] Validate first-launch behavior
- [ ] Validate runtime shutdown
- [ ] Improve startup diagnostics
- [ ] Improve graphical compatibility
- [ ] Validate desktop dependencies
- [ ] Improve cross-platform consistency
- [ ] Document platform-specific limitations
- [ ] Evaluate Linux distribution

### Success criteria

A supported desktop environment should
be able to:

1. Install WelvoxDive.
2. Launch the desktop runtime.
3. Open the interface.
4. Close cleanly.
5. Report startup failures clearly.
6. Operate consistently within its
   documented compatibility boundary.

---

# Phase 4 — Floating interface

**Status:** Foundation implemented;
experience validation ongoing.

The floating interface is intended to
become the primary interaction surface
for WelvoxDive.

### Existing development areas

- [x] Popup source
- [x] Popup application
- [x] Popup bridge
- [x] Popup window
- [x] Local interface resources
- [x] Shortcut infrastructure

### Planned improvements

- [ ] Validate popup positioning
- [ ] Validate global shortcut behavior
- [ ] Improve keyboard navigation
- [ ] Improve accessibility
- [ ] Improve responsive window sizing
- [ ] Improve task-state presentation
- [ ] Connect real agent execution
- [ ] Add visible approval requests
- [ ] Add visible cancellation controls
- [ ] Improve error presentation
- [ ] Validate focus behavior
- [ ] Validate multiple-display behavior

### Success criteria

A user should be able to:

1. Open the interface reliably.
2. Enter a natural-language request.
3. Understand what the agent is doing.
4. Review sensitive actions.
5. Stop an active task.
6. See a truthful final result.

The interface should distinguish real
execution from demonstrations or
simulated interactions.

---

# Phase 5 — Controlled computer interaction

**Status:** Experimental foundations.

WelvoxDive contains computer-interaction
modules, but broad desktop reliability
has not been established.

### Development areas

- Application management
- Screen capture
- Keyboard and mouse interaction
- Clipboard operations
- Browser automation
- Filesystem operations
- System monitoring
- Background automation

### Planned priorities

- [ ] Validate screen capture
- [ ] Validate application detection
- [ ] Validate keyboard input
- [ ] Validate mouse interaction
- [ ] Validate clipboard behavior
- [ ] Validate browser navigation
- [ ] Validate workspace boundaries
- [ ] Improve action confirmation
- [ ] Improve failure recovery
- [ ] Improve platform-specific adapters

### Controlled-action milestone

Start with a small, observable action
rather than unrestricted autonomy.

Examples of validation targets:

- Open a non-sensitive application.
- Inspect an approved workspace.
- Read a permitted file.
- Navigate to an approved webpage.
- Capture a screen when authorized.

### Success criteria

Every integrated action should:

1. Have a defined purpose.
2. Pass the applicable permission
   policy.
3. Produce an observable outcome.
4. Report failures.
5. Respect documented boundaries.
6. Avoid claiming success without
   supporting evidence.

---

# Phase 6 — Visual understanding

**Status:** Experimental infrastructure.

WelvoxDive includes screen-capture and
visual-understanding foundations.

The long-term goal is structured,
context-aware desktop perception.

### Planned priorities

- [ ] Validate captured screen frames
- [ ] Integrate a supported vision model
- [ ] Evaluate OCR requirements
- [ ] Improve structured observations
- [ ] Improve application-context
      recognition
- [ ] Reduce unnecessary screen access
- [ ] Improve sensitive-content handling
- [ ] Improve visual verification
- [ ] Document provider limitations

### Success criteria

The system should distinguish:

- Observed evidence
- Model interpretation
- Uncertainty
- Missing information
- Confirmed outcomes

A visual observation should not
automatically authorize an action.

---

# Phase 7 — Voice interaction

**Status:** Authorization foundation.

Voice functionality introduces
additional privacy and lifecycle
requirements.

### Existing development areas

- [x] Voice-session infrastructure
- [x] Authorization concepts
- [x] Permission-request handling

### Planned priorities

- [ ] Validate microphone access
- [ ] Integrate speech recognition
- [ ] Integrate voice output
- [ ] Validate listening indicators
- [ ] Improve session cancellation
- [ ] Improve permission revocation
- [ ] Document audio-data handling
- [ ] Validate platform behavior
- [ ] Evaluate wake-phrase support

### Success criteria

Voice functionality should provide:

1. Meaningful user authorization.
2. Clear listening-state visibility.
3. Predictable session termination.
4. Documented data handling.
5. Honest representation of supported
   speech capabilities.

An authorization state alone is not
a complete voice assistant.

---

# Phase 8 — Workspace intelligence

**Status:** Experimental development.

Workspace intelligence is intended
to help the agent understand approved
projects and directories.

### Development areas

- Workspace inspection
- File search
- Directory trees
- Batch reading
- Workspace comparison
- File differences
- Duplicate detection
- Workspace statistics
- Python project inspection
- Dependency analysis
- Change planning
- Workspace verification

### Planned priorities

- [ ] Validate approved workspace roots
- [ ] Improve path-boundary enforcement
- [ ] Improve symbolic-link handling
- [ ] Improve read-size limits
- [ ] Improve change previews
- [ ] Improve destructive-action approval
- [ ] Improve verification evidence
- [ ] Improve large-workspace behavior
- [ ] Improve privacy controls
- [ ] Validate filesystem race limitations

### Success criteria

Workspace tools should help users
inspect and understand approved
content without implying unrestricted
filesystem access.

Changes should be distinguishable
from read-only inspection.

---

# Phase 9 — Model intelligence and routing

**Status:** Experimental infrastructure.

WelvoxDive aims to support modular
AI-provider integration.

### Development areas

- Provider abstraction
- Local-provider infrastructure
- OpenAI-compatible integration
- Anthropic-provider integration
- Model routing
- Fallback handling
- Circuit-breaker behavior

### Planned priorities

- [ ] Validate a real external model
- [ ] Validate a supported local model
- [ ] Improve provider configuration
- [ ] Improve timeout handling
- [ ] Improve failure reporting
- [ ] Validate fallback behavior
- [ ] Improve response validation
- [ ] Document provider requirements
- [ ] Improve credential handling
- [ ] Validate routing decisions

### Success criteria

Provider failures should not silently
appear as successful tasks.

The application should communicate:

- Which provider is configured
- Whether a request succeeded
- Whether a fallback was used
- Whether an outcome is verified
- Whether a capability is unavailable

Users should not assume that a
desktop installer includes a working
AI model or external subscription.

---

# Phase 10 — Verification and recovery

**Status:** Experimental infrastructure.

A reliable desktop agent must be able
to distinguish an attempted operation
from a successful operation.

### Planned priorities

- [ ] Validate recorded action outcomes
- [ ] Improve expected-output checks
- [ ] Connect independent evidence
- [ ] Improve task verification
- [ ] Improve recoverable failures
- [ ] Improve retry boundaries
- [ ] Improve cancellation handling
- [ ] Improve audit-history visibility
- [ ] Improve error explanations

### Verification principles

WelvoxDive should avoid claiming:

- A file was created without evidence.
- A message was sent without evidence.
- An installation succeeded without
  supporting confirmation.
- A desktop task completed merely
  because an action was attempted.

### Success criteria

Important operations should report:

```text
Requested
   │
   ▼
Authorized
   │
   ▼
Attempted
   │
   ▼
Observed outcome
   │
   ▼
Verified or unverified
