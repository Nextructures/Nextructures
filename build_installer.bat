@echo off
title Nextructures 2026 Build & Package Pipeline
echo ============================================================
echo   Building Nextructures 2026 Production Installer
echo ============================================================
py build_installer.py %*
pause
