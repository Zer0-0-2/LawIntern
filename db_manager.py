"""
Verwaltung verbundener Datenbanken.

Neben der Hauptdatenbank können beliebig viele externe SQLite-Datenbanken
verknüpft werden. Der Agent kann alle gleichzeitig durchsuchen.

Datenstruktur in einstellungen.json:
  "verbundene_datenbanken": [
    {"id": 1, "name": "Archiv 2022", "pfad": "/Pfad/zur/archiv.db", "verbunden_am": "..."},
    ...
  ]

ID-Schema für den Agenten:
  Haupt-DB    → datenbank_id = 0
  Externe DBs → datenbank_id = 1, 2, 3, …
"""
import json
import sqlite3
import datetime
from pathlib import Path
from typing import Optional

EINSTELLUNGEN_DATEI = Path(__file__).parent / "einstellungen.json"


# ---------------------------------------------------------------------------
# Einstellungen lesen / schreiben
# ---------------------------------------------------------------------------

def _lade() -> dict:
    if not EINSTELLUNGEN_DATEI.exists():
        return {}
    with open(EINSTELLUNGEN_DATEI, encoding="utf-8") as f:
        return json.load(f)


def _speichere(daten: dict) -> None:
    with open(EINSTELLUNGEN_DATEI, "w", encoding="utf-8") as f:
        json.dump(daten, f, indent=2, ensure_ascii=False)
    try:
        EINSTELLUNGEN_DATEI.chmod(0o600)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Datenbank-Liste
# ---------------------------------------------------------------------------

def hole_alle_datenbanken() -> list[dict]:
    """
    Gibt alle Datenbanken zurück: [0] = Haupt-DB, [1..n] = externe DBs.
    Jeder Eintrag hat: id, name, pfad, ist_haupt, erreichbar
    """
    from config import config

    dbs = [
        {
            "id": 0,
            "name": "Hauptdatenbank",
            "pfad": str(config.DB_PFAD.resolve()),
            "ist_haupt": True,
            "verbunden_am": None,
            "erreichbar": config.DB_PFAD.exists(),
        }
    ]

    einstellungen = _lade()
    for eintrag in einstellungen.get("verbundene_datenbanken", []):
        pfad = Path(eintrag["pfad"])
        dbs.append({
            "id": eintrag["id"],
            "name": eintrag["name"],
            "pfad": str(pfad.resolve()),
            "ist_haupt": False,
            "verbunden_am": eintrag.get("verbunden_am"),
            "erreichbar": pfad.exists(),
        })

    return dbs


def hole_db_info(db_id: int) -> Optional[dict]:
    """Gibt Infos zu einer einzelnen DB zurück, oder None wenn nicht gefunden."""
    for db in hole_alle_datenbanken():
        if db["id"] == db_id:
            return db
    return None


# ---------------------------------------------------------------------------
# Verbindung herstellen
# ---------------------------------------------------------------------------

def verbinde_zu(db_id: int) -> sqlite3.Connection:
    """Öffnet eine SQLite-Verbindung zur angegebenen Datenbank."""
    info = hole_db_info(db_id)
    if info is None:
        raise ValueError(f"Datenbank-ID {db_id} nicht gefunden.")
    pfad = Path(info["pfad"])
    if not pfad.exists():
        raise FileNotFoundError(f"Datenbankdatei nicht gefunden: {pfad}")
    conn = sqlite3.connect(pfad)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------------------
# Schema-Prüfung
# ---------------------------------------------------------------------------

BENOETIGTE_TABELLEN = {"faelle", "schriftsaetze"}


def pruefe_schema(pfad: Path) -> tuple[bool, str]:
    """
    Prüft ob eine Datenbankdatei das kompatible Schema hat.
    Gibt (ok: bool, meldung: str) zurück.
    """
    if not pfad.exists():
        return False, "Datei nicht gefunden."
    if pfad.stat().st_size == 0:
        return False, "Datei ist leer."

    try:
        conn = sqlite3.connect(pfad)
        tabellen = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        conn.close()
    except Exception as e:
        return False, f"Datei konnte nicht gelesen werden: {e}"

    fehlende = BENOETIGTE_TABELLEN - tabellen
    if fehlende:
        return False, (
            f"Inkompatibles Schema. Fehlende Tabellen: {', '.join(fehlende)}. "
            "Die Datei ist möglicherweise keine Anwalts-Assistent-Datenbank."
        )

    return True, "OK"


def hole_db_statistik(pfad: Path) -> dict:
    """Liest Anzahl Fälle und Schriftsätze aus einer DB."""
    try:
        conn = sqlite3.connect(pfad)
        n_faelle = conn.execute("SELECT COUNT(*) FROM faelle").fetchone()[0]
        n_ss = conn.execute("SELECT COUNT(*) FROM schriftsaetze").fetchone()[0]
        conn.close()
        return {"faelle": n_faelle, "schriftsaetze": n_ss, "fehler": None}
    except Exception as e:
        return {"faelle": 0, "schriftsaetze": 0, "fehler": str(e)}


# ---------------------------------------------------------------------------
# Datenbank verknüpfen / trennen
# ---------------------------------------------------------------------------

def _naechste_id(einstellungen: dict) -> int:
    bestehende = einstellungen.get("verbundene_datenbanken", [])
    if not bestehende:
        return 1
    return max(e["id"] for e in bestehende) + 1


def verknuepfe_datenbank(pfad_str: str, name: str) -> tuple[bool, str]:
    """
    Verknüpft eine externe Datenbank.
    Gibt (erfolg: bool, meldung: str) zurück.
    """
    pfad = Path(pfad_str).expanduser().resolve()

    ok, meldung = pruefe_schema(pfad)
    if not ok:
        return False, meldung

    einstellungen = _lade()
    bestehende = einstellungen.get("verbundene_datenbanken", [])

    # Doppelte Verknüpfung verhindern
    for eintrag in bestehende:
        if Path(eintrag["pfad"]).resolve() == pfad:
            return False, f"Diese Datenbank ist bereits verknüpft (»{eintrag['name']}«)."

    # Hauptdatenbank nicht als externe DB zulassen
    from config import config
    if pfad == config.DB_PFAD.resolve():
        return False, "Die Hauptdatenbank kann nicht als externe Datenbank verknüpft werden."

    neuer_eintrag = {
        "id": _naechste_id(einstellungen),
        "name": name.strip() or pfad.stem,
        "pfad": str(pfad),
        "verbunden_am": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    bestehende.append(neuer_eintrag)
    einstellungen["verbundene_datenbanken"] = bestehende
    _speichere(einstellungen)

    statistik = hole_db_statistik(pfad)
    return True, (
        f"Datenbank »{neuer_eintrag['name']}« erfolgreich verknüpft "
        f"({statistik['faelle']} Fälle, {statistik['schriftsaetze']} Schriftsätze)."
    )


def trenne_datenbank(db_id: int) -> tuple[bool, str]:
    """Entfernt eine externe Datenbank aus der Verknüpfungsliste."""
    if db_id == 0:
        return False, "Die Hauptdatenbank kann nicht getrennt werden."

    einstellungen = _lade()
    bestehende = einstellungen.get("verbundene_datenbanken", [])
    gefunden = [e for e in bestehende if e["id"] == db_id]

    if not gefunden:
        return False, f"Datenbank-ID {db_id} nicht gefunden."

    name = gefunden[0]["name"]
    einstellungen["verbundene_datenbanken"] = [
        e for e in bestehende if e["id"] != db_id
    ]
    _speichere(einstellungen)
    return True, f"Datenbank »{name}« getrennt. Die Datei wurde nicht verändert."


# ---------------------------------------------------------------------------
# Datenbank importieren (Kopieren der Inhalte in Haupt-DB)
# ---------------------------------------------------------------------------

def importiere_in_hauptdb(quell_pfad: Path) -> tuple[bool, str]:
    """
    Kopiert alle Fälle und Schriftsätze aus einer externen DB in die Haupt-DB.
    Fallnummern-Konflikte werden durch Anhängen von '_imp' aufgelöst.
    Die Quelldatei wird nicht verändert.
    """
    ok, meldung = pruefe_schema(quell_pfad)
    if not ok:
        return False, meldung

    from database import verbinde as verbinde_haupt

    try:
        quelle = sqlite3.connect(quell_pfad)
        quelle.row_factory = sqlite3.Row

        quell_faelle = quelle.execute("SELECT * FROM faelle").fetchall()
        quell_ss = quelle.execute("SELECT * FROM schriftsaetze").fetchall()
        quelle.close()
    except Exception as e:
        return False, f"Quelldatenbank konnte nicht gelesen werden: {e}"

    importierte_faelle = 0
    importierte_ss = 0

    with verbinde_haupt() as ziel:
        for fall in quell_faelle:
            fall_nr = fall["fall_nummer"]

            # Konflikt auflösen
            exists = ziel.execute(
                "SELECT id FROM faelle WHERE fall_nummer = ?", (fall_nr,)
            ).fetchone()
            if exists:
                fall_nr = fall_nr + "_imp"
                # Nochmal prüfen
                if ziel.execute(
                    "SELECT id FROM faelle WHERE fall_nummer = ?", (fall_nr,)
                ).fetchone():
                    continue  # Bereits importiert

            cur = ziel.execute(
                """INSERT INTO faelle
                   (fall_nummer, mandant, gegner, gericht, aktenzeichen,
                    rechtsgebiet, status, beschreibung)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (
                    fall_nr,
                    fall["mandant"],
                    fall["gegner"],
                    fall["gericht"],
                    fall["aktenzeichen"],
                    fall["rechtsgebiet"],
                    fall["status"] or "aktiv",
                    fall["beschreibung"],
                ),
            )
            neue_fall_id = cur.lastrowid
            alte_fall_id = fall["id"]
            importierte_faelle += 1

            # Schriftsätze dieses Falls übertragen
            for ss in quell_ss:
                if ss["fall_id"] != alte_fall_id:
                    continue
                ziel.execute(
                    """INSERT INTO schriftsaetze
                       (fall_id, titel, datum, typ, autor, inhalt, zusammenfassung)
                       VALUES (?,?,?,?,?,?,?)""",
                    (
                        neue_fall_id,
                        ss["titel"],
                        ss["datum"],
                        ss["typ"],
                        ss["autor"],
                        ss["inhalt"],
                        ss["zusammenfassung"],
                    ),
                )
                importierte_ss += 1

        ziel.commit()

    return True, (
        f"Import abgeschlossen: {importierte_faelle} Fälle und "
        f"{importierte_ss} Schriftsätze in die Hauptdatenbank übertragen."
    )
