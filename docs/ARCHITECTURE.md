# WelvoxDive Architecture

> A modular, permission-conscious desktop companion
> designed to connect artificial intelligence with
> the user's computing environment.

WelvoxDive explores a more natural relationship
between people and computers.

Instead of treating artificial intelligence as
a separate website or chat window, WelvoxDive
brings the assistant experience closer to the
desktop itself.

The architecture is designed around modularity,
user control, provider independence, verification,
and gradual expansion.

---

## Contents

- [Architecture principles](#architecture-principles)
- [System overview](#system-overview)
- [Repository structure](#repository-structure)
- [Desktop runtime](#desktop-runtime)
- [Floating popup](#floating-popup)
- [Agent engine](#agent-engine)
- [AI providers](#ai-providers)
- [Permission system](#permission-system)
- [Computer interaction](#computer-interaction)
- [Workspace intelligence](#workspace-intelligence)
- [Verification and recovery](#verification-and-recovery)
- [Voice and visual understanding](#voice-and-visual-understanding)
- [Website architecture](#website-architecture)
- [Desktop distribution](#desktop-distribution)
- [Task lifecycle](#task-lifecycle)
- [Security boundaries](#security-boundaries)
- [Extension architecture](#extension-architecture)
- [Future architecture](#future-architecture)

---

# Architecture principles

WelvoxDive follows seven foundational principles.

## 1. Human control

The user should remain in control of the
computer, the task, and the permissions
granted to the assistant.

Sensitive operations must not be treated as
ordinary background activity.

## 2. Modular design

Each major capability is separated into
smaller modules.

This allows components to evolve without
requiring the entire project to be rewritten.

Examples include:

- AI providers
- Permission management
- Desktop interaction
- Screen capture
- Input control
- Workspace intelligence
- Voice interaction
- Verification
- Recovery

## 3. Provider independence

WelvoxDive should not depend on a single
artificial intelligence vendor.

The agent architecture uses a provider
abstraction so that different model
implementations can be introduced.

Provider support and real-world
compatibility must be verified separately.

## 4. Permission-conscious execution

A model proposing an action is not
equivalent to authorization.

The permission layer evaluates actions
before execution.

## 5. Observable behavior

Important operations should be understandable
to the user.

The long-term direction includes:

- Action history
- Task progress
- Approval requests
- Visible activity indicators
- Verification results
- Emergency stop controls

## 6. Evidence over assumptions

An agent should not declare a task successful
simply because it attempted an action.

Verification components are intended to
evaluate available evidence and distinguish
between attempted and confirmed outcomes.

## 7. Incremental development

WelvoxDive is an evolving project.

The presence of a source module does not
automatically mean that its functionality
is production-ready, integrated, or
verified across operating systems.

See [FEATURE_STATUS.md](FEATURE_STATUS.md)
for capability status.

---

# System overview

The high-level architecture separates
interaction, intelligence, permissions,
execution, and verification.

```text
                USER
                  |
                  v
        +-------------------+
        | Desktop Interface |
        | Floating Popup    |
        +-------------------+
                  |
                  v
        +-------------------+
        | Desktop Runtime   |
        | Application Layer |
        +-------------------+
                  |
                  v
        +-------------------+
        |   Agent Engine    |
        +-------------------+
                  |
        +---------+---------+
        |                   |
        v                   v
+---------------+   +----------------+
| AI Providers  |   | Tool Registry  |
+---------------+   +----------------+
                            |
                            v
                   +----------------+
                   | Permission     |
                   | Layer          |
                   +----------------+
                            |
                            v
                   +----------------+
                   | Approved Tool  |
                   | Execution      |
                   +----------------+
                            |
              +-------------+-------------+
              |             |             |
              v             v             v
         Workspace       Desktop       Other
         Operations      Adapters      Tools
              |             |             |
              +-------------+-------------+
                            |
                            v
                   +----------------+
                   | Verification   |
                   | and Recovery   |
                   +----------------+
                            |
                            v
                     User Feedback
