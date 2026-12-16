---
name: weekly-summary
description: Turn a folder of notes into a short weekly summary.
version: 0.1.0
author: Your name
license: Apache-2.0
tools: [files]
---

<!--
STATUS: planned format. WelvoxDive has no skills system yet, so nothing loads
this file today. It's an example of the shape we're designing toward.
See docs/extensions/BUILDING_SKILLS.md.
-->

# Weekly summary

## When to use this
The user asks for a summary of their week, or points at a folder of notes
and wants the main points pulled out.

## Steps
1. Ask which folder holds the notes, and which dates to cover.
2. List the files in that folder from those dates.
3. Read them and note the main topics, decisions and open questions.
4. Write a short summary: what happened, what was decided, what's still open.
5. Show the summary to the user. Don't save or send it anywhere yet.
6. If the user wants it saved, ask where, and wait for approval.

## Never
- Change or delete the original notes.
- Read files outside the folder the user chose.
- Send the summary anywhere without being asked.

## If something goes wrong
- If the folder is empty, say so and ask if the user meant another folder.
- If a file can't be read, skip it and tell the user which one.

## Example requests
- "Summarise my notes from this week."
- "Pull out the decisions from the meeting notes in this folder."
