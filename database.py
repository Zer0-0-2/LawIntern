"""Datenbankschema und Hilfsfunktionen."""
import sqlite3
from pathlib import Path
from config import config

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS faelle (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    fall_nummer     TEXT    UNIQUE NOT NULL,
    mandant         TEXT    NOT NULL,
    gegner          TEXT,
    gericht         TEXT,
    aktenzeichen    TEXT,
    rechtsgebiet    TEXT,
    status          TEXT    DEFAULT 'aktiv',
    beschreibung    TEXT,
    erstellt_am     TEXT    DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS schriftsaetze (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    fall_id         INTEGER NOT NULL REFERENCES faelle(id) ON DELETE CASCADE,
    titel           TEXT    NOT NULL,
    datum           TEXT    NOT NULL,
    typ             TEXT    NOT NULL,
    autor           TEXT,
    inhalt          TEXT    NOT NULL,
    zusammenfassung TEXT,
    erstellt_am     TEXT    DEFAULT (datetime('now'))
);

CREATE VIRTUAL TABLE IF NOT EXISTS schriftsaetze_fts USING fts5(
    titel, inhalt, zusammenfassung,
    content=schriftsaetze, content_rowid=id,
    tokenize='unicode61'
);

CREATE TRIGGER IF NOT EXISTS ss_nach_insert AFTER INSERT ON schriftsaetze BEGIN
    INSERT INTO schriftsaetze_fts(rowid, titel, inhalt, zusammenfassung)
    VALUES (new.id, new.titel, new.inhalt, COALESCE(new.zusammenfassung,''));
END;
CREATE TRIGGER IF NOT EXISTS ss_nach_loeschen AFTER DELETE ON schriftsaetze BEGIN
    INSERT INTO schriftsaetze_fts(schriftsaetze_fts, rowid, titel, inhalt, zusammenfassung)
    VALUES ('delete', old.id, old.titel, old.inhalt, COALESCE(old.zusammenfassung,''));
END;
CREATE TRIGGER IF NOT EXISTS ss_nach_aendern AFTER UPDATE ON schriftsaetze BEGIN
    INSERT INTO schriftsaetze_fts(schriftsaetze_fts, rowid, titel, inhalt, zusammenfassung)
    VALUES ('delete', old.id, old.titel, old.inhalt, COALESCE(old.zusammenfassung,''));
    INSERT INTO schriftsaetze_fts(rowid, titel, inhalt, zusammenfassung)
    VALUES (new.id, new.titel, new.inhalt, COALESCE(new.zusammenfassung,''));
END;
"""


def verbinde() -> sqlite3.Connection:
    config.DB_PFAD.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PFAD)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialisiere_db() -> None:
    with verbinde() as conn:
        conn.executescript(SCHEMA)
