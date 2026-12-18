@echo off
title Claude kill-switch demo
cd /d "%~dp0"
".venv\Scripts\python.exe" -W ignore "tools\killswitch_demo.py"
