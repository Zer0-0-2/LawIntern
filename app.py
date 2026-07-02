"""
Anwalts-Assistent — Web-Anwendung
Läuft ausschließlich lokal (127.0.0.1). Keine Daten verlassen den Computer.
"""
import json
import time
import secrets
from datetime import timedelta
from functools import wraps
from pathlib import Path

from flask import (
    Flask, render_template, request, session,
    redirect, url_for, Response, stream_with_context, jsonify
)
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename

from config import config, einstellungen_komplett
from database import initialisiere_db, verbinde
from agent import agent_ausfuehren
from db_manager import (
    hole_alle_datenbanken,
    verknuepfe_datenbank,
    trenne_datenbank,
    importiere_in_hauptdb,
    hole_db_statistik,
)

# ---------------------------------------------------------------------------
# App-Konfiguration
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).parent
app = Flask(__name__,
    template_folder=BASE_DIR / "templates",
    static_folder=BASE_DIR / "static")
app.secret_key = config.GEHEIMER_SCHLUESSEL
app.permanent_session_lifetime = timedelta(hours=config.SITZUNG_STUNDEN)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB Upload-Limit

# ---------------------------------------------------------------------------
# Anmelde-Schutz
# ---------------------------------------------------------------------------

# IP → (Versuche, Zeitstempel letzter Versuch)
_login_versuche: dict[str, tuple[int, float]] = {}
MAX_VERSUCHE = 5
SPERR_MINUTEN = 15


def _anmeldesperre(ip: str) -> int | None:
    """Gibt verbleibende Sperrzeit in Sekunden zurück, oder None wenn frei."""
    versuche, letzter = _login_versuche.get(ip, (0, 0.0))
    verstrichen = time.time() - letzter
    if versuche >= MAX_VERSUCHE and verstrichen < SPERR_MINUTEN * 60:
        return int(SPERR_MINUTEN * 60 - verstrichen)
    return None


def _registriere_fehlversuch(ip: str) -> int:
    versuche, _ = _login_versuche.get(ip, (0, 0.0))
    versuche += 1
    _login_versuche[ip] = (versuche, time.time())
    return versuche


def anmeldung_erforderlich(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("angemeldet"):
            return redirect(url_for("anmelden"))
        return f(*args, **kwargs)
    return wrapper


# ---------------------------------------------------------------------------
# Routen: Anmeldung
# ---------------------------------------------------------------------------

@app.route("/")
def startseite():
    if not einstellungen_komplett():
        return redirect(url_for("einrichtung_fehler"))
    if session.get("angemeldet"):
        return redirect(url_for("chat"))
    return redirect(url_for("anmelden"))


@app.route("/anmelden", methods=["GET", "POST"])
def anmelden():
    if not einstellungen_komplett():
        return redirect(url_for("einrichtung_fehler"))
    if session.get("angemeldet"):
        return redirect(url_for("chat"))

    fehler = None
    ip = request.remote_addr or "unbekannt"

    if request.method == "POST":
        sperre = _anmeldesperre(ip)
        if sperre:
            minuten = sperre // 60
            fehler = f"Zu viele Versuche. Bitte warten Sie noch {minuten} Minute(n)."
        else:
            passwort = request.form.get("passwort", "")
            if check_password_hash(config.PASSWORT_HASH, passwort):
                _login_versuche.pop(ip, None)
                session.permanent = True
                session["angemeldet"] = True
                session["token"] = secrets.token_hex(16)
                return redirect(url_for("chat"))
            else:
                versuche = _registriere_fehlversuch(ip)
                verbleibend = MAX_VERSUCHE - versuche
                if verbleibend > 0:
                    fehler = f"Falsches Passwort. Noch {verbleibend} Versuch(e)."
                else:
                    fehler = f"Zu viele Versuche. Gesperrt für {SPERR_MINUTEN} Minuten."

    return render_template("login.html", fehler=fehler)


@app.route("/abmelden")
def abmelden():
    session.clear()
    return redirect(url_for("anmelden"))


@app.route("/einrichtung-fehlt")
def einrichtung_fehler():
    return render_template("einrichtung_fehlt.html"), 503


# ---------------------------------------------------------------------------
# Routen: Hauptanwendung
# ---------------------------------------------------------------------------

@app.route("/chat")
@anmeldung_erforderlich
def chat():
    faelle = _alle_faelle_kurz()
    return render_template("chat.html", faelle=faelle)


@app.route("/api/ollama-status")
@anmeldung_erforderlich
def api_ollama_status():
    """Prüft ob Ollama erreichbar ist."""
    import requests as _req
    try:
        r = _req.get(f"{config.OLLAMA_URL}/api/tags", timeout=3)
        modelle = [m["name"] for m in r.json().get("models", [])]
        verfuegbar = any(config.OLLAMA_MODELL in m for m in modelle)
        return jsonify({
            "erreichbar": True,
            "modell_vorhanden": verfuegbar,
            "modell": config.OLLAMA_MODELL,
            "modelle": modelle,
        })
    except Exception:
        return jsonify({"erreichbar": False, "modell_vorhanden": False, "modell": config.OLLAMA_MODELL})


@app.route("/api/frage", methods=["POST"])
@anmeldung_erforderlich
def api_frage():
    """SSE-Endpoint: streamt Agent-Events an den Browser."""
    daten = request.get_json(silent=True) or {}
    anfrage = daten.get("frage", "").strip()
    verlauf = daten.get("verlauf", [])

    if not anfrage:
        return jsonify({"fehler": "Leere Anfrage"}), 400

    def generiere():
        try:
            for ereignis in agent_ausfuehren(anfrage, verlauf):
                yield f"data: {json.dumps(ereignis, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps(('fehler', str(e)), ensure_ascii=False)}\n\n"
        yield "data: [FERTIG]\n\n"

    return Response(
        stream_with_context(generiere()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------------------------------------------------------------------------
# Routen: Fall-Status
# ---------------------------------------------------------------------------

@app.route("/api/fall/status", methods=["POST"])
@anmeldung_erforderlich
def api_fall_status():
    daten = request.get_json(silent=True) or {}
    fall_nummer = daten.get("fall_nummer", "").strip()
    neuer_status = daten.get("status", "").strip()
    if not fall_nummer or neuer_status not in ("aktiv", "abgeschlossen"):
        return jsonify({"erfolg": False, "meldung": "Ungültige Eingabe."}), 400
    with verbinde() as conn:
        result = conn.execute(
            "UPDATE faelle SET status = ? WHERE fall_nummer = ?",
            (neuer_status, fall_nummer),
        )
        conn.commit()
        if result.rowcount == 0:
            return jsonify({"erfolg": False, "meldung": "Fall nicht gefunden."}), 404
    return jsonify({"erfolg": True, "status": neuer_status})


# ---------------------------------------------------------------------------
# Routen: Import
# ---------------------------------------------------------------------------

@app.route("/importieren", methods=["GET", "POST"])
@anmeldung_erforderlich
def importieren():
    faelle = _alle_faelle_kurz()
    meldung = None
    fehler = None

    if request.method == "POST":
        aktion = request.form.get("aktion")

        if aktion == "fall_anlegen":
            try:
                fall_id = _neuen_fall_anlegen(request.form)
                meldung = f"Fall erfolgreich angelegt (ID: {fall_id})."
                faelle = _alle_faelle_kurz()
            except ValueError as e:
                fehler = str(e)

        elif aktion == "schriftsatz_importieren":
            try:
                ss_id = _schriftsatz_importieren(request)
                meldung = f"Schriftsatz erfolgreich importiert (ID: {ss_id})."
            except ValueError as e:
                fehler = str(e)

    return render_template("import.html", faelle=faelle, meldung=meldung, fehler=fehler)


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def _alle_faelle_kurz() -> list[dict]:
    with verbinde() as conn:
        zeilen = conn.execute(
            """SELECT f.fall_nummer, f.mandant, f.rechtsgebiet, f.status,
                      COUNT(s.id) AS anzahl
               FROM faelle f LEFT JOIN schriftsaetze s ON s.fall_id = f.id
               GROUP BY f.id ORDER BY f.erstellt_am DESC"""
        ).fetchall()
    return [dict(z) for z in zeilen]


def _neuen_fall_anlegen(form) -> int:
    fall_nummer = form.get("fall_nummer", "").strip()
    mandant = form.get("mandant", "").strip()
    if not fall_nummer or not mandant:
        raise ValueError("Fallnummer und Mandant sind Pflichtfelder.")

    with verbinde() as conn:
        try:
            cur = conn.execute(
                """INSERT INTO faelle
                   (fall_nummer, mandant, gegner, gericht, aktenzeichen,
                    rechtsgebiet, beschreibung)
                   VALUES (?,?,?,?,?,?,?)""",
                (
                    fall_nummer, mandant,
                    form.get("gegner", "").strip() or None,
                    form.get("gericht", "").strip() or None,
                    form.get("aktenzeichen", "").strip() or None,
                    form.get("rechtsgebiet", "").strip() or None,
                    form.get("beschreibung", "").strip() or None,
                ),
            )
            conn.commit()
            return cur.lastrowid
        except Exception:
            raise ValueError(f"Fallnummer »{fall_nummer}« existiert bereits.")


def _schriftsatz_importieren(req) -> int:
    fall_nummer = req.form.get("fall_nummer_ss", "").strip()
    titel = req.form.get("titel", "").strip()
    datum = req.form.get("datum", "").strip()
    typ = req.form.get("typ", "").strip()

    if not all([fall_nummer, titel, datum, typ]):
        raise ValueError("Fall, Titel, Datum und Typ sind Pflichtfelder.")

    # Text aus Datei oder Textfeld
    inhalt = ""
    datei = req.files.get("datei")
    if datei and datei.filename:
        dateiname = secure_filename(datei.filename).lower()
        if dateiname.endswith(".pdf"):
            inhalt = _pdf_zu_text(datei)
        elif dateiname.endswith((".txt", ".md")):
            inhalt = datei.read().decode("utf-8", errors="replace")
        else:
            raise ValueError("Nur .txt, .md und .pdf Dateien werden unterstützt.")
    else:
        inhalt = req.form.get("inhalt_text", "").strip()

    if not inhalt:
        raise ValueError("Kein Inhalt: Bitte Text einfügen oder Datei hochladen.")

    with verbinde() as conn:
        fall = conn.execute(
            "SELECT id FROM faelle WHERE fall_nummer = ?", (fall_nummer,)
        ).fetchone()
        if not fall:
            raise ValueError(f"Fall »{fall_nummer}« nicht gefunden.")

        cur = conn.execute(
            """INSERT INTO schriftsaetze
               (fall_id, titel, datum, typ, autor, inhalt, zusammenfassung)
               VALUES (?,?,?,?,?,?,?)""",
            (
                fall["id"], titel, datum, typ,
                req.form.get("autor", "").strip() or None,
                inhalt,
                req.form.get("zusammenfassung", "").strip() or None,
            ),
        )
        conn.commit()
        return cur.lastrowid


def _pdf_zu_text(datei) -> str:
    try:
        import pypdf
        reader = pypdf.PdfReader(datei)
        seiten = [s.extract_text() or "" for s in reader.pages]
        return "\n\n".join(seiten)
    except ImportError:
        raise ValueError("PDF-Unterstützung nicht verfügbar (pypdf nicht installiert).")
    except Exception as e:
        raise ValueError(f"PDF konnte nicht gelesen werden: {e}")


# ---------------------------------------------------------------------------
# Routen: Datenbank-Verwaltung
# ---------------------------------------------------------------------------

@app.route("/datenbanken")
@anmeldung_erforderlich
def datenbanken():
    alle_dbs = hole_alle_datenbanken()
    # Statistiken ergänzen
    for db in alle_dbs:
        db["statistik"] = hole_db_statistik(db["pfad"])
    return render_template("datenbanken.html", datenbanken=alle_dbs)


@app.route("/api/db/verknuepfen", methods=["POST"])
@anmeldung_erforderlich
def api_db_verknuepfen():
    """Verknüpft eine externe Datenbankdatei (Pfad) oder hochgeladene Datei."""
    # Option 1: Datei hochladen
    datei = request.files.get("datei")
    if datei and datei.filename:
        import tempfile, shutil
        ziel_ordner = Path(__file__).parent / "daten" / "verknuepft"
        ziel_ordner.mkdir(parents=True, exist_ok=True)
        dateiname = secure_filename(datei.filename)
        ziel_pfad = ziel_ordner / dateiname
        # Kein Überschreiben ohne Warnung
        if ziel_pfad.exists():
            basis = ziel_pfad.stem
            ziel_pfad = ziel_ordner / f"{basis}_{int(time.time())}.db"
        datei.save(str(ziel_pfad))
        name = request.form.get("name", "").strip() or ziel_pfad.stem
        erfolg, meldung = verknuepfe_datenbank(str(ziel_pfad), name)
        if erfolg:
            return jsonify({"erfolg": True, "meldung": meldung})
        else:
            ziel_pfad.unlink(missing_ok=True)
            return jsonify({"erfolg": False, "meldung": meldung}), 400

    # Option 2: Lokaler Pfad
    pfad = request.form.get("pfad", "").strip()
    name = request.form.get("name", "").strip()
    if not pfad:
        return jsonify({"erfolg": False, "meldung": "Kein Pfad angegeben."}), 400

    erfolg, meldung = verknuepfe_datenbank(pfad, name)
    status = 200 if erfolg else 400
    return jsonify({"erfolg": erfolg, "meldung": meldung}), status


@app.route("/api/db/trennen", methods=["POST"])
@anmeldung_erforderlich
def api_db_trennen():
    db_id = request.json.get("db_id")
    if db_id is None:
        return jsonify({"erfolg": False, "meldung": "db_id fehlt."}), 400
    erfolg, meldung = trenne_datenbank(int(db_id))
    return jsonify({"erfolg": erfolg, "meldung": meldung}), (200 if erfolg else 400)


@app.route("/api/db/importieren", methods=["POST"])
@anmeldung_erforderlich
def api_db_importieren():
    """Kopiert Inhalte einer externen DB in die Hauptdatenbank."""
    db_id = request.json.get("db_id")
    if db_id is None:
        return jsonify({"erfolg": False, "meldung": "db_id fehlt."}), 400
    from db_manager import hole_db_info
    from pathlib import Path
    info = hole_db_info(int(db_id))
    if not info:
        return jsonify({"erfolg": False, "meldung": "Datenbank nicht gefunden."}), 404
    erfolg, meldung = importiere_in_hauptdb(Path(info["pfad"]))
    return jsonify({"erfolg": erfolg, "meldung": meldung}), (200 if erfolg else 400)


# ---------------------------------------------------------------------------
# Sicherheits-Header
# ---------------------------------------------------------------------------

@app.after_request
def sicherheits_header(antwort):
    antwort.headers["X-Content-Type-Options"] = "nosniff"
    antwort.headers["X-Frame-Options"] = "DENY"
    antwort.headers["X-XSS-Protection"] = "1; mode=block"
    antwort.headers["Referrer-Policy"] = "no-referrer"
    # CSP: kein externes Laden erlaubt
    antwort.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "frame-ancestors 'none';"
    )
    return antwort


# ---------------------------------------------------------------------------
# Start
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    initialisiere_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
