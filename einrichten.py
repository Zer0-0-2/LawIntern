"""
Einrichtungsassistent für den Anwalts-Assistenten.

Führt Sie Schritt für Schritt durch die Ersteinrichtung.
Ausführen mit: python einrichten.py
"""
import sys
import os
import json
import secrets
import subprocess
import time
import getpass
from pathlib import Path

# Rich erst versuchen zu laden — wenn nicht da, installieren wir es
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich.prompt import Prompt, Confirm
    console = Console()
    HAT_RICH = True
except ImportError:
    HAT_RICH = False

EINSTELLUNGEN_DATEI = Path(__file__).parent / "einstellungen.json"
ANFORDERUNGEN_DATEI = Path(__file__).parent / "requirements.txt"

# ── Ausgabe-Hilfsfunktionen ───────────────────────────────────────────────

def drucke(text: str, stil: str = ""):
    if HAT_RICH:
        console.print(text, style=stil)
    else:
        import re
        sauber = re.sub(r"\[/?[a-zA-Z0-9 _#]+\]", "", text)
        print(sauber)

def drucke_panel(titel: str, text: str):
    if HAT_RICH:
        console.print(Panel(text, title=titel, border_style="blue", padding=(0, 2)))
    else:
        print(f"\n{'='*60}")
        print(f"  {titel}")
        print(f"{'='*60}")
        print(text)
        print('='*60)

def ok(text: str):
    drucke(f"  [bold green]✓[/bold green]  {text}")

def fehler(text: str):
    drucke(f"  [bold red]✗[/bold red]  {text}", "red")

def info(text: str):
    drucke(f"  [dim]→[/dim]  {text}")

def frage(eingabetext: str, standard: str = "") -> str:
    if HAT_RICH:
        return Prompt.ask(f"  [bold blue]{eingabetext}[/bold blue]", default=standard)
    else:
        hinweis = f" [{standard}]" if standard else ""
        return input(f"  {eingabetext}{hinweis}: ").strip() or standard

def ja_nein(eingabetext: str, standard: bool = True) -> bool:
    if HAT_RICH:
        return Confirm.ask(f"  [bold blue]{eingabetext}[/bold blue]", default=standard)
    else:
        hinweis = " [J/n]" if standard else " [j/N]"
        antwort = input(f"  {eingabetext}{hinweis}: ").strip().lower()
        if not antwort:
            return standard
        return antwort in ("j", "ja", "y", "yes")

def weiter():
    input("\n  [Enter drücken zum Fortfahren …]")

# ── Schritte ──────────────────────────────────────────────────────────────

def schritt_begruessung():
    drucke("")
    drucke_panel(
        "⚖  Anwalts-Assistent — Einrichtungsassistent",
        "Dieser Assistent führt Sie in wenigen Minuten durch die Einrichtung.\n"
        "Nach Abschluss steht Ihnen ein lokales KI-System zur Verfügung,\n"
        "das Ihre Schriftsätze durchsucht und zusammenfasst.\n\n"
        "[bold]Ihre Daten bleiben zu jeder Zeit auf diesem Computer.[/bold]"
        if HAT_RICH else
        "Dieser Assistent führt Sie in wenigen Minuten durch die Einrichtung.\n"
        "Nach Abschluss steht Ihnen ein lokales KI-System zur Verfügung."
    )
    drucke("")


def schritt_python():
    drucke("[bold]Schritt 1/5 — Python-Version prüfen[/bold]\n")
    version = sys.version_info
    if version < (3, 11):
        fehler(f"Python {version.major}.{version.minor} gefunden — mindestens 3.11 erforderlich.")
        drucke("\n  Bitte Python 3.11+ von https://www.python.org/downloads/ herunterladen.\n")
        sys.exit(1)
    ok(f"Python {version.major}.{version.minor}.{version.micro} gefunden")


def schritt_pakete():
    drucke("\n[bold]Schritt 2/5 — Python-Pakete installieren[/bold]\n")
    info("Installiere benötigte Pakete …")
    ergebnis = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(ANFORDERUNGEN_DATEI), "--quiet"],
        capture_output=True, text=True,
    )
    if ergebnis.returncode != 0:
        fehler("Paket-Installation fehlgeschlagen:")
        drucke(ergebnis.stderr)
        sys.exit(1)
    ok("Alle Pakete installiert")

    # Rich nun laden falls noch nicht da
    global HAT_RICH
    if not HAT_RICH:
        try:
            import importlib
            importlib.import_module("rich")
            HAT_RICH = True
            from rich.console import Console
            globals()["console"] = Console()
        except Exception:
            pass


def schritt_ollama():
    drucke("\n[bold]Schritt 3/5 — Ollama (lokales KI-Modell) einrichten[/bold]\n")

    # Prüfen ob Ollama läuft
    import requests
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        r.raise_for_status()
        ok("Ollama läuft bereits")
    except Exception:
        drucke("  [yellow]⚠[/yellow]  Ollama nicht gefunden oder nicht gestartet.\n")
        drucke("  Ollama ist das lokale KI-Programm — es läuft auf Ihrem Computer")
        drucke("  und sendet keine Daten nach außen.\n")

        betriebssystem = sys.platform
        if betriebssystem == "darwin":
            url = "https://ollama.com/download/mac"
        elif betriebssystem == "win32":
            url = "https://ollama.com/download/windows"
        else:
            url = "https://ollama.com/install.sh"

        drucke(f"\n  Bitte laden Sie Ollama herunter von: [bold blue]{url}[/bold blue]")
        drucke("  Installieren Sie es und starten Sie es.")

        if not ja_nein("Habe ich Ollama gestartet und es ist bereit?", standard=False):
            drucke("\n  Bitte Ollama installieren und erneut ausführen.\n")
            sys.exit(0)

        # Nochmals prüfen
        try:
            requests.get("http://localhost:11434/api/tags", timeout=5).raise_for_status()
            ok("Ollama erfolgreich verbunden")
        except Exception:
            fehler("Ollama immer noch nicht erreichbar. Bitte Ollama starten und erneut versuchen.")
            sys.exit(1)

    # Modell auswählen — nummeriertes Menü
    MODELLE = [
        ("llama3.1:8b",  "Empfehlung — gut & schnell  (~5 GB RAM)"),
        ("llama3.1:70b", "Besser, aber langsamer       (~48 GB RAM)"),
        ("qwen2.5:7b",   "Schnelle Alternative         (~5 GB RAM)"),
    ]

    drucke("\n  Welches KI-Modell soll verwendet werden?\n")
    for i, (name, beschr) in enumerate(MODELLE, 1):
        drucke(f"  [dim][{i}] {name:18s}  {beschr}[/dim]")
    drucke("")

    while True:
        auswahl = input("  Bitte Nummer eingeben [1]: ").strip()
        if auswahl == "" or auswahl == "1":
            modell = MODELLE[0][0]
            break
        if auswahl.isdigit() and 1 <= int(auswahl) <= len(MODELLE):
            modell = MODELLE[int(auswahl) - 1][0]
            break
        # Direkteingabe eines Modellnamens erlauben
        if ":" in auswahl or any(auswahl.startswith(p) for p in ("llama","qwen","mistral","gemma","phi")):
            modell = auswahl
            break
        fehler(f"Bitte eine Zahl zwischen 1 und {len(MODELLE)} eingeben.")

    drucke(f"  → Ausgewählt: [bold]{modell}[/bold]")

    # Modell herunterladen
    import requests as req
    verfuegbare = req.get("http://localhost:11434/api/tags", timeout=5).json()
    modell_namen = [m["name"] for m in verfuegbare.get("models", [])]

    if any(modell in n for n in modell_namen):
        ok(f"Modell {modell} bereits vorhanden")
    else:
        drucke(f"\n  Lade Modell {modell} herunter …")
        drucke("  [dim](Dies kann einige Minuten dauern, je nach Internetgeschwindigkeit)[/dim]\n")

        ergebnis = subprocess.run(
            ["ollama", "pull", modell],
            capture_output=False,
        )
        if ergebnis.returncode != 0:
            fehler(f"Modell konnte nicht geladen werden. Bitte manuell ausführen: ollama pull {modell}")
            sys.exit(1)
        ok(f"Modell {modell} heruntergeladen")

    return modell


def schritt_passwort():
    drucke("\n[bold]Schritt 4/5 — Passwort festlegen[/bold]\n")
    drucke("  Das Passwort schützt den Zugang zur Anwendung im Browser.\n")

    from werkzeug.security import generate_password_hash

    while True:
        pw1 = getpass.getpass("  Neues Passwort: ")
        if len(pw1) < 8:
            fehler("Passwort muss mindestens 8 Zeichen lang sein.")
            continue
        pw2 = getpass.getpass("  Passwort bestätigen: ")
        if pw1 != pw2:
            fehler("Passwörter stimmen nicht überein. Bitte erneut versuchen.")
            continue
        break

    ok("Passwort festgelegt")
    return generate_password_hash(pw1, method="pbkdf2:sha256:600000")


def schritt_datenbank():
    drucke("\n[bold]Schritt 5/5 — Datenbank einrichten[/bold]\n")
    from database import initialisiere_db
    initialisiere_db()
    ok("Datenbank erstellt")

    if ja_nein("Sollen Beispieldaten eingefügt werden? (Zum Ausprobieren empfohlen)", standard=True):
        _beispieldaten_einfuegen()
        ok("Beispieldaten eingefügt")


def _beispieldaten_einfuegen():
    """Fügt realistische Beispieldaten ein."""
    from database import verbinde
    with verbinde() as conn:
        conn.execute("""INSERT OR IGNORE INTO faelle
            (fall_nummer, mandant, gegner, gericht, aktenzeichen, rechtsgebiet, beschreibung)
            VALUES ('2024-001','Schmidt GmbH','Müller AG','LG München I','23 O 1234/24','Vertragsrecht',
            'Kaufpreisrückzahlung nach mangelhafter CNC-Fräsanlage')""")
        conn.execute("""INSERT OR IGNORE INTO faelle
            (fall_nummer, mandant, gegner, gericht, aktenzeichen, rechtsgebiet, beschreibung)
            VALUES ('2024-002','Klaus Weber','Stadtwerke GmbH','AG München','456 C 789/24','Mietrecht',
            'Mietminderung wegen Heizungsausfalls')""")

        fall1 = conn.execute("SELECT id FROM faelle WHERE fall_nummer='2024-001'").fetchone()
        fall2 = conn.execute("SELECT id FROM faelle WHERE fall_nummer='2024-002'").fetchone()

        if fall1:
            conn.execute("""INSERT OR IGNORE INTO schriftsaetze
                (fall_id,titel,datum,typ,autor,inhalt,zusammenfassung) VALUES
                (?,
                'Klageschrift',
                '2024-03-15',
                'Klageschrift',
                'RA Bergmann',
                'Die Klägerin Schmidt GmbH begehrt Rückzahlung des Kaufpreises von 250.000 EUR nach Rücktritt vom Kaufvertrag vom 10.01.2024 über eine CNC-Fräsanlage Typ X-5000. Die Anlage wurde am 20.01.2024 geliefert, wies aber erhebliche Mängel auf: Die vereinbarte Präzision (±0,01 mm) wurde um das Vierfache überschritten. Nach zwei erfolglosen Nachbesserungsversuchen (01.02. und 10.02.2024) erklärte die Klägerin am 16.02.2024 den Rücktritt gemäß §§ 440, 323 BGB.',
                'Klage auf KP-Rückzahlung 250.000 EUR. Rücktritt nach 2 gescheiterten Nachbesserungen. §§ 440, 323 BGB.')
            """, (fall1["id"],))

        if fall2:
            conn.execute("""INSERT OR IGNORE INTO schriftsaetze
                (fall_id,titel,datum,typ,autor,inhalt,zusammenfassung) VALUES
                (?,
                'Anwaltsschreiben Mietminderung',
                '2024-02-01',
                'Anwaltsschreiben',
                'RA Bergmann',
                'Mein Mandant Klaus Weber mietet die Wohnung Musterstraße 12 für 1.200 EUR/Monat. Vom 15.12.2023 bis 05.01.2024 fiel die Heizungsanlage aus (22 Tage, Temperaturen bis -5°C). Wir machen geltend: 1. Mietminderung 40% für 22 Tage = 352 EUR gemäß § 536 BGB. 2. Erstattung Heizlüfter 89 EUR.',
                'Mietminderung 40% für 22 Tage Heizungsausfall. Erstattung Heizlüfter 89 EUR.')
            """, (fall2["id"],))

        conn.commit()


def schritt_fertig(modell: str):
    drucke("")
    drucke_panel(
        "✓  Einrichtung abgeschlossen!",
        f"Das System ist bereit.\n\n"
        f"[bold]So starten Sie die Anwendung:[/bold]\n\n"
        f"  Doppelklick auf: [bold blue]starten.bat[/bold blue] (Windows)\n"
        f"                   [bold blue]starten.sh[/bold blue] (Mac/Linux)\n\n"
        f"  Oder im Terminal: [bold blue]python starten.py[/bold blue]\n\n"
        f"Danach öffnet sich Ihr Browser automatisch.\n"
        f"Verwendetes Modell: {modell}"
        if HAT_RICH else
        f"Das System ist bereit.\n"
        f"Starten mit: python starten.py\n"
        f"Verwendetes Modell: {modell}"
    )


def einstellungen_speichern(passwort_hash: str, modell: str):
    daten = {
        "passwort_hash": passwort_hash,
        "geheimer_schluessel": secrets.token_hex(32),
        "ollama_modell": modell,
        "ollama_url": "http://localhost:11434",
        "sitzung_stunden": 8,
    }
    with open(EINSTELLUNGEN_DATEI, "w", encoding="utf-8") as f:
        json.dump(daten, f, indent=2, ensure_ascii=False)
    # Dateirechte einschränken (nur Eigentümer darf lesen)
    try:
        EINSTELLUNGEN_DATEI.chmod(0o600)
    except Exception:
        pass


# ── Hauptprogramm ─────────────────────────────────────────────────────────

def main():
    # Schon eingerichtet?
    if EINSTELLUNGEN_DATEI.exists():
        drucke("")
        drucke("[yellow]Das System wurde bereits eingerichtet.[/yellow]")
        if not ja_nein("Erneut einrichten (überschreibt bisherige Einstellungen)?", standard=False):
            drucke("\n  Zum Starten: python starten.py\n")
            sys.exit(0)

    schritt_begruessung()
    schritt_python()
    schritt_pakete()

    # Rich nach der Installation neu laden
    try:
        from rich.console import Console as RC
        from rich.panel import Panel as RP
        from rich.prompt import Prompt as RPr, Confirm as RC2
        import builtins
        globals()["console"] = RC()
        globals()["HAT_RICH"] = True
    except Exception:
        pass

    modell = schritt_ollama()
    passwort_hash = schritt_passwort()
    einstellungen_speichern(passwort_hash, modell)
    schritt_datenbank()
    schritt_fertig(modell)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Abgebrochen.\n")
        sys.exit(0)
