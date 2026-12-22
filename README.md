# Nextructures 2027 V7.0

**Free & Open-Source 3D Structural Steel & Concrete Detailing BIM Platform (MIT License)**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/Nextructures/Nextructures?label=Download%20Latest&color=0284c7)](https://github.com/Nextructures/Nextructures/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-0078d4.svg)](https://github.com/Nextructures/Nextructures/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.10%20–%203.15-3776ab.svg)](pyproject.toml)

Built with **Python, PySide6, OpenGL, IfcOpenShell, and optional C# .NET Open API tooling** across **320+ iterative engineering phases** — designed for structural steel detailers, fabrication shops, BIM engineers, and developers building modern open-standard CAD/BIM workflows.

> **Independent Open-Source Project:** Nextructures is a free, MIT-licensed engineering platform created by **Khalid Ragab** — zero login required, zero license keys, zero telemetry, and zero bundled proprietary DLLs.

---

## Download Latest Windows Release (Always Up-to-Date)

Only the **latest verified release** is kept published so you never download an outdated build. Click below for a direct 1-click download — no Python, login, or license key required:

| Package | Description | Direct Download |
| :--- | :--- | :--- |
| **Windows Installer (`.exe`)** | One-click Inno Setup installer (`Nextructures_2027_V7.0_Setup.exe`) — recommended | [Download `.exe` (Latest)](https://github.com/Nextructures/Nextructures/releases/latest/download/Nextructures_2027_V7.0_Setup.exe) |
| **Portable Archive (`.zip`)** | Standalone folder (`Nextructures_2027_V7.0_Setup.zip`) — extract & run `Nextructures.exe` | [Download `.zip` (Latest)](https://github.com/Nextructures/Nextructures/releases/latest/download/Nextructures_2027_V7.0_Setup.zip) |
| **SHA-256 Checksums** | Verify download integrity (`SHA256SUMS.txt`) | [Download Checksums](https://github.com/Nextructures/Nextructures/releases/latest/download/SHA256SUMS.txt) |
| **Release Notes & Source Code** | Latest changelog + full MIT source archives | [Latest Release Page](https://github.com/Nextructures/Nextructures/releases/latest) |

> *Why Releases instead of committing `.exe` / `.zip` inside git?* GitHub Releases gives fast CDN downloads, keeps `git clone` small and clean, supports automatic in-app SHA-256 update checks, and avoids GitHub's 100 MB file-size limit.

---

## Screenshots

### 3D Structural Steel Modeling Workspace
*Ribbon UI (`STEEL`, `CONCRETE`, `EDIT`, `MANAGE`, `DRAWINGS`, `REPORTS`, `EXPORT`, `REBAR`, `VIEW`, `ANALYSIS`, `DESIGN`), interactive OpenGL 3D viewport, parametric steel frame, 3D grid & elevation levels, snap bar, and collapsible side pane.*

![Nextructures 2027 V7.0 3D Structural Modeling Workspace](docs/screenshots/workspace_3d.png)

### Home Hub — Zero Login, Local-First OpenBIM Studio
*Opens directly into your local workstation projects with one-click IFC4 / `.nxtpkg` / `.nc1` / DXF / OBJ-STL ingestion — no account or license activation required.*

![Nextructures 2027 V7.0 Home Hub](docs/screenshots/home_hub.png)

---

## Why Nextructures 2027 V7.0?

Commercial structural steel detailing suites cost thousands per seat per year and lock project data inside proprietary silos. **Nextructures 2027 V7.0** explores how far an open-source, scriptable, Python-first structural BIM engine can go:

- **300+ Core Engineering Modules** — structural members, parametric steel connections, boolean cuts, concrete rebar, clash detection, erection phasing, and structural analysis utilities.
- **300+ Desktop UI Panels & Dialogs** — PySide6 workspace, interactive 3D OpenGL viewport, familiar detailing shortcuts, contextual property panels, drawing list manager (`Ctrl+L`), and 2D shop drawing editor.
- **Shop Fabrication Ready** — German **DSTV `.nc1`** CNC generator & parser (`ST`, `BO`, `AK`, `IK`, `KA`, `SI`, `EN`), DXF plate export, Bar Bending Schedules (BBS), HTML/CSV Bills of Materials (BOM), KISS/CIS2/BVBS exporters.
- **Lossless Open Interchange (`.nxtpkg` v1.0)** — transparent, SHA-256-verified ZIP+JSON structural package carrying parts, contours, offsets, booleans, bolt arrays, welds, rebar, grids, phases, assemblies, and UDAs.
- **Zero-Plugin Streaming C# Macro Export** — generates a verified, compiling `Akit.UserScript.Script.Run(IScript)` macro paired with a UTF-8 streaming payload (`.nxtv1`) capable of reconstructing large steel models natively inside a licensed desktop CAD host without compiler limits or third-party DLLs.
- **Local-First & Zero Telemetry** — runs 100% offline on SQLite with zero forced cloud accounts, zero license kill switches, zero hardcoded secrets, and zero bundled proprietary DLLs (enforced in CI by `scripts/check_oss_compliance.py`).

---

## Core Capabilities

| Subsystem | Capabilities |
| :--- | :--- |
| **3D Structural Modeling** | Columns, Beams, PolyBeams, Contour Plates, Curved/Spiral Members, Grids, Phases, UDAs, AISC & Eurocode Profile Catalogs (W, HEA, HEB, IPE, RHS, CHS, Angles) |
| **Steel Connections** | Parametric Baseplates, Moment Endplates, Shear Tabs, Clip Angles, Gussets, Stiffeners, Splices, Ladders, Stairs, Handrails, and custom component parsers |
| **Numbering & Clash Checking** | Deterministic SHA-256 geometric hashing for Part & Assembly position marks; spatial-grid 3D clash detection (hard, soft, duplicate clashes) |
| **2D Shop Drawings** | Interactive `QGraphicsView` drawing canvas, multi-view layout engine, associative dimensions, title blocks, drawing list manager (`Ctrl+L`), PDF/DXF export |
| **CNC & Fabrication Export** | DSTV `.nc1` CNC exporter/parser, DXF plate export, plate nesting, KISS, CIS/2, PXML, EliPlan, MIS/ERP, HTML/CSV BOM |
| **Concrete & Rebar** | Rebar sets, meshes, couplers, hooks, lap splices, Bar Bending Schedules (BBS), BVBS export, pour & cast-unit utilities |
| **Open BIM Interoperability** | Multi-IFC folder merge with GUID deduplication (`IFC2x3`/`IFC4`/`IFC4x3` via `IfcOpenShell`), `.nxtpkg` v1.0, real OBJ/STL mesh import, real DXF import via `ezdxf` |
| **Optional Live C# Bridge** | Source-only `bridge/TeklaBridge.csproj` (`<Private>False</Private>`) for users compiling locally against their own legally licensed SDK |

---

## Honest Compatibility & Roadmap

Transparency matters to real steel detailers and engineering teams. Here is the exact current status:

| Feature | Status | Notes |
| :--- | :--- | :--- |
| **IFC4 / Multi-IFC Import & Export** | Working | Merges multiple IFCs with GUID deduplication; swept profiles via `IfcOpenShell` |
| **`.nxtpkg` v1.0 Lossless Package** | Working | Open ZIP+JSON schema with SHA-256 manifest & structural validation |
| **Zero-Plugin Streaming C# Macro (`.cs` + `.nxtv1`)** | Working (compile-verified) | Verified against `Akit.UserScript` entry point; handles large models without CLR size limits |
| **DSTV `.nc1` CNC Export & Parse** | Working | Standard `ST`/`BO`/`AK`/`IK`/`KA`/`SI`/`EN` blocks |
| **OBJ / STL / DXF Reference Import** | Working | Real geometry parsing only — zero fabricated placeholder members |
| **Live C# Open API Bridge** | Optional (build locally) | Zero proprietary DLLs redistributed; compile with your own `TEKLA_BIN` |
| **Proprietary Binary `.db1` Native R/W** | Not Implemented | Proprietary binary databases are opaque/undocumented; use IFC4, `.nxtpkg`, or the C# macro/bridge |
| **Companion Open-Source `.tsep` Connector** | Planned (Roadmap) | Full GUID round-trip updates + automated model validator/repair inside host CAD |
| **STEP / IGES / SKP / DGN Direct Import** | Planned (Roadmap) | Requires optional OCCT backend; currently returns honest warning (export IFC4/OBJ/DXF) |

---

## Run From Source

```powershell
git clone https://github.com/Nextructures/Nextructures.git
cd Nextructures

py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# Launch Desktop Hub & 3D Workspace (or double-click NexTructures.bat)
py NexTructures.py

# Or launch CLI tools
py openbim_cli.py --help
py openbim_cli.py 3d
py openbim_cli.py canvas
py openbim_cli.py drawing-manager

# Run Open-Source Compliance & Secret Gate
py scripts/check_oss_compliance.py
```

### Optional: Build the Live C# Open API Bridge Locally

Proprietary SDK DLLs are **never** bundled in this repository or its installers. If you have a legally licensed SDK installed locally:

```powershell
$env:TEKLA_BIN = "C:\Program Files\Tekla Structures\2022.0\bin"
dotnet build bridge\TeklaBridge.csproj -c Release
```

### Build Windows Installer Locally (PyInstaller + Inno Setup 6)

```powershell
py build_installer.py
```

GitHub Actions (`.github/workflows/release.yml`) automatically runs the OSS compliance scan, builds `Nextructures_2027_V7.0_Setup.exe` and `Nextructures_2027_V7.0_Setup.zip`, generates `SHA256SUMS.txt` + `latest.json`, and publishes a GitHub Release when a `v*.*.*` tag is pushed.

---

## Developer Credits & Contact — Looking to Collaborate!

**Nextructures 2027 V7.0** is architected and developed by **Khalid Ragab** — Structural Engineer, Steel Detailer, and Software Developer.

I am open to collaborating with **engineering firms, steel fabricators, BIM software companies, contributors, and sponsors** interested in:
- Custom structural steel automation & fabrication plugins
- Open BIM / IFC4 / CNC (`.nc1`) interoperability pipelines
- Commercial support, custom tooling, or full-time/contract engineering roles

- **Developer:** Khalid Ragab
- **Email:** [khalidragab0101@gmail.com](mailto:khalidragab0101@gmail.com)
- **Bug Reports & Feature Requests:** Open a [GitHub Issue](../../issues) or Discussion
- **Security Disclosures:** See [SECURITY.md](SECURITY.md)

*(Phone/WhatsApp details are intentionally kept off public git history to prevent automated scraping — email or message me for direct contact.)*

---

## Contributing & License

- Contributions are warmly welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) first.
- All code is released under the **MIT License** — see [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- Zero proprietary DLLs, client models, or secrets are permitted in pull requests (enforced automatically in CI).

---

*Keywords: open-source structural steel detailing software, 3D steel BIM modeling, Python CAD engine, PySide6 3D viewport, DSTV NC1 CNC export, IFC4 IFC4x3 structural engineering, shop drawing automation, parametric steel connections, concrete rebar BBS, clash detection, assembly numbering, OpenBIM.*
