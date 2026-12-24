# WelvoxDive — Feature Status

> What exists today, what is experimental,
> and what is still ahead.

WelvoxDive is an open-source AI desktop agent
under active development.

The project contains a growing collection of
desktop interfaces, agent capabilities,
automation tools, safety controls, provider
integrations, and workspace intelligence.

This document describes feature maturity
without treating every source module as a
finished end-user product.

---

## 1. Status definitions

| Status | Meaning |
|---|---|
| Implemented | Source functionality and corresponding automated tests exist. |
| Experimental | Functionality exists, but real-world validation or integration remains incomplete. |
| Published | A release asset is available on GitHub. |
| Planned | Future capability not established as complete. |
| Not verified | End-to-end behavior has not been confirmed. |

A published installer does not automatically
mean that every capability inside the application
has been tested on physical hardware.

---

## 2. Release overview

### Current documented release

**WelvoxDive V0.1.0**

| Component | Status |
|---|---|
| Windows x64 installer | Published |
| macOS disk image | Published |
| Desktop packaging | Available |
| GitHub Pages website | Available |
| Desktop application | Early development |
| Production readiness | Not established |

### Official resources

- [Website](https://piyush2707.github.io/welvoxdive/)
- [GitHub repository](https://github.com/piyush2707/welvoxdive)
- [V0.1.0 release](https://github.com/piyush2707/welvoxdive/releases/tag/v0.0.1)

### Release downloads

- [Windows x64 installer](https://github.com/piyush2707/welvoxdive/releases/download/v0.0.1/WelvoxDive-0.0.1-Windows-x64.exe)

- [macOS disk image](https://github.com/piyush2707/welvoxdive/releases/download/v0.0.1/WelvoxDive-0.0.1-macOS.dmg)

---

## 3. Desktop experience

WelvoxDive is moving beyond a conceptual
agent into a packaged desktop application.

| Feature | Status |
|---|---|
| Desktop runtime | Implemented |
| Desktop launcher | Implemented |
| Floating popup | Implemented |
| Popup lifecycle | Implemented |
| Popup bridge | Implemented |
| Popup window | Implemented |
| Local popup interface | Implemented |
| Global shortcut infrastructure | Experimental |
| Application lifecycle management | Implemented |
| Windows packaging | Published |
| macOS packaging | Published |
| Physical Windows validation | Not verified here |
| Physical macOS validation | Not verified here |
| Linux distribution | Planned |
| Automatic updates | Planned |

### Desktop source modules

- `desktop_runtime.py`
- `desktop_popup.py`
- `desktop_platform.py`
- `launcher.py`
- `popup_application.py`
- `popup_bridge.py`
- `popup_ui.py`
- `popup_window.py`
- `shortcut.py`

### Related automated tests

- `test_desktop_runtime.py`
- `test_desktop_popup.py`
- `test_desktop_platform.py`
- `test_popup_application.py`
- `test_popup_bridge.py`
- `test_popup_window.py`
- `test_shortcut.py`
- `test_popup_runtime_integration.py`

The desktop foundation exists, but
operating-system behavior can differ
between development environments,
GitHub-hosted runners, and physical devices.

---

## 4. Agent intelligence

The agent core provides the foundation for
processing tasks, selecting tools, enforcing
permissions, and evaluating outcomes.

| Feature | Status |
|---|---|
| Agent engine | Implemented |
| Action representation | Implemented |
| Tool registry | Implemented |
| Permission policy | Implemented |
| Task verification | Experimental |
| Recovery infrastructure | Experimental |
| Model routing infrastructure | Experimental |
| Fallback provider infrastructure | Experimental |
| Circuit-breaker infrastructure | Experimental |
| Fully autonomous general-purpose execution | Not verified |
| Unrestricted background autonomy | Not established |

### Source modules

- `engine.py`
- `actions.py`
- `tools.py`
- `permissions.py`
- `verification.py`
- `recovery.py`

### Related automated tests

- `test_engine.py`
- `test_permissions.py`
- `test_verification.py`
- `test_recovery.py`
- `test_agent_core_integration.py`
- `test_model_router_agent_integration.py`
- `test_fallback_agent_integration.py`

---

## 5. Computer interaction

WelvoxDive contains foundations for
interacting with desktop environments.

| Feature | Status |
|---|---|
| Application management | Experimental |
| Application adapters | Experimental |
| Screen-capture infrastructure | Experimental |
| Mouse and keyboard control infrastructure | Experimental |
| Clipboard interaction | Experimental |
| Browser automation | Experimental |
| Filesystem interaction | Experimental |
| Background automation | Experimental |
| System monitoring | Experimental |
| Cross-platform reliability | Not verified |
| Unrestricted computer control | Not established |

### Source modules

- `application_manager.py`
- `application_adapter.py`
- `applications.py`
- `screen_capture.py`
- `input_control.py`
- `input_adapter.py`
- `clipboard.py`
- `browser_automation.py`
- `browser_adapter.py`
- `filesystem.py`
- `background_automation.py`
- `system_monitoring.py`

### Related automated tests

- `test_application_manager.py`
- `test_application_adapter.py`
- `test_screen_capture.py`
- `test_input_control.py`
- `test_input_adapter.py`
- `test_clipboard.py`
- `test_browser_automation.py`
- `test_filesystem.py`
- `test_background_automation.py`
- `test_system_monitoring.py`

These components should be considered
development foundations rather than a
guarantee that every desktop application
can already be controlled reliably.

---

## 6. Visual understanding

WelvoxDive includes an interface for
representing and analyzing captured
desktop frames.

| Feature | Status |
|---|---|
| Screen-frame representation | Experimental |
| Structured visual analysis | Implemented |
| Visual adapter interface | Implemented |
| Provider-backed visual understanding | Not established |
| Native OCR integration | Not established |
| Universal screen understanding | Planned |

### Source modules

- `screen_capture.py`
- `visual_understanding.py`

### Related automated tests

- `test_screen_capture.py`
- `test_visual_understanding.py`

The visual-understanding interface is
designed to accept a captured frame and
return structured observations.

It should not be confused with a completed,
production-ready computer-vision model.

---

## 7. Voice capabilities

WelvoxDive contains permission-controlled
voice-session infrastructure.

| Feature | Status |
|---|---|
| Voice-session lifecycle | Implemented |
| Voice permission requests | Implemented |
| Voice authorization tokens | Implemented |
| Wake-phrase request handling | Implemented |
| Voice adapter infrastructure | Experimental |
| Microphone capture | Not established |
| Speech recognition | Not established |
| Natural voice output | Not established |
| Always-listening assistant | Planned |

### Source modules

- `voice_assistant.py`
- `voice_adapter.py`

### Related automated tests

- `test_voice_assistant.py`

The current voice foundation is focused
on authorization and lifecycle management.

A listening state or approved voice session
does not itself establish that speech
recognition is operational.

---

## 8. Workspace intelligence

Workspace intelligence is one of the
largest areas of development in WelvoxDive.

The repository contains tools for examining,
comparing, searching, and understanding
workspace contents.

| Feature | Status |
|---|---|
| Workspace inspection | Experimental |
| Workspace search | Experimental |
| Directory-tree inspection | Experimental |
| Batch file reading | Experimental |
| Workspace comparison | Experimental |
| File-difference analysis | Experimental |
| Duplicate detection | Experimental |
| Workspace fingerprinting | Experimental |
| Workspace statistics | Experimental |
| Change-plan infrastructure | Experimental |
| Workspace previews | Experimental |
| Python project inspection | Experimental |
| Python dependency inspection | Experimental |
| Workspace verification | Experimental |
| Unified workspace toolkit | Experimental |
| File intelligence | Experimental |
| Autonomous project repair | Planned |

### Source modules

- `workspace_inspection.py`
- `workspace_search.py`
- `workspace_tree.py`
- `workspace_batch_read.py`
- `workspace_compare.py`
- `workspace_diff.py`
- `workspace_duplicates.py`
- `workspace_fingerprint.py`
- `workspace_stats.py`
- `workspace_change_plan.py`
- `workspace_preview.py`
- `workspace_python_api.py`
- `workspace_python_dependencies.py`
- `workspace_verification.py`
- `workspace_toolkit.py`
- `file_intelligence.py`

### Related automated tests

- `test_workspace_agent.py`
- `test_workspace_inspection.py`
- `test_workspace_search.py`
- `test_workspace_tree.py`
- `test_workspace_batch_read.py`
- `test_workspace_compare.py`
- `test_workspace_diff.py`
- `test_workspace_duplicates.py`
- `test_workspace_fingerprint.py`
- `test_workspace_stats.py`
- `test_workspace_change_plan.py`
- `test_workspace_preview.py`
- `test_workspace_python_api.py`
- `test_workspace_python_dependencies.py`
- `test_workspace_verification.py`
- `test_workspace_toolkit.py`
- `test_file_intelligence.py`

Workspace functionality remains subject
to permission boundaries and filesystem
security limitations.

---

## 9. AI providers and model routing

WelvoxDive is designed around a modular
provider architecture rather than permanent
dependence on a single AI provider.

| Feature | Status |
|---|---|
| Provider abstraction | Implemented |
| Local provider infrastructure | Experimental |
| OpenAI-compatible integration | Experimental |
| Anthropic provider integration | Experimental |
| Model-routing infrastructure | Experimental |
| Routing configuration | Experimental |
| Fallback handling | Experimental |
| Circuit-breaker behavior | Experimental |
| Live external-provider operation | Not verified here |
| Universal model compatibility | Planned |

### Related automated tests

- `test_local_provider.py`
- `test_openai_compatible.py`
- `test_anthropic_provider.py`
- `test_model_router.py`
- `test_routing_config.py`
- `test_fallback_provider.py`
- `test_circuit_breaker.py`
- `test_tools_and_providers.py`

### Provider security coverage

The repository also contains automated
tests covering areas such as:

- Credential handling
- Request validation
- Response validation
- Redirect security
- Request-size limits
- Response-size limits
- Timeout validation
- JSON structure validation
- Duplicate JSON keys
- Error privacy

These tests provide important development
coverage, but do not replace an independent
security audit or live-provider validation.

---

## 10. Safety and permissions

Safety is a core architectural concern
for WelvoxDive.

The project includes infrastructure for
evaluating actions, recording activity,
restricting sensitive operations, and
stopping agent execution.

| Feature | Status |
|---|---|
| Permission-policy infrastructure | Implemented |
| Action classification | Implemented |
| Emergency-stop infrastructure | Implemented |
| Action-history infrastructure | Implemented |
| Action-log infrastructure | Implemented |
| Recovery infrastructure | Experimental |
| Sensitive-operation protection | Experimental |
| Workspace boundary enforcement | Experimental |
| Background automation safety | Experimental |
| Independent security audit | Not established |
| Hardened operating-system sandbox | Not established |
| Universal protection against misuse | Not established |

### Source modules

- `permissions.py`
- `emergency_stop.py`
- `action_history.py`
- `action_log.py`
- `recovery.py`

### Related automated tests

- `test_permissions.py`
- `test_emergency_stop.py`
- `test_action_history.py`
- `test_action_log.py`
- `test_recovery.py`
- `test_tool_recovery.py`
- `test_taint.py`

### Important security limitation

WelvoxDive should not currently be treated
as a hardened security sandbox.

Path validation, application-level
permissions, and automated tests cannot
eliminate every operating-system risk.

Users should exercise caution before
granting access to sensitive files,
accounts, applications, or environments.

See [PERMISSIONS.md](PERMISSIONS.md).

---

## 11. Website and distribution

The WelvoxDive website introduces the
project, its capabilities, safety direction,
documentation, and desktop downloads.

| Feature | Status |
|---|---|
| Public website | Available |
| GitHub Pages deployment | Available |
| Desktop download distribution | Published |
| Dedicated documentation | Available |
| Responsive website design | Under development |
| Live desktop demonstrations | Planned |
| Automatic installer detection | Planned |
| In-app documentation | Planned |
| Community extension marketplace | Planned |

### Website directory

```text
site/
├── index.html
├── features.html
├── safety.html
├── download.html
├── docs.html
├── styles.css
└── script.js
