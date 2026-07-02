"""
Testdaten für den Anwalts-Assistenten.

Enthält 5 realistische Fälle mit insgesamt 11 Schriftsätzen:
  2022-003  Richter ./. AutoHaus Bayern       (Kaufrecht, abgeschlossen)
  2023-007  Lange ./. Gruber                  (Mietrecht / Eigenbedarfskündigung)
  2023-011  BioFresh GmbH ./. LogiTrans AG    (Transportrecht)
  2024-002  Dr. Wagner ./. Kanzlei Stern      (Arbeitsrecht / fristlose Kündigung)
  2024-005  Hoffmann ./. Bauunternehmen Meier (Werkvertragsrecht / Baumängel)

Ausführen: python mock_daten.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from database import initialisiere_db, verbinde

# ---------------------------------------------------------------------------
# Fälle
# ---------------------------------------------------------------------------

FAELLE = [
    (
        "2022-003", "Thomas Richter", "AutoHaus Bayern GmbH",
        "AG München", "12 C 445/22", "Kaufrecht", "abgeschlossen",
        "Rückabwicklung Gebrauchtwagenkauf wegen verschwiegener Unfallschäden",
    ),
    (
        "2023-007", "Petra Lange", "Hans Gruber (Vermieter)",
        "AG Hamburg", "40a C 112/23", "Mietrecht", "aktiv",
        "Eigenbedarfskündigung – Verdacht auf Vorwandkündigung, soziale Härte",
    ),
    (
        "2023-011", "BioFresh GmbH", "LogiTrans AG",
        "LG Frankfurt", "3-08 O 88/23", "Transportrecht", "aktiv",
        "Schadensersatz nach verdorbenem Kühlguttransport (12 Paletten Molkerei)",
    ),
    (
        "2024-002", "Dr. Felix Wagner", "Kanzlei Stern & Partner",
        "LG Berlin", "95 O 34/24", "Arbeitsrecht", "aktiv",
        "Anfechtung fristlose Kündigung wegen gefälschter E-Mail-Beweise; Überstunden",
    ),
    (
        "2024-005", "Ingrid Hoffmann", "Bauunternehmen Meier GmbH",
        "LG Stuttgart", "17 O 201/24", "Werkvertragsrecht", "aktiv",
        "Baumängel Neubau: Fundamentrisse, Dachleckage, fehlender FI-Schutz",
    ),
]

# ---------------------------------------------------------------------------
# Schriftsätze  (fall_nummer, titel, datum, typ, autor, inhalt, zusammenfassung)
# ---------------------------------------------------------------------------

SCHRIFTSAETZE = [

    # ── 2022-003: Autohaus / Unfallwagen ──────────────────────────────────

    (
        "2022-003",
        "Klageschrift",
        "2022-04-10",
        "Klageschrift",
        "RA Bergmann",
        """\
Thomas Richter erwarb am 15.01.2022 beim AutoHaus Bayern GmbH einen VW Golf VII
(Bj. 2019, 28.000 km) zum Kaufpreis von 19.800 EUR. Der Verkäufer versicherte
ausdrücklich, das Fahrzeug sei unfallfrei.

Bei einer Routineinspektion am 10.03.2022 stellte die Werkstatt erhebliche
Unfallschäden fest: Totalschaden-Reparatur an Front und linker Fahrzeugseite,
geschätzte ursprüngliche Reparaturkosten ca. 11.000 EUR. Dies ergibt sich aus dem
DEKRA-Gutachten vom 25.03.2022 (Anlage K1).

Der Beklagten war dies bekannt: Aus den Fahrzeugdaten (Anlage K2) ergibt sich, dass
das Fahrzeug 2020 als Totalschaden eingestuft und durch das AutoHaus selbst repariert
wurde.

Die arglistige Täuschung (§ 123 BGB) berechtigt zur Anfechtung. Hilfsweise liegt ein
erheblicher Mangel vor, der zum Rücktritt berechtigt (§§ 437 Nr. 2, 323 BGB).

Anträge:
1. Rückzahlung Kaufpreis 19.800 EUR Zug-um-Zug gegen Rückgabe des Fahrzeugs
2. Erstattung Sachverständigenkosten 890 EUR
3. Nutzungsersatz wird anerkannt (0,3 % pro gefahrenem Monat)\
""",
        (
            "Anfechtung Kauf wegen verschwiegener Unfallhistorie (Totalschaden 2020). "
            "DEKRA-Gutachten bestätigt. Rückzahlung 19.800 EUR + Sachverständigenkosten 890 EUR."
        ),
    ),

    (
        "2022-003",
        "Klageerwiderung",
        "2022-05-20",
        "Klageerwiderung",
        "RA Dr. Klein",
        """\
Das AutoHaus Bayern GmbH bestreitet die Klage.

Zum Unfallschaden: Das Fahrzeug hatte einen Vorschaden, der dem Kläger bei
Vertragsschluss jedoch nicht verschwiegen wurde. Im Kaufvertrag findet sich der
Hinweis „Fahrzeug mit Vorschaden, fachgerecht repariert" (Anlage B1). Arglistige
Täuschung liegt daher nicht vor.

Zur Wertminderung: Das DEKRA-Gutachten überschätzt den Schaden. Ein Gegengutachten
(TÜV Süd, Anlage B2) stellt eine technisch einwandfreie Reparatur fest. Der
verbleibende merkantile Minderwert beträgt allenfalls 1.200 EUR.

Zur Anfechtungsfrist: Die Anfechtungsfrist gemäß § 124 BGB beträgt ein Jahr ab
Kenntnis. Der Kläger hätte den Schaden bei sorgfältiger Untersuchung vor dem Kauf
erkennen können.

Hilfsweise: Bei unterstelltem Rücktritt ist Nutzungsersatz für 28.000 Ursprungs-km
sowie weitere 2.100 km Eigennutzung anzurechnen.\
""",
        (
            "Beklagte: Hinweis auf Vorschaden im Kaufvertrag (Anlage B1). "
            "Gegengutachten TÜV: Reparatur einwandfrei, Minderwert nur 1.200 EUR. "
            "Anfechtungsfrist-Einwand. Nutzungsersatz-Gegenanspruch."
        ),
    ),

    (
        "2022-003",
        "Urteil AG München",
        "2022-11-08",
        "Urteil",
        "AG München",
        """\
URTEIL

In dem Rechtsstreit Richter ./. AutoHaus Bayern GmbH, Az. 12 C 445/22, erkennt das
Amtsgericht München für Recht:

1. Die Beklagte wird verurteilt, an den Kläger 20.375 EUR nebst Zinsen i.H.v.
   5 Prozentpunkten über dem Basiszinssatz seit 12.04.2022 zu zahlen, Zug-um-Zug
   gegen Rückgabe des VW Golf VII.
2. Die Beklagte trägt die Kosten des Verfahrens.
3. Das Urteil ist vorläufig vollstreckbar.

Begründung (Kurzfassung):
Die Klage ist vollumfänglich begründet. Das Gericht folgt dem DEKRA-Gutachten. Der
Hinweis „mit Vorschaden" im Kaufvertrag genügt nicht, um einen verschwiegenen
Totalschaden-Eintrag offenzulegen. Arglistige Täuschung gemäß § 123 BGB ist erwiesen.
Rückzahlung: 19.800 EUR. Sachverständigenkosten: 890 EUR. Nutzungsersatz (2.100 km,
6 Monate): 315 EUR wird aufgerechnet. Gesamtbetrag: 20.375 EUR.\
""",
        (
            "Urteil: Klage vollumfänglich erfolgreich. Beklagte zahlt 20.375 EUR Zug-um-Zug. "
            "Arglistige Täuschung bejaht. Nutzungsersatz 315 EUR aufgerechnet."
        ),
    ),

    # ── 2023-007: Eigenbedarfskündigung ───────────────────────────────────

    (
        "2023-007",
        "Widerspruch gegen Eigenbedarfskündigung",
        "2023-03-01",
        "Anwaltsschreiben",
        "RA Bergmann",
        """\
Wir zeigen die Vertretung von Frau Petra Lange an und legen das Kündigungsschreiben
des Vermieters Hans Gruber vom 20.02.2023 vor (Anlage M1).

Der Vermieter kündigt das seit 2015 bestehende Mietverhältnis über die Wohnung
Gartenweg 7, 20095 Hamburg (80 qm, 3 Zimmer, Miete 1.050 EUR/Monat) zum 31.08.2023
wegen Eigenbedarfs. Er gibt an, die Wohnung für seinen Sohn Max Gruber (24 Jahre,
Student) zu benötigen.

Unsere Mandantin widerspricht der Kündigung aus folgenden Gründen:

1. Vorwandkündigung: Im Haus befinden sich zwei weitere Leerwohnungen (EG links und
   2. OG rechts), die seit 6 bzw. 9 Monaten leer stehen. Es ist nicht
   nachvollziehbar, warum ausgerechnet die Wohnung unserer Mandantin benötigt wird.

2. Soziale Härte (§ 574 BGB): Unsere Mandantin ist 67 Jahre alt, leidet an einer
   Herzerkrankung und ist seit 8 Jahren in der Wohnung verwurzelt. Ein Umzug wäre
   gesundheitlich erheblich belastend (ärztliches Attest Anlage M2).\
""",
        (
            "Widerspruch Eigenbedarfskündigung: Sohn 24 J., Student. "
            "Vorwandverdacht: 2 Leerwohnungen im Haus (6 und 9 Monate leer). "
            "Soziale Härte: Mieterin 67 J., herzerkrankt, 8 Jahre Mietdauer."
        ),
    ),

    (
        "2023-007",
        "Klageerwiderung im Räumungsverfahren",
        "2023-09-15",
        "Klageerwiderung",
        "RA Bergmann",
        """\
In dem Räumungsverfahren AG Hamburg 40a C 112/23 erwidern wir für unsere Mandantin:

Zum behaupteten Eigenbedarf:
Seit Ausspruch der Kündigung im Februar 2023 ist Max Gruber in eine der beiden
Leerwohnungen des Gebäudes (EG links) eingezogen — nicht in die Wohnung unserer
Mandantin. Dies belegt eindeutig: Der Eigenbedarf für die konkrete Wohnung war
vorgetäuscht. Wir legen die eidesstattliche Erklärung des Hausmeisters vor
(Anlage K3), der den Einzug von Max Gruber in EG links am 01.07.2023 bestätigt.

Schadensersatz gemäß § 280 BGB:
Da die Kündigung auf einer vorgetäuschten Bedarfssituation beruht, macht unsere
Mandantin Schadensersatz geltend:
- Anwaltskosten Abwehr: 1.850 EUR
- Ärztliche Behandlungskosten durch Stress: 620 EUR (Anlage K4)
- Entgangene Mietvorteile bei erzwungenem Umzug (hypothetisch): wird beziffert

Wir beantragen Klageabweisung sowie Widerklage auf Schadensersatz 2.470 EUR.\
""",
        (
            "Sohn Max Gruber ist in ANDERE Leerwohnung (EG links) eingezogen — "
            "Beweis für Vorwandkündigung (Hausmeister-Erklärung). "
            "Widerklage: Schadensersatz 2.470 EUR (Anwaltskosten + Arzt)."
        ),
    ),

    # ── 2023-011: Kühlguttransport ────────────────────────────────────────

    (
        "2023-011",
        "Klageschrift Transportschaden",
        "2023-06-12",
        "Klageschrift",
        "RA Bergmann",
        """\
Die BioFresh GmbH macht Schadensersatz wegen des Verderbens von Kühlgut geltend.

Sachverhalt:
Die Klägerin beauftragte die LogiTrans AG am 08.04.2023 mit dem Transport von 12
Paletten Bio-Molkereiprodukte (Gesamtwert 38.400 EUR) von München nach Hamburg,
Liefertermin 10.04.2023, 06:00 Uhr. Vereinbarte Transporttemperatur: 2–6 °C.

Das Fahrzeug kam erst am 11.04.2023 um 14:30 Uhr an (Verspätung: 32,5 Stunden).
Die Temperaturaufzeichnung (Anlage K4) zeigt: Zwischen München und Hannover stieg
die Temperatur auf 11 °C, nachdem eine Kühlaggregat-Alarmmeldung von der Fahrerin
ignoriert wurde.

Bei Warenannahme wurden 9 der 12 Paletten wegen Überschreitung der Kühlkette als
für den Verzehr ungeeignet erklärt (Veterinäramt Hamburg, Anlage K5).

Schadensersatz gemäß §§ 425, 429 HGB:
- Warenwert vernichtete Ware (9 Paletten): 28.800 EUR
- Vernichtungskosten: 3.200 EUR
- Entgangener Gewinn (Folgeauftrag Rewe, storniert): 8.500 EUR
- Gesamt: 40.500 EUR\
""",
        (
            "Transportschaden Kühlgut: 9/12 Paletten verdorben (38.400 EUR Warenwert). "
            "Temperatur stieg auf 11 °C wegen ignorierter Alarm­meldung, 32,5 h Verspätung. "
            "Forderung 40.500 EUR inkl. entgangenem Gewinn Rewe-Folgeauftrag."
        ),
    ),

    (
        "2023-011",
        "Vergleichsangebot",
        "2023-10-03",
        "Anwaltsschreiben",
        "RA Bergmann",
        """\
In der Sache BioFresh GmbH ./. LogiTrans AG unterbreiten wir folgenden
Vergleichsvorschlag:

Die Parteien einigen sich auf eine Zahlung von 31.000 EUR zur vollständigen
Erledigung aller Ansprüche aus dem Transportschaden vom 08.–11.04.2023.

Begründung der Reduktion gegenüber Klagesumme (40.500 EUR):
- Die Beklagte hat plausibel dargelegt, dass ein technischer Defekt am Kühlaggregat
  vorlag, der von der Fahrerin nicht schuldhaft übersehen werden musste (Hersteller-
  Servicebericht Anlage B5). Das Verschulden ist dadurch gemindert.
- Der entgangene Gewinn (8.500 EUR Rewe-Folgeauftrag) wäre schwer nachzuweisen.
- Unsere Mandantin legt Wert auf eine schnelle Lösung.

Frist zur Annahme: 31.10.2023.\
""",
        (
            "Vergleichsangebot 31.000 EUR (von 40.500 EUR Klage). "
            "Reduktion: technischer Defekt mindert Verschulden, Folgegewinn schwer beweisbar, "
            "Mandantin will schnelle Einigung."
        ),
    ),

    # ── 2024-002: Arbeitsrecht ────────────────────────────────────────────

    (
        "2024-002",
        "Kündigungsschutzklage",
        "2024-01-18",
        "Klageschrift",
        "RA Bergmann",
        """\
Dr. Felix Wagner (Kläger) war seit 01.03.2016 als Senior Associate bei der Kanzlei
Stern & Partner tätig (Bruttogehalt 8.400 EUR/Monat). Am 22.12.2023 erhielt er eine
außerordentliche fristlose Kündigung wegen angeblichen Geheimnisverrats.

Sachverhalt:
Der Arbeitgeber behauptet, der Kläger habe vertrauliche Mandantendaten an einen
Mitbewerber weitergegeben. Der Kläger bestreitet dies vollumfänglich.

Tatsächlich steht der Kündigungsausspruch in direktem Zusammenhang mit dem Umstand,
dass der Kläger am 15.11.2023 beim Arbeitgeber Überstundenausgleich für ca. 380
Stunden (Wert ca. 26.000 EUR) schriftlich geltend gemacht hatte.

Der behauptete Geheimnisverrat ist nicht nachgewiesen. Die angebliche E-Mail-
Kommunikation (Anlage B1 der Beklagten) ist nach forensischer Prüfung gefälscht
(IT-Gutachten Prof. Dr. Meier, TU München, Anlage K2).

Anträge:
1. Feststellung: Kündigung unwirksam (§ 626 BGB)
2. Weiterbeschäftigung bis Rechtskraft
3. Hilfsweise Abfindung: 8 Jahre × 0,5 Monatsgehalt × 8.400 EUR = 33.600 EUR
4. Überstundenausgleich: 26.000 EUR\
""",
        (
            "Fristlose Kündigung wegen Geheimnisverrat — IT-Gutachten TU München: "
            "E-Mail-Beweise sind Fälschungen. Verdacht: Racheakt für Überstundenforderung "
            "(380 Std., 26.000 EUR). Abfindung 33.600 EUR + Überstunden."
        ),
    ),

    (
        "2024-002",
        "Antrag einstweilige Verfügung Weiterbeschäftigung",
        "2024-02-05",
        "Schriftsatz",
        "RA Bergmann",
        """\
Wir beantragen den Erlass einer einstweiligen Verfügung auf Weiterbeschäftigung.

Verfügungsanspruch:
Die Unwirksamkeit der Kündigung ist überwiegend wahrscheinlich. Das IT-Forensik-
Gutachten (Prof. Dr. Meier, TU München, Anlage K3) stellt fest: Die im
Kündigungsschreiben zitierten E-Mails vom 01.–05.12.2023 wurden mit einer
manipulierten Absenderadresse erstellt. Die Metadaten weisen auf interne Erstellung
durch einen Mitarbeiter der Beklagten hin.

Verfügungsgrund:
Dr. Wagner ist seit 22.12.2023 freigestellt. Sein Spezialgebiet (M&A-
Transaktionsrecht) erfordert kontinuierliche Mandatspflege. Drei laufende Mandate
drohen zu verwaisen. Ein wirtschaftlich nicht wiedergutzumachender Schaden entsteht.

Dringlichkeit ist gegeben; die Zweimonatsfrist wurde eingehalten.\
""",
        (
            "Einstweilige Verfügung auf Weiterbeschäftigung. "
            "IT-Forensik: E-Mail-Metadaten beweisen interne Fälschung durch Beklagte. "
            "3 laufende M&A-Mandate gefährdet — irreparabler wirtschaftlicher Schaden."
        ),
    ),

    # ── 2024-005: Baumängel ───────────────────────────────────────────────

    (
        "2024-005",
        "Mängelanzeige und Fristsetzung",
        "2024-03-20",
        "Anwaltsschreiben",
        "RA Bergmann",
        """\
In Sachen Ingrid Hoffmann gegen Bauunternehmen Meier GmbH zeigen wir anwaltliche
Vertretung an.

Unsere Mandantin hat mit der Beklagten am 15.05.2023 einen Werkvertrag über den Neubau
eines Einfamilienhauses in Stuttgart-Vaihingen zum Pauschalpreis von 480.000 EUR
geschlossen. Abnahme erfolgte am 20.01.2024.

Folgende Mängel sind seit der Abnahme aufgetreten:

1. FUNDAMENT: Horizontale Risse im Kellergeschoss (Länge 4,2 m, Breite bis 3 mm).
   Feuchtigkeit dringt ein. Ursache laut Sachverständigem (Dipl.-Ing. Scholz,
   Anlage M1): fehlerhafte Außenabdichtung und zu geringer Bewehrungsanteil im
   Fundament.

2. DACH: Mehrere Dachziegel nicht fachgerecht verlegt. Bei starkem Regen dringt
   Wasser in den Dachboden ein (Schadensdokumentation Anlage M2, Fotos Anlage M3).

3. ELEKTROINSTALLATION: FI-Schutzschalter im Badezimmer fehlt — Verstoß gegen
   DIN VDE 0100-701 (Sicherheitsvorschrift).

Geschätzte Mängelbeseitigungskosten laut Gutachter: 67.000 EUR.
Nacherfüllungsfrist bis 30.04.2024.\
""",
        (
            "Baumängel nach Abnahme: Fundamentrisse (fehlerhafte Abdichtung + Bewehrung, "
            "67.000 EUR Beseitigungskosten), Dachleckage, fehlender FI-Schutz (DIN VDE). "
            "Frist Nacherfüllung bis 30.04.2024."
        ),
    ),

    (
        "2024-005",
        "Klage auf Kostenvorschuss",
        "2024-05-10",
        "Klageschrift",
        "RA Bergmann",
        """\
Die Nacherfüllungsfrist ist am 30.04.2024 ergebnislos verstrichen. Die Beklagte hat
mit Schreiben vom 25.04.2024 lediglich alle Mängel bestritten, ohne tätig zu werden.

Wir machen Kostenvorschuss für Selbstvornahme gemäß § 637 BGB geltend:

1. Fundamentabdichtung (Außen-Drainage + Injektionsverfahren):  41.000 EUR
2. Dachreparatur (Neueindeckung betroffener Bereich):           18.500 EUR
3. Elektro-Nachrüstung FI-Schutzschalter Bad:                     380 EUR
4. Sachverständigenkosten Dipl.-Ing. Scholz:                     3.200 EUR
   ─────────────────────────────────────────────────────────────────────
   Zwischensumme:                                               63.080 EUR

Zusätzlich: Minderung wegen merkantiler Wertminderung durch Fundamentschaden
(bleibende Beeinträchtigung der Bausubstanz): 15.000 EUR

Gesamtforderung: 78.080 EUR

Das vollständige Gutachten Dipl.-Ing. Scholz liegt als Anlage K1 vor.\
""",
        (
            "Klage § 637 BGB: Kostenvorschuss 63.080 EUR "
            "(Fundament 41 k, Dach 18,5 k, Elektro 380, Gutachten 3,2 k) "
            "+ Minderung 15.000 EUR = Gesamt 78.080 EUR. Nacherfüllung verweigert."
        ),
    ),
]


# ---------------------------------------------------------------------------
# Einfügen
# ---------------------------------------------------------------------------

def einfuegen():
    initialisiere_db()

    with verbinde() as conn:
        conn.executemany(
            """INSERT OR IGNORE INTO faelle
               (fall_nummer, mandant, gegner, gericht, aktenzeichen,
                rechtsgebiet, status, beschreibung)
               VALUES (?,?,?,?,?,?,?,?)""",
            FAELLE,
        )

        fall_ids = {
            row["fall_nummer"]: row["id"]
            for row in conn.execute("SELECT fall_nummer, id FROM faelle").fetchall()
        }

        for ss in SCHRIFTSAETZE:
            fall_nr = ss[0]
            conn.execute(
                """INSERT OR IGNORE INTO schriftsaetze
                   (fall_id, titel, datum, typ, autor, inhalt, zusammenfassung)
                   VALUES (?,?,?,?,?,?,?)""",
                (fall_ids[fall_nr],) + ss[1:],
            )

        conn.commit()

        n_faelle = conn.execute("SELECT COUNT(*) FROM faelle").fetchone()[0]
        n_ss = conn.execute("SELECT COUNT(*) FROM schriftsaetze").fetchone()[0]

    print(f"\nFertig: {n_faelle} Faelle, {n_ss} Schriftsaetze\n")
    print("Faelle:")
    for f in FAELLE:
        print(f"  {f[0]}  {f[5]:20s}  {f[1]} ./. {f[2]}")
    print()


if __name__ == "__main__":
    einfuegen()
