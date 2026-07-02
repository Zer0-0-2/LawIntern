"""
Startet den Anwalts-Assistenten und öffnet den Browser automatisch.
Ausführen mit: python starten.py
"""
import sys
import os
import time
import logging
import threading
import webbrowser
from pathlib import Path

# Immer in den Projektordner wechseln — egal von wo das Skript aufgerufen wird
os.chdir(Path(__file__).parent)

EINSTELLUNGEN = Path(__file__).parent / "einstellungen.json"
PORT = 5000
ADRESSE = f"http://127.0.0.1:{PORT}"


def browser_oeffnen():
    time.sleep(2.0)
    webbrowser.open(ADRESSE)


def main():
    if not EINSTELLUNGEN.exists():
        print("\n" + "=" * 58)
        print("  Einrichtung noch nicht abgeschlossen.")
        print("  Bitte zuerst ausführen:")
        print("")
        print("    python einrichten.py")
        print("")
        print("=" * 58 + "\n")
        input("  [Enter drücken zum Beenden …]")
        sys.exit(1)

    print("\n" + "=" * 58)
    print("  ⚖  Anwalts-Assistent wird gestartet …")
    print(f"  Adresse: {ADRESSE}")
    print("  Zum Beenden: Strg+C")
    print("=" * 58 + "\n")

    threading.Thread(target=browser_oeffnen, daemon=True).start()

    logging.getLogger("werkzeug").setLevel(logging.ERROR)

    from database import initialisiere_db
    initialisiere_db()

    from app import app
    app.run(
        host="127.0.0.1",
        port=PORT,
        debug=False,
        use_reloader=False,
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Anwalts-Assistent beendet.\n")
        sys.exit(0)
