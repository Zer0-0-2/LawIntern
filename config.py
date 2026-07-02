"""Lädt die Einstellungen aus einstellungen.json."""
import json
import secrets
from pathlib import Path

EINSTELLUNGEN_DATEI = Path(__file__).parent / "einstellungen.json"


def _lade_einstellungen() -> dict:
    if not EINSTELLUNGEN_DATEI.exists():
        return {}
    with open(EINSTELLUNGEN_DATEI, encoding="utf-8") as f:
        return json.load(f)


def _speichere_einstellungen(daten: dict) -> None:
    with open(EINSTELLUNGEN_DATEI, "w", encoding="utf-8") as f:
        json.dump(daten, f, indent=2, ensure_ascii=False)


def einstellungen_komplett() -> bool:
    d = _lade_einstellungen()
    return bool(d.get("passwort_hash") and d.get("geheimer_schluessel"))


class Config:
    def __init__(self):
        d = _lade_einstellungen()
        self.PASSWORT_HASH: str = d.get("passwort_hash", "")
        self.GEHEIMER_SCHLUESSEL: str = d.get("geheimer_schluessel", secrets.token_hex(32))
        self.OLLAMA_URL: str = d.get("ollama_url", "http://localhost:11434")
        self.OLLAMA_MODELL: str = d.get("ollama_modell", "llama3.1:8b")
        self.DB_PFAD: Path = Path(__file__).parent / "daten" / "schriftsaetze.db"
        self.SITZUNG_STUNDEN: int = d.get("sitzung_stunden", 8)
        self.MAX_INHALT_ZEICHEN: int = 7000
        self.MAX_WERKZEUGAUFRUFE: int = 10
        self.TEMPERATUR: float = 0.05


config = Config()
