"""
Datenbankwerkzeuge für den KI-Agenten.

Alle Such- und Ladefunktionen unterstützen mehrere Datenbanken.
datenbank_id=None → alle verbundenen DBs durchsuchen
datenbank_id=0    → nur Hauptdatenbank
datenbank_id=1..n → nur die jeweilige externe Datenbank
"""
import re
from typing import Optional
from db_manager import (
    hole_alle_datenbanken,
    verbinde_zu,
    hole_db_statistik,
)
from config import config


# ---------------------------------------------------------------------------
# Suchhelfer
# ---------------------------------------------------------------------------

def _fts_ausdruck(suchbegriff: str) -> str:
    """
    Wandelt einen Suchbegriff in einen breiten FTS5-Ausdruck um.
    Mehrere Wörter werden mit OR verbunden, längere Wörter erhalten
    Präfix-Wildcard für Treffererweiterung.
    "Klaus Weber Mietrecht" → "Klaus* OR Weber* OR Mietrecht*"
    """
    bereinigt = re.sub(r'["\(\)\^\*\:\~]', ' ', suchbegriff).strip()
    woerter = [w for w in bereinigt.split() if len(w) >= 2]
    if not woerter:
        return suchbegriff
    terme = [f"{w}*" if len(w) >= 4 else w for w in woerter]
    return " OR ".join(terme)


def _woerter_aus(suchbegriff: str) -> list[str]:
    """Extrahiert sinnvolle Einzelwörter (≥ 3 Zeichen) aus einem Suchbegriff."""
    return [w for w in re.sub(r'[^\w\s]', ' ', suchbegriff).split() if len(w) >= 3]


# ---------------------------------------------------------------------------
# Interne DB-Abfragen
# ---------------------------------------------------------------------------

def _suche_in_db(
    db_id: int,
    db_name: str,
    fts_ausdruck: str,
    fall_nummer: Optional[str],
    typ: Optional[str],
    datum_von: Optional[str],
    datum_bis: Optional[str],
    limit: int,
) -> list[dict]:
    """FTS5-Suche in einer einzelnen Datenbank."""
    try:
        conn = verbinde_zu(db_id)
    except Exception:
        return []

    bedingungen = ["schriftsaetze_fts MATCH ?", "f.status = 'aktiv'"]
    params: list = [fts_ausdruck]

    if fall_nummer:
        bedingungen.append("f.fall_nummer = ?")
        params.append(fall_nummer)
    if typ:
        bedingungen.append("LOWER(s.typ) LIKE LOWER(?)")
        params.append(f"%{typ}%")
    if datum_von:
        bedingungen.append("s.datum >= ?")
        params.append(datum_von)
    if datum_bis:
        bedingungen.append("s.datum <= ?")
        params.append(datum_bis)
    params.append(limit)

    sql = f"""
        SELECT s.id, s.titel, s.datum, s.typ, s.zusammenfassung,
               f.fall_nummer, f.mandant, f.gegner,
               snippet(schriftsaetze_fts, 1, '>>>', '<<<', ' … ', 28) AS auszug
        FROM schriftsaetze_fts fts
        JOIN schriftsaetze s ON s.id = fts.rowid
        JOIN faelle f ON f.id = s.fall_id
        WHERE {" AND ".join(bedingungen)}
        ORDER BY rank LIMIT ?
    """
    try:
        zeilen = conn.execute(sql, params).fetchall()
    except Exception:
        conn.close()
        return []
    conn.close()
    return [{**dict(z), "_db_id": db_id, "_db_name": db_name} for z in zeilen]


def _suche_nach_metadaten_in_db(
    db_id: int,
    db_name: str,
    woerter: list[str],
    fall_nummer: Optional[str],
    typ: Optional[str],
    limit: int,
) -> list[dict]:
    """
    LIKE-Fallback: sucht in Fallmetadaten (Mandant, Gegner, Fallnummer)
    und Schriftsatz-Titeln — für Fälle in denen der gesuchte Name nicht
    im indizierten Dokumenttext steht.
    """
    try:
        conn = verbinde_zu(db_id)
    except Exception:
        return []

    bedingungen = ["f.status = 'aktiv'"]
    params: list = []

    if fall_nummer:
        bedingungen.append("f.fall_nummer = ?")
        params.append(fall_nummer)
    if typ:
        bedingungen.append("LOWER(s.typ) LIKE LOWER(?)")
        params.append(f"%{typ}%")

    # Jedes Wort gegen alle relevanten Textfelder prüfen (OR zwischen Feldern)
    wort_bedingungen = []
    for w in woerter:
        muster = f"%{w.lower()}%"
        wort_bedingungen.append(
            "(LOWER(f.mandant) LIKE ? OR LOWER(f.gegner) LIKE ? "
            "OR LOWER(f.fall_nummer) LIKE ? OR LOWER(s.titel) LIKE ? "
            "OR LOWER(COALESCE(f.rechtsgebiet,'')) LIKE ? "
            "OR LOWER(COALESCE(s.zusammenfassung,'')) LIKE ?)"
        )
        params.extend([muster, muster, muster, muster, muster, muster])

    if wort_bedingungen:
        # Mindestens ein Wort muss irgendwo matchen
        bedingungen.append(f"({' OR '.join(wort_bedingungen)})")

    params.append(limit)
    sql = f"""
        SELECT s.id, s.titel, s.datum, s.typ, s.zusammenfassung,
               f.fall_nummer, f.mandant, f.gegner, '' AS auszug
        FROM schriftsaetze s
        JOIN faelle f ON f.id = s.fall_id
        WHERE {" AND ".join(bedingungen)}
        LIMIT ?
    """
    try:
        zeilen = conn.execute(sql, params).fetchall()
    except Exception:
        conn.close()
        return []
    conn.close()
    return [{**dict(z), "_db_id": db_id, "_db_name": db_name} for z in zeilen]


# ---------------------------------------------------------------------------
# Tool-Funktionen
# ---------------------------------------------------------------------------

def liste_datenbanken() -> str:
    """Listet alle verknüpften Datenbanken mit Statistiken auf."""
    dbs = hole_alle_datenbanken()
    teile = [f"Verbundene Datenbanken: {len(dbs)}\n"]
    for db in dbs:
        stat = hole_db_statistik(db["pfad"])
        status = "✓ erreichbar" if db["erreichbar"] else "✗ nicht erreichbar"
        teile.append(
            f"[DB {db['id']}] {db['name']}"
            f"{'  (Hauptdatenbank)' if db['ist_haupt'] else ''}\n"
            f"  Status: {status}\n"
            f"  Fälle: {stat['faelle']} | Schriftsätze: {stat['schriftsaetze']}\n"
            f"  Pfad: {db['pfad']}\n"
        )
    return "\n".join(teile)


def suche_schriftsaetze(
    suchbegriff: str,
    fall_nummer: Optional[str] = None,
    typ: Optional[str] = None,
    datum_von: Optional[str] = None,
    datum_bis: Optional[str] = None,
    limit: int = 8,
    datenbank_id: Optional[int] = None,
) -> str:
    """
    Zweistufige Suche:
    1. Breite FTS5-Volltextsuche (OR + Präfix-Wildcards)
    2. Falls keine Treffer: LIKE-Suche in Fallmetadaten (Mandant, Gegner, Fallnummer)
    """
    dbs = hole_alle_datenbanken()
    if datenbank_id is not None:
        dbs = [db for db in dbs if db["id"] == datenbank_id]
        if not dbs:
            return f"Datenbank-ID {datenbank_id} nicht gefunden."

    erreichbare_dbs = [db for db in dbs if db["erreichbar"]]
    fts_expr = _fts_ausdruck(suchbegriff)

    # Stufe 1: FTS-Suche
    alle_treffer: list[dict] = []
    for db in erreichbare_dbs:
        treffer = _suche_in_db(
            db["id"], db["name"], fts_expr,
            fall_nummer, typ, datum_von, datum_bis, limit,
        )
        alle_treffer.extend(treffer)

    # Stufe 2: Metadaten-Fallback wenn FTS leer
    if not alle_treffer:
        woerter = _woerter_aus(suchbegriff)
        if woerter:
            for db in erreichbare_dbs:
                treffer = _suche_nach_metadaten_in_db(
                    db["id"], db["name"], woerter, fall_nummer, typ, limit,
                )
                alle_treffer.extend(treffer)

    if not alle_treffer:
        return (
            f"Keine Schriftsätze für »{suchbegriff}« gefunden.\n"
            "Hinweis: Versuche einen einzelnen Schlüsselbegriff oder den genauen Mandantennamen "
            "über liste_faelle(mandant_suche=...) zu suchen."
        )

    # Duplikate entfernen (gleiche ID + DB)
    gesehen: set[tuple] = set()
    eindeutig: list[dict] = []
    for z in alle_treffer:
        key = (z["id"], z["_db_id"])
        if key not in gesehen:
            gesehen.add(key)
            eindeutig.append(z)

    mehrere_dbs = len({t["_db_id"] for t in eindeutig}) > 1
    teile = [f"Gefunden: {len(eindeutig)} Treffer\n"]

    for z in eindeutig:
        gegner = f" vs. {z['gegner']}" if z['gegner'] else ""
        db_hinweis = f"  [DB {z['_db_id']}: {z['_db_name']}]\n" if mehrere_dbs else ""
        teile.append(
            f"[Schriftsatz-ID: {z['id']} | DB: {z['_db_id']}] {z['titel']}\n"
            f"{db_hinweis}"
            f"  Fall: {z['fall_nummer']} | Mandant: {z['mandant']}{gegner}\n"
            f"  Datum: {z['datum']} | Typ: {z['typ']}\n"
        )
        if z["zusammenfassung"]:
            teile.append(f"  Zusammenfassung: {z['zusammenfassung']}\n")
        if z.get("auszug"):
            teile.append(f"  Auszug: … {z['auszug']} …\n")
        teile.append("")

    return "\n".join(teile)


def lade_schriftsatz(schriftsatz_id: int, datenbank_id: int = 0) -> str:
    """Volltext eines Schriftsatzes anhand seiner NUMERISCHEN ID laden."""
    if not isinstance(schriftsatz_id, int) or schriftsatz_id <= 0:
        return (
            "FEHLER: schriftsatz_id muss eine positive ganze Zahl sein (z.B. 5). "
            "Bitte zuerst suche_schriftsaetze() aufrufen um die numerische ID zu ermitteln."
        )
    try:
        conn = verbinde_zu(datenbank_id)
    except Exception as e:
        return f"Fehler beim Verbinden mit Datenbank {datenbank_id}: {e}"

    z = conn.execute(
        """SELECT s.*, f.fall_nummer, f.mandant, f.gegner,
                  f.gericht, f.aktenzeichen, f.rechtsgebiet
           FROM schriftsaetze s JOIN faelle f ON f.id = s.fall_id
           WHERE s.id = ?""",
        (schriftsatz_id,),
    ).fetchone()
    conn.close()

    if not z:
        return (
            f"Schriftsatz-ID {schriftsatz_id} nicht gefunden (DB {datenbank_id}). "
            "Bitte suche_schriftsaetze() aufrufen um gültige IDs zu ermitteln."
        )

    inhalt = z["inhalt"]
    if len(inhalt) > config.MAX_INHALT_ZEICHEN:
        inhalt = inhalt[: config.MAX_INHALT_ZEICHEN] + "\n\n[… Text gekürzt …]"

    db_info = hole_alle_datenbanken()
    db_name = next((d["name"] for d in db_info if d["id"] == datenbank_id), f"DB {datenbank_id}")

    return (
        f"=== SCHRIFTSATZ-ID: {z['id']} (Datenbank: {db_name}) ===\n"
        f"Titel:   {z['titel']}\n"
        f"Datum:   {z['datum']} | Typ: {z['typ']} | Autor: {z['autor'] or '—'}\n"
        f"Fall:    {z['fall_nummer']} ({z['rechtsgebiet'] or '—'})\n"
        f"Mandant: {z['mandant']} | Gegner: {z['gegner'] or '—'}\n"
        f"Gericht: {z['gericht'] or '—'} | AZ: {z['aktenzeichen'] or '—'}\n\n"
        f"ZUSAMMENFASSUNG:\n{z['zusammenfassung'] or '(keine)'}\n\n"
        f"VOLLTEXT:\n{inhalt}\n"
    )


def liste_faelle(
    status: Optional[str] = None,
    rechtsgebiet: Optional[str] = None,
    mandant_suche: Optional[str] = None,
    datenbank_id: Optional[int] = None,
) -> str:
    """Alle Fälle aus allen (oder einer bestimmten) Datenbank auflisten."""
    dbs = hole_alle_datenbanken()
    if datenbank_id is not None:
        dbs = [db for db in dbs if db["id"] == datenbank_id]

    alle_zeilen: list[tuple[dict, str, int]] = []

    for db in dbs:
        if not db["erreichbar"]:
            continue
        try:
            conn = verbinde_zu(db["id"])
        except Exception:
            continue

        params: list = []
        bedingungen: list[str] = []
        if status == "alle":
            pass
        elif status:
            bedingungen.append("f.status = ?")
            params.append(status)
        else:
            bedingungen.append("f.status = 'aktiv'")
        if rechtsgebiet:
            bedingungen.append("LOWER(f.rechtsgebiet) LIKE LOWER(?)")
            params.append(f"%{rechtsgebiet}%")
        if mandant_suche:
            bedingungen.append("LOWER(f.mandant) LIKE LOWER(?)")
            params.append(f"%{mandant_suche}%")

        where = ("WHERE " + " AND ".join(bedingungen)) if bedingungen else ""
        zeilen = conn.execute(
            f"""SELECT f.*, COUNT(s.id) AS anzahl
                FROM faelle f LEFT JOIN schriftsaetze s ON s.fall_id = f.id
                {where} GROUP BY f.id ORDER BY f.erstellt_am DESC""",
            params,
        ).fetchall()
        conn.close()
        alle_zeilen.extend((dict(z), db["name"], db["id"]) for z in zeilen)

    if not alle_zeilen:
        return "Keine Fälle gefunden."

    mehrere_dbs = len({t[2] for t in alle_zeilen}) > 1
    teile = [f"Gefunden: {len(alle_zeilen)} Fall/Fälle\n"]

    for z, db_name, db_id in alle_zeilen:
        db_hinweis = f"  [DB {db_id}: {db_name}]\n" if mehrere_dbs else ""
        teile.append(
            f"Fall {z['fall_nummer']}  [{z['status'].upper()}]  {z['rechtsgebiet'] or '—'}\n"
            f"{db_hinweis}"
            f"  Mandant: {z['mandant']} | Gegner: {z['gegner'] or '—'}\n"
            f"  Gericht: {z['gericht'] or '—'} | AZ: {z['aktenzeichen'] or '—'}\n"
            f"  Schriftsätze: {z['anzahl']}\n"
        )
        if z.get("beschreibung"):
            teile.append(f"  {z['beschreibung'][:100]}\n")
        teile.append("")

    return "\n".join(teile)


def lade_fall_details(fall_nummer: str, datenbank_id: int = 0) -> str:
    """Alle Schriftsätze eines Falls. datenbank_id aus Suchergebnissen übernehmen."""
    try:
        conn = verbinde_zu(datenbank_id)
    except Exception as e:
        return f"Fehler beim Verbinden mit Datenbank {datenbank_id}: {e}"

    fall = conn.execute(
        "SELECT * FROM faelle WHERE fall_nummer = ?", (fall_nummer,)
    ).fetchone()

    if not fall:
        conn.close()
        return (
            f"Fall {fall_nummer} nicht in Datenbank {datenbank_id} gefunden. "
            "Falls er in einer anderen Datenbank liegt, bitte datenbank_id anpassen "
            "oder zuerst liste_faelle() aufrufen."
        )

    ss = conn.execute(
        """SELECT id, titel, datum, typ, autor, zusammenfassung
           FROM schriftsaetze WHERE fall_id = ? ORDER BY datum""",
        (fall["id"],),
    ).fetchall()
    conn.close()

    db_info = hole_alle_datenbanken()
    db_name = next((d["name"] for d in db_info if d["id"] == datenbank_id), f"DB {datenbank_id}")

    teile = [
        f"=== FALL {fall['fall_nummer']} (Datenbank: {db_name}) ===\n",
        f"Status:       {fall['status']}\n",
        f"Rechtsgebiet: {fall['rechtsgebiet'] or '—'}\n",
        f"Mandant:      {fall['mandant']}\n",
        f"Gegner:       {fall['gegner'] or '—'}\n",
        f"Gericht:      {fall['gericht'] or '—'}\n",
        f"Aktenzeichen: {fall['aktenzeichen'] or '—'}\n",
        f"Beschreibung: {fall['beschreibung'] or '—'}\n",
        f"\nSCHRIFTSÄTZE ({len(ss)} gesamt):\n",
    ]
    for s in ss:
        teile.append(f"\n  [Schriftsatz-ID: {s['id']} | DB: {datenbank_id}] {s['datum']}  {s['titel']}\n")
        teile.append(f"  Typ: {s['typ']} | Autor: {s['autor'] or '—'}\n")
        if s["zusammenfassung"]:
            teile.append(f"  Zusammenfassung: {s['zusammenfassung']}\n")
    return "".join(teile)


# ---------------------------------------------------------------------------
# Werkzeug-Definitionen für Ollama
# ---------------------------------------------------------------------------

WERKZEUGE = [
    {
        "type": "function",
        "function": {
            "name": "liste_datenbanken",
            "description": (
                "Listet alle verknüpften Datenbanken auf. "
                "Aufrufen wenn nach Archiven oder alten Daten gefragt wird, "
                "um die richtige datenbank_id für andere Werkzeuge zu ermitteln."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "suche_schriftsaetze",
            "description": (
                "Zweistufige Suche: erst Volltext-FTS, dann Metadaten-Fallback (Mandantname, Fallnummer). "
                "Ergebnisse enthalten '[Schriftsatz-ID: X | DB: Y]' — diese Zahlen für lade_schriftsatz verwenden. "
                "Für Mandantennamen-Suche: einzelne Wörter übergeben, z.B. suchbegriff='Weber'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "suchbegriff": {"type": "string", "description": "Suchbegriff(e), einzelne Wörter oder Phrasen"},
                    "fall_nummer": {"type": "string", "description": "Optional: exakte Fallnummer"},
                    "typ": {"type": "string", "description": "Optional: Schriftsatztyp"},
                    "datum_von": {"type": "string", "description": "Optional: ab Datum (YYYY-MM-DD)"},
                    "datum_bis": {"type": "string", "description": "Optional: bis Datum (YYYY-MM-DD)"},
                    "limit": {"type": "integer", "description": "Max. Treffer (Standard: 8)"},
                    "datenbank_id": {
                        "type": "integer",
                        "description": "Optional: Nur in dieser DB suchen (0=Haupt). Weglassen = alle DBs",
                    },
                },
                "required": ["suchbegriff"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lade_schriftsatz",
            "description": (
                "Vollständigen Text eines Schriftsatzes laden. "
                "schriftsatz_id MUSS eine POSITIVE GANZE ZAHL sein (z.B. 5), "
                "die aus suche_schriftsaetze() oder lade_fall_details() stammt. "
                "NIEMALS einen Namen oder Text als schriftsatz_id übergeben."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "schriftsatz_id": {
                        "type": "integer",
                        "description": "Numerische ID aus Suchergebnissen, z.B. 5 (NICHT ein Name)",
                    },
                    "datenbank_id": {
                        "type": "integer",
                        "description": "DB-ID aus Suchergebnissen (Standard: 0 = Hauptdatenbank)",
                    },
                },
                "required": ["schriftsatz_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "liste_faelle",
            "description": (
                "Alle Fälle auflisten. mandant_suche für Suche nach Mandantennamen verwenden. "
                "Ohne datenbank_id werden alle Datenbanken einbezogen."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "description": "'aktiv' (Standard), 'abgeschlossen' oder 'alle'"},
                    "rechtsgebiet": {"type": "string", "description": "Optional: Rechtsgebiet filtern"},
                    "mandant_suche": {"type": "string", "description": "Optional: Mandantenname (LIKE-Suche)"},
                    "datenbank_id": {
                        "type": "integer",
                        "description": "Optional: Nur diese Datenbank (0=Haupt)",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lade_fall_details",
            "description": (
                "Alle Schriftsätze eines Falls mit ihren numerischen IDs anzeigen. "
                "Gibt '[Schriftsatz-ID: X]' zurück — diese Zahlen für lade_schriftsatz verwenden."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "fall_nummer": {"type": "string", "description": "z.B. '2023-001'"},
                    "datenbank_id": {
                        "type": "integer",
                        "description": "Datenbank-ID (Standard: 0 = Hauptdatenbank)",
                    },
                },
                "required": ["fall_nummer"],
            },
        },
    },
]

WERKZEUG_FUNKTIONEN = {
    "liste_datenbanken": liste_datenbanken,
    "suche_schriftsaetze": suche_schriftsaetze,
    "lade_schriftsatz": lade_schriftsatz,
    "liste_faelle": liste_faelle,
    "lade_fall_details": lade_fall_details,
}
