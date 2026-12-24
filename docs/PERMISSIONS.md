# WelvoxDive — Permissions & Safety

> Powerful computer interaction requires
> transparent boundaries and meaningful
> user control.

WelvoxDive is designed to connect AI
reasoning with desktop tools while
maintaining an explicit application-level
permission model.

This document explains how the current
permission policy works, which actions
require approval, and what protections
should not yet be assumed.

---

## 1. Core principles

WelvoxDive follows these architectural
principles:

1. The user should control sensitive
   operations.

2. Agent actions should be evaluated
   before execution.

3. Untrusted external content should
   be treated as data.

4. Permission decisions should be
   auditable.

5. Emergency stopping should deny
   further policy-authorized actions.

6. Desktop capabilities should not
   automatically receive unrestricted
   access.

7. Application-level protections should
   not be represented as a hardened
   operating-system sandbox.

---

## 2. Permission architecture

```text id="m6h7pa"
User request
     │
     ▼
Agent engine
     │
     ▼
Proposed action
     │
     ▼
Permission policy
     │
     ├── ALLOW ──► Execution may proceed
     │
     ├── ASK ────► Approval required
     │
     └── DENY ───► Action blocked
