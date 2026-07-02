@echo off
title Anwalts-Assistent
cd /d "%~dp0"
echo.
echo  Anwalts-Assistent wird gestartet ...
echo.
python starten.py
if errorlevel 1 (
    echo.
    echo  Fehler beim Starten. Ist Python installiert?
    echo  Herunterladen unter: https://www.python.org/downloads/
    echo.
    pause
)
