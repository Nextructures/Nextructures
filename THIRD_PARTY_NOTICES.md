# Third-Party Notices & Trademark Disclaimer

Nextructures is released under the **MIT License** (see [LICENSE](LICENSE)).

## Proprietary Software Not Included

- **Trimble® / Tekla® Structures** assemblies (`Tekla.Structures.*.dll`, `Tekla.Common.*.dll`, `Tekla.Technology.*.dll`, `Akit5.dll`, SDK XML files, etc.) are **NOT included** in this repository, source archives, or binary installers.
- "Tekla", "Tekla Structures", and "Trimble" are trademarks of Trimble Inc. Nextructures is an independent, community-driven open-source project and is **not affiliated with, endorsed by, or sponsored by Trimble Inc.**
- Optional C# integration projects in `bridge/` reference Tekla Open API assemblies with `<Private>False</Private>` and require the end user to build locally against their own legally licensed Tekla Structures installation via the `TEKLA_BIN` environment variable or `-p:TeklaBinDir=...`.

## Open-Source Runtime Dependencies

- **PySide6 / Qt** (LGPLv3 / Commercial)
- **IfcOpenShell** (LGPLv3)
- **NumPy** (BSD-3-Clause)
- **packaging** (Apache-2.0 / BSD-2-Clause)
- **PyMySQL** (MIT) — optional self-hosted database driver
- **ezdxf** (MIT)
- **PyOpenGL** (BSD-3-Clause)
- **System.Text.Json** (MIT) — optional C# bridge build dependency
