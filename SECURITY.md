# Security Policy

WelvoxDive is designed to control a computer on a user's behalf, so security reports matter a lot here. Thank you for helping keep it safe.

## Current status

The project is in its early documentation phase and has no released software yet. Reports about the design in `docs/ARCHITECTURE.md` and `docs/PERMISSIONS.md` are welcome now. Once code is released, this policy will cover supported versions.

## Reporting a vulnerability

Please do not open a public issue for a security problem.

Use GitHub's private reporting instead:

1. Open the **Security** tab of this repository
2. Tap **Report a vulnerability**
3. Describe what you found

Helpful details to include:

- What the issue is and where it lives
- Steps to reproduce it
- What an attacker could do with it
- Any fix you'd suggest

## What happens next

- We aim to acknowledge reports within 7 days
- We'll investigate, keep you updated, and work on a fix
- We'll credit you in the release notes if you'd like that

## What counts as a security issue here

- Ways to run computer actions without passing through the permission layer
- Ways to bypass approval for sensitive actions
- Prompt injection from webpages, files or emails that makes the agent follow untrusted instructions
- Leaking or insecurely storing API keys or credentials
- Hidden or unauthorised screen capture
- Ways to defeat the stop button or emergency stop

## Please don't

- Test against other people's systems or data
- Publicly disclose an issue before we've had time to fix it
