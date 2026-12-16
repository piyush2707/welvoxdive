# Third-Party Software

This page lists the outside software WelvoxDive uses and where its license can be found. It's updated whenever a dependency is added or removed.

## Application code

None yet. The project has no application code, so there are no code dependencies. When Phase 2 starts, every library we add will be listed here with its license.

## Project website

The website in `site/` is plain HTML, CSS and JavaScript. It uses no frameworks or code libraries. It loads two fonts from Google Fonts:

| Font | Used for | License |
|---|---|---|
| Inter | Body text | SIL Open Font License 1.1 |
| Instrument Serif | Headlines | SIL Open Font License 1.1 |

The fonts are loaded from Google's servers when someone visits the site. If that's a privacy concern for you, self-hosting them is a planned improvement.

## Build and deployment

The site is published with GitHub Actions. The workflow in `.github/workflows/pages.yml` uses actions published by GitHub (checkout, configure-pages, upload-pages-artifact and deploy-pages). They run only during deployment and aren't shipped with the site. Each action's license is listed in its own repository.

## Project assets

The Welvox logo and the WelvoxDive name are the project's own. The Apache-2.0 license in this repository covers the code and documentation. It doesn't grant rights to use the Welvox name or logo as your own branding.

## Adding a dependency

Before a new dependency goes in, a pull request should:

1. Check that its license is compatible with Apache-2.0
2. Add it to this file with its license
3. Explain why it's needed, since we try to keep dependencies few
