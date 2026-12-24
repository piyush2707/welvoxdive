<div align="center">

# WELVOXDIVE

### Your AI. Your desktop. Your control.


<p align="center">
  <img
    src="assets/images/website.jpg"
    alt="Welvoxdive Website Preview"
    width="100%"
  />
</p>

An open-source desktop companion that brings AI closer to your everyday computing.

![Version](https://img.shields.io/badge/version-0.0.1-78866B?style=for-the-badge)
![Platform](https://img.shields.io/badge/Windows%20%7C%20macOS-78866B?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.10%2B-78866B?style=for-the-badge)
![License](https://img.shields.io/badge/Apache-2.0-78866B?style=for-the-badge)
![Status](https://img.shields.io/badge/early%20development-D9A441?style=for-the-badge)

[**Download**](https://github.com/piyush2707/welvoxdive/releases/latest) &nbsp;•&nbsp;
[**Website**](https://piyush2707.github.io/welvoxdive/) &nbsp;•&nbsp;
[**Docs**](docs/README.md) &nbsp;•&nbsp;
[**Report an issue**](https://github.com/piyush2707/welvoxdive/issues)

</div>

<br>

## About

Most AI lives in a browser tab. WelvoxDive explores what happens when it lives on your desktop, with clear permissions and a modular foundation you can build on.

> [!NOTE]
> Version `0.0.1` is an early foundation release. It is not a fully autonomous desktop agent and is not production-ready.

<br>

## Principles

| | |
| :--- | :--- |
| 🖥️ **Desktop first** | Designed around your own computer |
| 🔐 **User control** | You understand and control sensitive capabilities |
| 🧩 **Modular** | Features can evolve independently |
| 🔎 **Transparent** | Built features and planned features are kept separate |
| 🌱 **Open** | Code, docs and releases are public |

<br>

## Status

| Area | State |
| :--- | :--- |
| Windows and macOS releases | ✅ Available |
| Website and documentation | ✅ Available |
| Modular architecture | 🟡 Foundation |
| Skills and extensions | 🟡 Early foundation |
| Advanced desktop automation | ⚪ Planned |
| Broad AI provider support | ⚪ Not guaranteed |

Details are in [Feature Status](docs/FEATURE_STATUS.md).

<br>

## Download

| Platform | File |
| :--- | :--- |
| **Windows** (x64) | `WelvoxDive-0.0.1-Windows-x64.exe` |
| **macOS** | `WelvoxDive-0.0.1-macOS.dmg` |

**[Get the latest release →](https://github.com/piyush2707/welvoxdive/releases/latest)**

There is no official Linux build yet.

### Install

1. Download the file for your system from [Releases](https://github.com/piyush2707/welvoxdive/releases/latest).
2. Open it and follow the instructions.
3. Launch WelvoxDive and review any permission requests.

<details>
<summary><b>Seeing a security warning?</b></summary>

<br>

Windows SmartScreen or macOS Gatekeeper may warn you about unsigned or unfamiliar apps. Continue only if you downloaded the file from the official releases page and trust it. See the [installation guide](docs/INSTALLATION.md).

</details>

<br>

## How it works

```mermaid
flowchart TD
    U([You]) --> I[Interface]
    I --> C[Application core]
    C --> P[Permission layer]
    C --> K[Capability layer]
    K --> S[Skills]
    K --> G[Plugins]
    K --> T[Utilities]
```

This shows the intended design. Not every part is fully working in `0.0.1`.

**Skills** describe behaviour and workflows. **Plugins** add executable features.

<br>

## Privacy

WelvoxDive may eventually touch files, the clipboard, your screen, input, the network and other apps. The goal is to ask only for what is needed and explain why.

> [!IMPORTANT]
> Desktop-first does not mean offline-only. Requests to an AI provider may leave your device. Don't test experimental features with sensitive data.

Read more in [Permissions](docs/PERMISSIONS.md).

<br>

## For developers

```bash
git clone https://github.com/piyush2707/welvoxdive.git
cd welvoxdive
python -m venv .venv
```

Activate the environment:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Check the repository's dependency files before installing packages. If tests are set up in your environment, run:

```bash
python -m pytest
```

<br>

## Roadmap

| Phase | Focus |
| :--- | :--- |
| **1. Foundation** | Repository, desktop base, docs, website, first releases |
| **2. Stability** | Reliable installs, testing, error handling |
| **3. Capabilities** | Structured skills, integrations, desktop workflows |
| **4. Ecosystem** | Community extensions and more platforms |

These are directions, not delivery dates. See the [full roadmap](docs/ROADMAP.md).

<br>

## Documentation

| Guide | What's inside |
| :--- | :--- |
| [Architecture](docs/ARCHITECTURE.md) | Design and responsibilities |
| [Feature Status](docs/FEATURE_STATUS.md) | What works today |
| [Installation](docs/INSTALLATION.md) | Setup for each platform |
| [Permissions](docs/PERMISSIONS.md) | Sensitive capabilities |
| [Building Skills](docs/extensions/BUILDING_SKILLS.md) | Create a skill |
| [Building Plugins](docs/extensions/BUILDING_PLUGINS.md) | Create a plugin |
| [Third-Party Components](docs/THIRD_PARTY.md) | Dependencies and licences |

<br>

## Contributing

Bug fixes, docs, testing and ideas are all welcome. Fork the repo, create a focused branch and open a pull request.

When [reporting a bug](https://github.com/piyush2707/welvoxdive/issues), include your version, operating system, steps to reproduce, and what you expected. Never post passwords, API keys or personal data.

For security problems, please don't publish exploit details in a public issue. Use GitHub's private vulnerability reporting if it is enabled.

<br>

## License

Released under the [Apache License 2.0](LICENSE). Third-party components may have their own terms. The software is provided as is, so review it before installing and keep backups.

<br>

<div align="center">

---

**WELVOXDIVE**

*Your AI. Your desktop. Your control.*

Made with curiosity by Piyush 

</div>
