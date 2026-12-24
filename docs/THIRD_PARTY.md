# WelvoxDive — Third-Party Software

> Open-source development requires
> transparent dependency and licensing
> information.

This document describes third-party
software associated with WelvoxDive,
including application dependencies,
development tools, packaging tools,
website resources, and external
service considerations.

---

## 1. Project licensing

WelvoxDive declares the following
project license:

**Apache License 2.0**

- [Project license](../LICENSE)
- [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)

Third-party components retain their
respective licenses.

The project license does not replace
the licensing requirements of external
dependencies.

---

## 2. Dependency overview

| Category | Purpose |
|---|---|
| Python standard library | Core infrastructure |
| Desktop dependencies | Desktop interaction |
| Development dependencies | Testing |
| Packaging dependencies | Installer generation |
| Website resources | Typography and presentation |
| External providers | Optional AI connectivity |

Dependency information should remain
aligned with `pyproject.toml` and
the actual build workflows.

---

## 3. Python runtime

WelvoxDive requires:

```text id="j5vq1s"
Python 3.10 or newer
