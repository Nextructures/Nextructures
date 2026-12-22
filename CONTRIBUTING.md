# Contributing to Nextructures

Thank you for contributing to Nextructures (MIT License)!

## Legal Rules (Strictly Enforced in CI)

1. **Never commit proprietary DLLs or SDK files** (`Tekla*.dll`, `Trimble*.dll`, `Akit*.dll`, SDK XML docs, etc.).
2. **Never commit client/engineer models** (`.db1`, `.db2`, `.dg`, `.uel`, `.ifc` from commercial projects).
3. **Never commit secrets, credentials, `.env` files, or private server IPs.**
4. All C# projects referencing Tekla Open API must set `<Private>False</Private>` so proprietary assemblies are never copied to build output.

## Local Setup (Python 3.12 Recommended)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python scripts/check_oss_compliance.py
pytest
```

## Optional: Building the Live Tekla Bridge Locally

```powershell
$env:TEKLA_BIN = "C:\Program Files\Tekla Structures\2022.0\bin"
dotnet build bridge\TeklaBridge.csproj -c Release
```
