# Building Skills (Draft)

**Status: planned.** There's no skills system yet. This page describes the design we're aiming for so people can give feedback early. Nothing here works today, and details will change. See [FEATURE_STATUS.md](../FEATURE_STATUS.md).

## What a skill is

A skill teaches the agent how to do a specific kind of task. It's mostly plain text instructions, not code. For example: "how to tidy a downloads folder", "how to fill in an expense report", or "how to prepare a weekly summary from my notes".

Skills are different from plugins. A plugin adds a new ability. A skill uses abilities the agent already has and tells it how to combine them well. See [BUILDING_PLUGINS.md](BUILDING_PLUGINS.md).

## Ground rules

These come from the [permission model](../PERMISSIONS.md).

1. A skill can't give the agent more permission than the user has granted.
2. Sensitive actions still ask the user first, even if the skill says to just do it.
3. A skill is a set of suggestions, not commands the user can't override. The user can stop it at any time.
4. A skill must never contain API keys, passwords or personal data.
5. A skill may only use tools the user has already allowed.

## Planned skill layout

    my-skill/
    ├── SKILL.md       # the instructions and a short description
    ├── README.md      # what it does and when to use it
    ├── LICENSE
    └── examples/      # optional sample requests and expected results

## Planned SKILL.md format

This is a sketch. The exact format isn't final.

    ---
    name: tidy-downloads
    description: Sort files in the Downloads folder into folders by type.
    version: 0.1.0
    author: Your name
    license: Apache-2.0
    tools: [files]
    ---

    # Tidy downloads

    ## When to use this
    The user asks to clean up, sort or organise their Downloads folder.

    ## Steps
    1. List the files in the folder.
    2. Group them by type (documents, images, installers, other).
    3. Show the user the proposed folders and which files go where.
    4. Wait for approval before moving
