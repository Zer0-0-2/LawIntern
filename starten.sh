#!/bin/bash
cd "$(dirname "$0")"
echo ""
echo "  Anwalts-Assistent wird gestartet ..."
echo ""
python3 starten.py || python starten.py
