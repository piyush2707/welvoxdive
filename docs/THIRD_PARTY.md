# WelvoxDive — Third-Party Software

WelvoxDive uses external software, libraries,
services, and development tools to build,
test, package, and distribute its application.

This document explains the purpose and
licensing considerations of those components.

---

## 1. Project license

WelvoxDive declares the following license:

**Apache License 2.0**

See [LICENSE](../LICENSE).

Third-party dependencies retain their
respective licenses.

The WelvoxDive license does not replace
the licensing requirements of external
software.

---

## 2. Dependency overview

| Component | Purpose |
|---|---|
| Python | Application runtime |
| setuptools | Package building |
| pytest | Automated testing |
| pynput | Desktop input |
| pywebview | Desktop interface |
| PyInstaller | Application packaging |
| Inno Setup | Windows installer |
| hdiutil | macOS DMG creation |
| GitHub Actions | Automation |
| GitHub Pages | Website hosting |
| Google Fonts | Website typography |

---

## 3. Python runtime

WelvoxDive requires Python 3.10 or newer.

| Property | Value |
|---|---|
| Software | Python |
| License | Python Software Foundation License |
| Purpose | Application runtime |
| Website | https://www.python.org/ |

The Python standard library provides
foundational functionality such as:

- Filesystem operations
- Logging
- Process management
- Threading
- JSON processing
- HTTP utilities
- Path handling
- Type annotations

The Python standard library is included
with Python and is not declared as a
separate pip dependency.

Python distributions may include
separately licensed components.

See [Python licensing](https://docs.python.org/3/license.html).

---

## 4. Core application dependencies

The project currently declares:

```toml
dependencies = []
```

The base Python package therefore has
no mandatory third-party Python runtime
dependencies.

Optional desktop capabilities require
additional libraries.

---

## 5. Desktop dependencies

The desktop dependency group is defined
in `pyproject.toml`.

```toml
desktop = [
    "pynput>=1.7.7",
    "pywebview>=5.0",
]
```

Installation:

```bash
python -m pip install ".[desktop]"
```

### pynput

| Property | Value |
|---|---|
| Minimum version | 1.7.7 |
| Purpose | Keyboard and mouse infrastructure |
| License | LGPL-3.0-or-later |
| Package | https://pypi.org/project/pynput/ |
| Source | https://github.com/moses-palmer/pynput |

pynput provides infrastructure for
keyboard listeners, global shortcuts,
and supported desktop input operations.

Its behavior may depend on:

- Operating-system permissions
- Graphical environment
- Display server
- Platform compatibility

The applicable LGPL licensing
requirements should be reviewed when
redistributing bundled applications.

### pywebview

| Property | Value |
|---|---|
| Minimum version | 5.0 |
| Purpose | Desktop graphical interface |
| License | BSD-3-Clause |
| Package | https://pypi.org/project/pywebview/ |
| Source | https://github.com/r0x0r/pywebview |

pywebview provides a native desktop
window capable of rendering HTML,
CSS, and JavaScript.

WelvoxDive uses it as part of its
desktop-popup infrastructure.

Rendering behavior may depend on
the operating system and available
webview backend.

---

## 6. Development dependencies

The development dependency group is
defined in `pyproject.toml`.

```toml
dev = [
    "pytest>=8",
]
```

Installation:

```bash
python -m pip install -e ".[dev]"
```

### pytest

| Property | Value |
|---|---|
| Minimum version | 8 |
| Purpose | Automated testing |
| License | MIT |
| Website | https://docs.pytest.org/ |
| Package | https://pypi.org/project/pytest/ |

pytest supports automated tests for
application modules and behaviors.

Examples include:

- Permission-policy tests
- Agent-engine tests
- Provider tests
- Runtime tests
- Regression tests
- Workspace tests

Development dependencies are intended
primarily for contributors and testing
environments.

### setuptools

| Property | Value |
|---|---|
| Minimum version | 77 |
| Purpose | Python package building |
| License | MIT |
| Website | https://setuptools.pypa.io/ |
| Package | https://pypi.org/project/setuptools/ |

WelvoxDive declares setuptools as its
Python build backend.

```toml
[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"
```

It supports package discovery,
installation, metadata, and
resource inclusion.

---

## 7. Desktop packaging tools

Desktop release creation uses additional
build-time software.

These tools are distinct from the
application's mandatory dependencies.

### PyInstaller

| Property | Value |
|---|---|
| Purpose | Desktop application packaging |
| License | GPL-2.0-or-later with special exception |
| Website | https://pyinstaller.org/ |
| Source | https://github.com/pyinstaller/pyinstaller |

PyInstaller packages Python applications
and their supporting runtime components.

WelvoxDive maintains platform-specific
packaging specifications:

```text
packaging/
├── launcher.py
├── windows.spec
└── macos.spec
```

The PyInstaller exception and licenses
of bundled dependencies should be
reviewed when distributing releases.

Packaging a dependency does not
automatically remove its licensing
requirements.

### Inno Setup

| Property | Value |
|---|---|
| Purpose | Windows installer creation |
| License | Inno Setup License |
| Website | https://jrsoftware.org/isinfo.php |
| Source | https://github.com/jrsoftware/issrc |

Inno Setup creates the Windows
desktop installer.

Configuration:

```text
packaging/windows.iss
```

The installer configuration supports
per-user installation, application
shortcuts, and removal.

The final installed behavior depends
on the corresponding release build.

### macOS hdiutil

| Property | Value |
|---|---|
| Utility | hdiutil |
| Purpose | DMG creation |
| Provider | Apple |
| Documentation | https://developer.apple.com/ |

The macOS build process uses
operating-system utilities to create
a distributable disk image.

Configuration script:

```text
packaging/create-dmg.sh
```

### macOS ditto

The `ditto` utility is used during
macOS application-bundle preparation.

It is supplied through the macOS
build environment rather than through
the Python dependency list.

Apple-provided utilities remain
subject to applicable Apple terms.

---

## 8. Website technology

The public website is maintained in:

```text
site/
```

Its primary technologies are:

| Technology | Purpose |
|---|---|
| HTML | Content and structure |
| CSS | Styling and responsive layouts |
| JavaScript | Website interactions |

The website's basic architecture
does not require a frontend framework
or mandatory JavaScript package
manager.

Browser-provided functionality
depends on the user's browser and
operating system.

---

## 9. Website typography

WelvoxDive has used external font
resources for its visual identity.

### Inter

| Property | Value |
|---|---|
| Purpose | Interface and body typography |
| License | SIL Open Font License 1.1 |
| Website | https://rsms.me/inter/ |
| Google Fonts | https://fonts.google.com/specimen/Inter |

Inter is intended for readable
interface typography.

### Instrument Serif

| Property | Value |
|---|---|
| Purpose | Editorial headings |
| License | SIL Open Font License 1.1 |
| Google Fonts | https://fonts.google.com/specimen/Instrument+Serif |

Instrument Serif is intended for
display and editorial typography.

### Font fallback

The website should remain readable
when external fonts are unavailable.

Possible fallback families:

```css
font-family: Arial, sans-serif;
```

```css
font-family: Georgia, serif;
```

Fallback fonts depend on the visitor's
device and operating system.

### External font privacy

When fonts are loaded directly from
external servers, the visitor's browser
may contact those servers.

The external provider may receive
ordinary network-request information.

Possible future improvements include:

- Self-hosted fonts
- Local font assets
- Reduced external requests
- Documented font origins
- Improved offline behavior

The exact resources loaded should be
checked against the deployed website
version.

---

## 10. GitHub Actions

WelvoxDive uses GitHub Actions for
testing, packaging, deployment, and
release automation.

| Property | Value |
|---|---|
| Service | GitHub Actions |
| Purpose | Development automation |
| Website | https://github.com/features/actions |
| Documentation | https://docs.github.com/actions |

Workflow responsibilities may include:

- Repository checkout
- Python setup
- Automated testing
- Website deployment
- Windows packaging
- macOS packaging
- Artifact uploading
- Artifact downloading
- Release publication

Workflow configuration:

```text
.github/workflows/
```

### Common GitHub-maintained actions

| Action | Purpose |
|---|---|
| `actions/checkout` | Repository checkout |
| `actions/setup-python` | Python configuration |
| `actions/upload-artifact` | Artifact storage |
| `actions/download-artifact` | Artifact retrieval |
| `actions/configure-pages` | Pages configuration |
| `actions/upload-pages-artifact` | Website artifact |
| `actions/deploy-pages` | Website deployment |

The exact action versions used are
defined in the repository workflows.

GitHub Actions and external actions
retain their respective licenses.

### Workflow security

Automation dependencies should be:

- Reviewed before introduction
- Granted minimal permissions
- Updated when appropriate
- Protected against secret exposure
- Evaluated for supply-chain risks

Pinning workflow actions to immutable
commit identifiers is a possible
security-hardening measure.

---

## 11. GitHub Pages

| Property | Value |
|---|---|
| Purpose | Static website hosting |
| Provider | GitHub |
| Website | https://pages.github.com/ |
| Documentation | https://docs.github.com/pages |

WelvoxDive's public website:

https://piyush2707.github.io/welvoxdive/

GitHub Pages is an external hosting
service operated by GitHub.

Its availability and operation are
subject to GitHub's applicable terms.

---

## 12. GitHub Releases

GitHub Releases distributes the
published desktop installation assets.

| Asset | Platform |
|---|---|
| Windows EXE | Windows x64 |
| macOS DMG | macOS |

Official releases:

https://github.com/piyush2707/welvoxdive/releases

Initial desktop release:

https://github.com/piyush2707/welvoxdive/releases/tag/v0.0.1

GitHub operates the release-hosting
infrastructure.

The application source, packaged
libraries, release assets, and hosting
service are distinct components.

---

## 13. AI providers

WelvoxDive contains infrastructure
intended for modular AI-provider
connectivity.

Potential integrations may include:

- Local model runtimes
- OpenAI-compatible endpoints
- External language-model APIs
- External vision-model APIs
- User-configured providers

Provider infrastructure does not
automatically establish an active
model connection.

Installing WelvoxDive does not
automatically provide:

- API credentials
- Paid model access
- External subscriptions
- Downloaded local models
- Guaranteed inference capability

### External provider considerations

External AI services may have:

- Separate terms of service
- Separate subscription requirements
- Separate usage charges
- Separate privacy policies
- Separate data-retention policies
- Separate licensing conditions

WelvoxDive's project license does
not grant rights to external models
or commercial services.

### Data transmission

Depending on the configured provider
and execution path, information sent
externally may include:

- User prompts
- Workspace excerpts
- Action descriptions
- Screen-derived observations
- Model requests
- Error information

Users should review the applicable
provider documentation before enabling
external connectivity.

Credentials should never be committed
to the public repository.

---

## 14. Operating-system components

Desktop functionality may interact
with operating-system-provided
software.

### Windows

Potential components include:

- Native graphical infrastructure
- Desktop input infrastructure
- Webview runtime
- Filesystem APIs
- Installer integration
- Process-management APIs

These components remain subject to
their applicable provider licenses.

### macOS

Potential components include:

- Native graphical frameworks
- WebKit-backed rendering
- Accessibility permissions
- Screen-recording permissions
- Microphone permissions
- Disk-image utilities

Apple operating-system components
are subject to Apple's applicable
software terms.

### Linux

Future Linux compatibility may
depend on:

- Distribution-specific packages
- Graphical environment
- Display server
- Webview libraries
- Desktop input mechanisms

Linux support should not be assumed
validated merely because individual
Python dependencies support Linux.

---

## 15. Transitive dependencies

Direct dependencies may install
additional dependencies.

Conceptual example:

```text
WelvoxDive
    │
    ├── pywebview
    │       └── Platform dependencies
    │
    ├── pynput
    │       └── Platform dependencies
    │
    └── Packaging tools
            └── Build dependencies
```

This diagram illustrates dependency
relationships rather than providing
a complete dependency inventory.

Transitive dependencies may have
different licenses from their parent
packages.

A distribution audit should consider:

- Direct dependencies
- Transitive dependencies
- Native libraries
- Bundled Python runtime
- Build-time software
- Included fonts
- Included web resources

This document is a human-readable
overview, not a complete software
bill of materials.

---

## 16. Project branding

WelvoxDive maintains its own project
identity.

Project-created materials may include:

- WelvoxDive branding
- Welvox identity
- Original project artwork
- Original documentation
- Original interface designs
- Original website layouts
- Original project-created assets

The software license should not be
interpreted as permission to
impersonate the project or falsely
claim official affiliation.

Third-party artwork, fonts, libraries,
images, and services retain their
respective rights.

Individual repository assets should
be reviewed before redistribution.

---

## 17. Dependency management policy

WelvoxDive should remain intentional
about introducing new dependencies.

Before adding a dependency, contributors
should evaluate:

1. Whether it is necessary.
2. Whether the standard library is
   sufficient.
3. Whether its license is compatible.
4. Whether it introduces security risks.
5. Whether it is maintained.
6. Whether it supports target platforms.
7. Whether it increases installer size.
8. Whether it introduces privacy risks.
9. Whether its transitive dependencies
   are acceptable.
10. Whether it can be removed easily.

Minimal dependencies can reduce
maintenance and distribution complexity.

---

## 18. Adding a dependency

When introducing a dependency:

1. Update `pyproject.toml` or the
   relevant build configuration.
2. Identify its license.
3. Review transitive dependencies.
4. Explain its purpose.
5. Update this document.
6. Update installation documentation.
7. Add or update relevant tests.
8. Review distribution requirements.
9. Confirm Python compatibility.
10. Evaluate platform compatibility.

Example documentation entry:

```markdown
### ExampleLibrary

- Purpose: Desktop integration
- License: MIT
- Package: https://pypi.org/
- Required by: Desktop runtime
- Optional: Yes
- Platforms: Documented supported platforms
```

Replace the example with verified
information before adding a real
dependency.

---

## 19. Removing a dependency

When removing a dependency:

1. Remove its configuration entry.
2. Remove unused imports.
3. Update affected modules.
4. Update relevant tests.
5. Update installation documentation.
6. Remove its entry from this document.
7. Rebuild affected desktop packages.
8. Verify that remaining functionality
   behaves as expected.

Removing a direct dependency does not
necessarily remove every transitive
dependency from an existing release.

---

## 20. Dependency security

WelvoxDive should periodically review
its dependency environment.

Recommended practices include:

- Updating vulnerable dependencies
- Reviewing release notes
- Reviewing dependency origins
- Avoiding unnecessary packages
- Protecting API credentials
- Restricting workflow permissions
- Reviewing native libraries
- Monitoring dependency advisories
- Testing before release publication

Security improvements should be
validated rather than assumed.

A dependency appearing in this
document does not establish that
every version is vulnerability-free.

---

## 21. License verification

Licenses and dependency metadata
may change over time.

The repository should be checked
against the actual installed and
packaged versions.

Useful commands:

```bash
python -m pip list
```

```bash
python -m pip show pynput
```

```bash
python -m pip show pywebview
```

```bash
python -m pip show pytest
```

These commands inspect the current
Python environment.

They do not provide a complete
inventory of native libraries or
operating-system components.

For redistribution, consult the
original dependency license files
and applicable legal requirements.

---

## 22. Release distribution

The initial WelvoxDive desktop
release provides packaged assets.

### Windows

```text
WelvoxDive-0.0.1-Windows-x64.exe
```

### macOS

```text
WelvoxDive-0.0.1-macOS.dmg
```

Official release:

https://github.com/piyush2707/welvoxdive/releases/tag/v0.0.1

Packaged applications may include
Python, third-party modules, native
components, and application resources.

A source dependency list alone
does not establish the complete
contents of an installer.

---

## 23. Third-party notices

Future release improvements should
consider providing:

- Bundled license copies
- Third-party notices
- Dependency-version inventories
- Release checksums
- Software bills of materials
- Dependency audit reports

These are distribution-improvement
goals rather than claims that every
current release already includes them.

Where redistribution requires
specific notices or license copies,
the release process should include
the applicable materials.

---

## 24. Reporting dependency issues

If a dependency-related problem is
identified, contributors should
document:

- Affected dependency
- Installed version
- Operating system
- Python version
- Relevant error message
- Reproduction steps
- Expected behavior
- Security implications, if known

Repository:

https://github.com/piyush2707/welvoxdive

Security documentation:

[SECURITY.md](../SECURITY.md)

Avoid publicly posting credentials,
private workspace content, or
sensitive information.

---

## 25. Documentation maintenance

This document should be reviewed when:

- Dependencies are added.
- Dependencies are removed.
- Packaging tools change.
- External services change.
- Website resources change.
- Release distribution changes.
- Licensing requirements change.

License labels in this document are
informational summaries.

For authoritative redistribution
requirements, consult the original
software licenses and exact versions
used in the build.

---

## Related documentation

- [Installation](INSTALLATION.md)
- [Architecture](ARCHITECTURE.md)
- [Feature Status](FEATURE_STATUS.md)
- [Permissions](PERMISSIONS.md)
- [Roadmap](ROADMAP.md)
- [License](../LICENSE)

---

WelvoxDive aims to remain lightweight,
transparent, and intentional about
the software on which it depends.
