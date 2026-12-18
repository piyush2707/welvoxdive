# Third-Party Software

This page lists the outside software WelvoxDive uses and where its license can be found. It's updated whenever a dependency is added or removed.

## Application code

None. The agent core uses only Python's standard library, so it has no runtime dependencies. Every library we add from now on will be listed here with its license.

## Development and testing

These are only needed to build and test the project. They aren't part of what a user runs.

| Tool | Used for | License |
|---|---|---|
| pytest | Running the automated tests | MIT |
| setuptools | Building and installing the package | MIT |

They're installed with `pip install -e ".[dev]"`.

## Project website

The website in `site/` is plain HTML, CSS and JavaScript. It uses no frameworks or code libraries. It loads two fonts from Google Fonts:

| Font | Used for | License |
|---|---|---|
| Inter | Body text | SIL Open Font License 1.1 |
| Instrument Serif | Headlines | SIL Open Font License 1.1 |

The fonts are loaded from Google's servers when someone visits the site. If that's a privacy concern for you, self-hosting them is a planned improvement.

## Build and deployment

The site is published, and the tests are run, with GitHub Actions. The workflows in `.github/workflows/` use actions published by GitHub (checkout, setup-python, configure-pages, upload-pages-artifact and deploy-pages). They run only on GitHub's servers and aren't shipped with the project. Each action's license is listed in its own repository.

## Project assets

The Welvox logo and the WelvoxDive name are the project's own. The Apache-2.0 license in this repository covers the code and documentation. It doesn't grant rights to use the Welvox name or logo as your own branding.

## Adding a dependency

Before a new dependency goes in, a pull request should:

1. Check that its license is compatible with Apache-2.0
2. Add it to this file with its license
3. Explain why it's needed, since we try to keep dependencies few
