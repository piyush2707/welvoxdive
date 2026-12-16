# Building Plugins (Draft)

**Status: planned.** There's no plugin system yet. This page describes the design we're aiming for so that people can give feedback early. Nothing here works today, and details will change. See [FEATURE_STATUS.md](../FEATURE_STATUS.md).

## What a plugin is

A plugin adds a new tool the agent can use. For example: reading a calendar, controlling a music player, or talking to a company's internal system.

Plugins are different from skills. A skill is a set of instructions that teaches the agent how to do a task. A plugin is code that adds a new ability. See [BUILDING_SKILLS.md](BUILDING_SKILLS.md).

## Ground rules

These come from the [permission model](../PERMISSIONS.md) and won't be negotiable.

1. A plugin can't act on the computer except through the permission layer.
2. A plugin must declare everything it needs up front. Anything it doesn't declare is denied.
3. Sensitive actions always ask the user first, even if a plugin requests otherwise.
4. Text a plugin fetches from the web, files or email is data, never instructions.
5. A plugin must never store or log API keys or credentials.
6. The user can disable or remove any plugin at any time.

## Planned plugin layout
