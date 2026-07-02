"""KI-Agent: verwaltet den Ollama-Dialog und führt Datenbankabfragen aus."""
import json
import re
from typing import Generator
import requests
from config import config
from tools import WERKZEUGE, WERKZEUG_FUNKTIONEN

_WERKZEUG_TEXTE = {
    "suche_schriftsaetze": "Durchsuche Schriftsätze",
    "lade_schriftsatz":    "Lade Schriftsatz",
    "liste_faelle":        "Lade Fallliste",
    "lade_fall_details":   "Lade Falldetails",
    "liste_datenbanken":   "Prüfe Datenbanken",
}

# Parameter, die immer Integer sein müssen
_INT_PARAMETER = {"datenbank_id", "schriftsatz_id", "limit", "db_id"}

SYSTEM_PROMPT = """Du bist ein juristischer Assistent für einen deutschen Rechtsanwalt.
Du hilfst dabei, Schriftsätze in der lokalen Datenbank zu finden und zusammenzufassen.

STRIKTE REGELN:
- Halte dich AUSSCHLIESSLICH an den Datenbankinhalt. Erfinde NIEMALS Fakten.
- Antworte immer auf Deutsch.
- Wenn du etwas nicht findest, sage das klar und schlage eine alternative Suche vor.

QUELLENANGABE — PFLICHT:
- Zitiere jede Aussage als: [Schriftsatz-ID: X, Titel: "...", Datum: TT.MM.JJJJ]
- Beispiel: [Schriftsatz-ID: 5, Titel: "Klageschrift", Datum: 15.03.2024]
- NIEMALS Tool-Funktionsnamen als Quelle nennen (kein "suche_schriftsaetze()" o.ä.)
- NIEMALS erfundene IDs verwenden — nur IDs die aus Suchergebnissen stammen

WERKZEUG-REGELN:
- lade_schriftsatz() erwartet eine POSITIVE GANZE ZAHL als schriftsatz_id (z.B. 5)
- Die ID steht in Suchergebnissen als "[Schriftsatz-ID: X]" — NUR diese Zahl übergeben
- NIEMALS einen Namen, Text oder Kombination als schriftsatz_id verwenden
- Wenn ein Mandantenname genannt wird → zuerst liste_faelle(mandant_suche=...) oder suche_schriftsaetze() aufrufen

VORGEHENSWEISE:
- Mandantenname genannt → liste_faelle(mandant_suche="Name") → dann lade_fall_details()
- Inhaltliche Suche → suche_schriftsaetze() mit einzelnen Schlüsselwörtern
- Überblick → liste_faelle() — zeigt standardmäßig nur aktive Fälle; status='alle' für alle
- Abgeschlossene Fälle werden in Suchen automatisch ausgeblendet"""


def _ollama_aufruf(nachrichten: list) -> dict:
    antwort = requests.post(
        f"{config.OLLAMA_URL}/api/chat",
        json={
            "model": config.OLLAMA_MODELL,
            "messages": nachrichten,
            "tools": WERKZEUGE,
            "stream": False,
            "options": {"temperature": config.TEMPERATUR, "num_ctx": 8192},
        },
        timeout=180,
    )
    antwort.raise_for_status()
    return antwort.json()


def _werkzeug_ausfuehren(name: str, argumente: dict) -> str:
    fn = WERKZEUG_FUNKTIONEN.get(name)
    if fn is None:
        return f"FEHLER: Unbekanntes Werkzeug '{name}'"
    # Typ-Koercion: manche Modelle liefern Integer-Felder als String
    argumente = {
        k: int(v) if k in _INT_PARAMETER and isinstance(v, str) and v.lstrip("-").isdigit() else v
        for k, v in argumente.items()
    }
    try:
        return fn(**argumente)
    except Exception as e:
        return f"FEHLER bei {name}: {e}"


def _extrahiere_json_aufrufe(inhalt: str) -> tuple[list[dict], str]:
    """
    Fallback für Modelle, die Tool-Calls als JSON im Text ausgeben statt als
    strukturierte tool_calls. Gibt (gefundene_aufrufe, bereinigter_text) zurück.
    """
    if '"name"' not in inhalt or '{' not in inhalt:
        return [], inhalt

    aufrufe: list[dict] = []
    entfernte_bereiche: list[tuple[int, int]] = []

    i = 0
    while i < len(inhalt):
        if inhalt[i] != '{':
            i += 1
            continue
        # Klammer-Tiefe verfolgen um vollständiges JSON-Objekt zu finden
        tiefe = 0
        ende = i
        while ende < len(inhalt):
            if inhalt[ende] == '{':
                tiefe += 1
            elif inhalt[ende] == '}':
                tiefe -= 1
                if tiefe == 0:
                    kandidat = inhalt[i:ende + 1]
                    try:
                        obj = json.loads(kandidat)
                        name = obj.get("name", "")
                        if isinstance(obj, dict) and name in WERKZEUG_FUNKTIONEN:
                            params = obj.get("parameters") or obj.get("arguments") or {}
                            if isinstance(params, dict):
                                aufrufe.append({
                                    "function": {"name": name, "arguments": params}
                                })
                                entfernte_bereiche.append((i, ende + 1))
                    except (json.JSONDecodeError, AttributeError):
                        pass
                    i = ende + 1
                    break
            ende += 1
        else:
            i += 1

    if not aufrufe:
        return [], inhalt

    # JSON-Blöcke aus dem sichtbaren Text entfernen
    teile: list[str] = []
    cursor = 0
    for start, ende in entfernte_bereiche:
        teile.append(inhalt[cursor:start])
        cursor = ende
    teile.append(inhalt[cursor:])
    bereinigt = re.sub(r'\n{3,}', '\n\n', "".join(teile)).strip()

    return aufrufe, bereinigt


def agent_ausfuehren(
    anfrage: str,
    verlauf: list | None = None,
) -> Generator[tuple, None, None]:
    """
    Führt den Agent-Loop aus.
    Yieldet Tupel: ('status', text) | ('denkt',) | ('antwort', text) | ('fehler', text)
    """
    nachrichten = [{"role": "system", "content": SYSTEM_PROMPT}]
    if verlauf:
        nachrichten.extend(verlauf)
    nachrichten.append({"role": "user", "content": anfrage})

    for _ in range(config.MAX_WERKZEUGAUFRUFE):
        try:
            antwort = _ollama_aufruf(nachrichten)
        except requests.exceptions.ConnectionError:
            yield ("fehler", (
                "Ollama ist nicht erreichbar.\n"
                "Stellen Sie sicher, dass Ollama läuft:\n"
                f"  ollama serve\n  ollama pull {config.OLLAMA_MODELL}"
            ))
            return
        except requests.exceptions.Timeout:
            yield ("fehler", "Zeitüberschreitung. Bitte versuchen Sie es erneut.")
            return
        except Exception as e:
            yield ("fehler", f"Unerwarteter Fehler: {e}")
            return

        nachricht = antwort.get("message", {})
        werkzeug_aufrufe = nachricht.get("tool_calls") or []
        inhalt = nachricht.get("content", "")

        # Fallback: Modell hat Tool-Call als JSON im Text ausgegeben
        if not werkzeug_aufrufe:
            fallback_aufrufe, inhalt = _extrahiere_json_aufrufe(inhalt)
            if fallback_aufrufe:
                werkzeug_aufrufe = fallback_aufrufe

        if not werkzeug_aufrufe:
            yield ("antwort", inhalt) if inhalt else ("fehler", "Keine Antwort erhalten.")
            return

        nachrichten.append({
            "role": "assistant",
            "content": inhalt,
            "tool_calls": werkzeug_aufrufe,
        })

        for tc in werkzeug_aufrufe:
            fn_info = tc.get("function", {})
            name = fn_info.get("name", "")
            rohe_args = fn_info.get("arguments", {})
            argumente = json.loads(rohe_args) if isinstance(rohe_args, str) else rohe_args

            yield ("status", _WERKZEUG_TEXTE.get(name, "Datenbankabfrage"))
            ergebnis = _werkzeug_ausfuehren(name, argumente)
            nachrichten.append({"role": "tool", "content": ergebnis})

        yield ("denkt",)

    yield ("fehler", "Maximale Anzahl Datenbankabfragen erreicht.")
