@echo off
rem Windows launcher: runs install.ps1 with a one-time ExecutionPolicy bypass (does not change system settings).
rem Usage: install.cmd [install.sh arguments]
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
