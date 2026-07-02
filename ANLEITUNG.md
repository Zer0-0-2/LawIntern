# Anwalts-Assistent — Anleitung

**Lokaler KI-Assistent für Schriftsätze. Alle Daten bleiben auf Ihrem Computer.**

---

## Einmalige Einrichtung (ca. 10–15 Minuten)

### Schritt 1: Python installieren
Falls noch nicht vorhanden: **https://www.python.org/downloads/**
- Windows: Installer herunterladen, starten, Haken bei *„Add Python to PATH"* setzen
- Mac: `.pkg`-Datei herunterladen und installieren

### Schritt 2: Ollama installieren
Ollama ist das lokale KI-Programm: **https://ollama.com/download**
- Windows: `.exe` herunterladen und installieren, dann starten
- Mac: `.dmg` herunterladen und in Programme verschieben, dann öffnen

### Schritt 3: Einrichtungsassistenten starten
Ins Programmordner wechseln und ausführen:

```
python einrichten.py
```

Der Assistent führt Sie durch alle weiteren Schritte:
- Installiert benötigte Pakete automatisch
- Lädt das KI-Modell herunter (einmalig ~5 GB)
- Fragt Sie nach einem Passwort
- Legt die Datenbank an

---

## Täglicher Betrieb

**Doppelklick auf `starten.bat` (Windows) oder `starten.sh` (Mac)**

Der Browser öffnet sich automatisch. Passwort eingeben — fertig.

**Zum Beenden:** Fenster schließen oder `Strg+C` im Terminal-Fenster.

> **Hinweis:** Ollama muss gestartet sein, bevor Sie den Assistenten öffnen.
> Auf dem Mac: Ollama-Symbol in der Menüleiste. Auf Windows: Ollama läuft im Hintergrund nach der Installation automatisch.

---

## Schriftsätze importieren

1. Im Browser oben rechts auf **„Dokument importieren"** klicken
2. Fall auswählen (oder neuen Fall anlegen)
3. PDF oder Textdatei hochladen — oder Text direkt einfügen
4. Angaben ausfüllen (Titel, Datum, Typ)
5. **„Schriftsatz importieren"** klicken

**Unterstützte Dateiformate:** `.pdf`, `.txt`, `.md`

---

## Beispiel-Anfragen im Chat

- *„Zeige alle aktiven Fälle"*
- *„Was ist der Sachverhalt in Fall 2024-001?"*
- *„Suche nach Schriftsätzen zum Thema Nachfrist"*
- *„Welche Argumente hat die Gegenseite vorgebracht?"*
- *„Fasse die Klageschrift in Fall 2024-002 zusammen"*
- *„Welche Mietrechtsfälle haben wir?"*

---

## Häufige Fragen

**Der Browser öffnet sich nicht automatisch.**
Öffnen Sie manuell: `http://localhost:5000`

**„Ollama nicht erreichbar"**
Starten Sie Ollama:
- Mac: Ollama-App öffnen (Menüleiste)
- Windows: Ollama aus dem Startmenü starten
- Linux: `ollama serve` im Terminal

**Passwort vergessen?**
Einrichtungsassistent erneut ausführen: `python einrichten.py`

**Wo wird die Datenbank gespeichert?**
Im Ordner `daten/schriftsaetze.db` — bitte regelmäßig sichern!

---

## Datensicherung

Sichern Sie regelmäßig die Datei `daten/schriftsaetze.db`.
Diese Datei enthält alle Ihre Schriftsätze.

**Empfehlung:** Tägliche Sicherung auf einem externen Laufwerk oder einem verschlüsselten Cloud-Dienst Ihrer Wahl.

---

## Sicherheitshinweise

- Die Anwendung läuft **ausschließlich lokal** (`127.0.0.1`)
- **Keine Internetverbindung** wird für den Betrieb benötigt
- Das KI-Modell läuft **vollständig auf Ihrem Computer**
- Kein Schriftsatz-Inhalt verlässt Ihren Computer
- Empfehlung: **Festplattenverschlüsselung** aktivieren (FileVault auf Mac, BitLocker auf Windows)
