"""Zugang zu Eden AI und OpenRouter und die Anfrage selbst."""

import json
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any, get_args

import httpx
from pydantic import ValidationError

from .modelle import NIVEAUS, Anbieter, Arbeit, Aufgabe, Bezug, Fehler, FigurArt, Folie, Niveau
from .texte import txt

ANBIETER: dict[str, tuple[str, str]] = {
    "eden": ("Eden AI", "https://api.eu.edenai.run/v3"),
    "openrouter": ("OpenRouter", "https://openrouter.ai/api/v1"),
}

REGELN = """Du schreibst Übungsaufgaben für die Sekundarstufe I in Baden-Württemberg. Antworte nur mit JSON nach Schema, auf Deutsch (Fremdsprachenunterricht: Aufgabeninhalt in der Fremdsprache).
- Jede Aufgabe übt die genannten Standards. Niveaus: G grundlegend, M mittel, E erweitert; gleiche Aufgabe, passende Schwierigkeit.
- auftrag: gemeinsame Arbeitsanweisung für alle Niveaus. zusatz: nur was ein Niveau zusätzlich braucht (Hilfe, Text), sonst "".
- items: Teilaufgaben. f = Frage oder Term, l = vollständige, richtige Lösung. Keine Nummern oder Buchstaben davor.
- zeilen: Schreiblinien je Teilaufgabe, 0 bei kurzen Ergebnissen.
- Formeln als LaTeX zwischen $...$, Lücken als ___. Dezimalkomma in Formeln als {,}. Sonst reiner Text, kein Markdown.
- Vorlagen zeigen Art und Stil. Neue Zahlen, Namen und Kontexte verwenden, nichts abschreiben.
- Rechne jede Lösung nach. Nichts verlangen, was ein Bild braucht, das nicht da ist."""

OHNE_BILD = "Nichts verlangen, was ein Bild braucht, das nicht da ist."

REGELN_ZEICHNUNG = """Zeichnungen: Wo eine Zeichnung beim Verstehen hilft, trage sie in „zeichnungen“ ein; die App zeichnet sie zwischen Arbeitsanweisung und Teilaufgaben. nr = Nummer der Aufgabe in deiner Liste ab 1, niveau = für welches Niveau, höchstens eine je Aufgabe und Niveau. Werte dürfen die Lösung nicht verraten.
art, werte, namen:
- zahlenstrahl: [von, bis, Schritt, markierte Zahlen...], namen der Markierungen, z. B. "A"
- koordinaten: [x1, y1, x2, y2, ...], namen der Punkte
- geraden: [m1, b1, ...] für y = m·x + b, höchstens 3, namen der Geraden
- rechteck: [Breite, Höhe], namen = Beschriftung je Seite, z. B. "4 cm", "x"
- dreieck: [a, b, c] Seitenlängen, namen = Beschriftung von a, b, c
- kreis: [Radius], namen = [Beschriftung des Radius]
- bruch: [Zähler, Nenner] als geteilter Streifen mit gefärbten Teilen
- balken: [Höhen...], namen = je ein Name"""

REGELN_BILDER = """Bilder: Unter „Bilder“ stehen Bilder mit Kennung und Beschreibung, die die App neben eine Aufgabe druckt. Setze bei der Aufgabe, die das Bild braucht, bild auf die Kennung, sonst "". Jedes Bild höchstens einmal und nur, was die Beschreibung hergibt."""

REGELN_FOLIEN = """Du schreibst Folien für eine Unterrichtsstunde der Sekundarstufe I in Baden-Württemberg. Antworte nur mit JSON nach Schema, auf Deutsch (Fremdsprachenunterricht: Inhalt in der Fremdsprache).
- Ablauf: art "frage" (Einstieg, der neugierig macht), "erklaerung", "beispiel" (ein Schritt je Punkt), "aufgaben" (mindestens eine Folie), zuletzt "merke". Die Folien bauen aufeinander auf und passen zu den Standards.
- titel: kurz, ohne Formeln. punkte: 1 bis 5, je höchstens 90 Zeichen, für die Klasse formuliert.
- Nur bei "aufgaben": punkte ist eine kurze Arbeitsanweisung, aufgaben enthält 2 bis 4 kurze Aufgaben je Niveau (G grundlegend, M mittel, E erweitert). f = Frage oder Term, l = vollständige, richtige Lösung. Sonst ist aufgaben leer.
- Keine Lösungen auf Frage- und Aufgabenfolien; Lösungsfolien und Titelfolie entstehen von selbst.
- notiz: ein bis zwei Sätze für die Lehrkraft, z. B. Zeit, Sozialform, typische Fehler.
- Formeln als LaTeX zwischen $...$, Lücken als ___. Dezimalkomma in Formeln als {,}. Sonst reiner Text, kein Markdown, keine Aufzählungszeichen.
- Vorlagen zeigen Art und Stil. Neue Zahlen, Namen und Kontexte verwenden, nichts abschreiben.
- Rechne jede Lösung nach. Nichts verlangen, was ein Bild braucht."""


REGELN_ARBEIT = """Du schreibst eine Klassenarbeit für die Sekundarstufe I in Baden-Württemberg. Antworte nur mit JSON nach Schema, auf Deutsch (Fremdsprachenunterricht: Aufgabeninhalt in der Fremdsprache).
- titel: nur das Thema, sachlich, ohne das Wort Klassenarbeit.
- Die Aufgaben prüfen die genannten Standards. Niveaus: G grundlegend, M mittel, E erweitert; gleiche Aufgabe, passende Schwierigkeit, auf allen Niveaus gleich viele Punkte je Aufgabe.
- Vom Leichten zum Schweren: etwa 30 % der Punkte für Wiedergeben, 50 % für Anwenden, 20 % für Übertragen und Begründen.
- Jedes Niveau muss in der Arbeitszeit zu schaffen sein, Richtwert ein Punkt je zwei Minuten. Nur die genannten Hilfsmittel voraussetzen.
- auftrag: gemeinsame, eindeutige Arbeitsanweisung mit Operator (berechne, vergleiche, begründe). zusatz: nur was ein Niveau zusätzlich braucht (Angaben, Text), sonst "". Keine Tipps und keine Lösungshinweise.
- items: Teilaufgaben, die sich ohne das Ergebnis einer anderen lösen lassen. f = Frage oder Term, l = vollständige, richtige Lösung ohne Rechenweg, p = Punkte (ganze Zahl ab 1), b = wofür es die Punkte gibt, kurz, z. B. "Ansatz 1, Ergebnis 1", bei einem Punkt "". Keine Nummern, Buchstaben oder Punkte in f.
- zeilen: Schreiblinien je Teilaufgabe, genug für Rechenweg oder Antwort, 0 bei kurzen Ergebnissen.
- Formeln als LaTeX zwischen $...$, Lücken als ___. Dezimalkomma in Formeln als {,}. Sonst reiner Text, kein Markdown.
- Vorlagen zeigen Art und Stil. Neue Zahlen, Namen und Kontexte verwenden, nichts abschreiben.
- Rechne jede Lösung nach. Nichts verlangen, was ein Bild braucht, das nicht da ist."""


@dataclass
class Inhalt:
    fach: str
    klasse: str
    niveaus: list[Niveau]
    anzahl: int
    wunsch: str
    standards: list[Bezug]
    vorlagen: list[str] = field(default_factory=list)
    arbeit: Arbeit | None = None
    # Beschreibungen der Bilder, die verwendet werden dürfen, in der Reihenfolge B1, B2, …
    bilder: list[str] = field(default_factory=list)


def schreibe_kopf(fach: str, klasse: str, niveaus: list[Niveau], standards: list[Bezug]) -> list[str]:
    """Die Absätze, mit denen jede Anfrage beginnt."""
    kopf = ", ".join(filter(None, [fach, f"Klasse {klasse}" if klasse else ""]))
    aus = [f"{kopf}. Niveaus: {', '.join(niveaus)}."]
    if standards:
        aus.append("Standards:\n" + "\n".join(f"- {s.bezug}: {_nach_niveau(s.texte, niveaus)}" for s in standards))
    return aus


def schreibe_rahmen(a: Arbeit) -> str:
    return f"Arbeitszeit: {a.minuten} Minuten. Hilfsmittel: {a.hilfsmittel.strip() or 'keine'}."


def schreibe_anfrage(i: Inhalt, art: "Art | None" = None) -> str:
    aus = schreibe_kopf(i.fach, i.klasse, i.niveaus, i.standards)
    if i.vorlagen:
        aus.append("Vorlagen:\n" + "\n".join(f'"""\n{v}\n"""' for v in i.vorlagen))
    if i.bilder:
        aus.append("Bilder:\n" + "\n".join(f"B{k}: {t}" for k, t in enumerate(i.bilder, 1)))
    aus.append(f"Wunsch der Lehrkraft: {i.wunsch.strip()}")
    if i.arbeit:
        aus.append(schreibe_rahmen(i.arbeit))
    einzahl, mehrzahl = (art or BLATT).stueck
    aus.append(f"Erstelle genau 1 {einzahl}." if i.anzahl == 1 else f"Erstelle genau {i.anzahl} {mehrzahl}.")
    return "\n\n".join(aus)


def _nach_niveau(texte: dict[Niveau, str], niveaus: list[Niveau]) -> str:
    """Gleicher Wortlaut auf mehreren Niveaus wird nur einmal geschickt."""
    gruppen: dict[str, list[str]] = {}
    for n in niveaus:
        if t := texte.get(n):
            gruppen.setdefault(t, []).append(n)
    if len(gruppen) == 1 and len(next(iter(gruppen.values()))) == len(niveaus):
        return next(iter(gruppen))
    return " ".join(f"[{'/'.join(n)}] {t}" for t, n in gruppen.items())


def objekt(**p: Any) -> dict[str, Any]:
    return {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}


def schema(niveaus: list[Niveau], **je_item: Any) -> dict[str, Any]:
    text = {"type": "string"}
    teil = objekt(zusatz=text, items={"type": "array", "items": objekt(f=text, l=text, **je_item)})
    aufgabe = objekt(titel=text, auftrag=text, zeilen={"type": "integer"}, niveaus=objekt(**dict.fromkeys(niveaus, teil)))
    return objekt(titel=text, aufgaben={"type": "array", "items": aufgabe})


def schema_arbeit(niveaus: list[Niveau]) -> dict[str, Any]:
    return schema(niveaus, p={"type": "integer"}, b={"type": "string"})


def schema_folien(niveaus: list[Niveau]) -> dict[str, Any]:
    text = {"type": "string"}
    # Aufgaben als flache Liste, damit Folien ohne Aufgaben nur eine leere Liste kosten.
    aufgabe = objekt(niveau={"type": "string", "enum": list(niveaus)}, f=text, l=text)
    folie = objekt(art={"type": "string", "enum": ["frage", "erklaerung", "beispiel", "aufgaben", "merke"]}, titel=text,
                    punkte={"type": "array", "items": text}, aufgaben={"type": "array", "items": aufgabe}, notiz=text)
    return objekt(titel=text, folien={"type": "array", "items": folie})


def zeichnungsliste(niveaus: list[Niveau]) -> dict[str, Any]:
    zeichnung = objekt(nr={"type": "integer"}, niveau={"type": "string", "enum": list(niveaus)}, art={"type": "string", "enum": list(get_args(FigurArt))},
                       werte={"type": "array", "items": {"type": "number"}}, namen={"type": "array", "items": {"type": "string"}})
    return {"type": "array", "items": zeichnung}


def mit_zusaetzen(art: "Art", zeichnungen: bool, bilder: int) -> "Art":
    """Die Art mit Zeichnungen oder Bildern. Ohne beides bleibt sie unverändert, damit nichts mehr kostet."""
    if not zeichnungen and not bilder:
        return art
    regeln = art.regeln.replace(OHNE_BILD, "Nichts verlangen, was ein Bild braucht, das weder genannt noch gezeichnet ist.")
    regeln = "\n\n".join([regeln, *([REGELN_ZEICHNUNG] if zeichnungen else []), *([REGELN_BILDER] if bilder else [])])

    def schema_mit(niveaus: list[Niveau]) -> dict[str, Any]:
        s = art.schema(niveaus)
        felder = dict(s["properties"])
        if bilder:
            je = felder["aufgaben"]["items"]["properties"]
            aufgabe = objekt(**je, bild={"type": "string", "enum": ["", *(f"B{k}" for k in range(1, bilder + 1))]})
            felder["aufgaben"] = {"type": "array", "items": aufgabe}
        if zeichnungen:
            felder["zeichnungen"] = zeichnungsliste(niveaus)
        return objekt(**felder)

    def lies(roh: str, niveaus: list[Niveau], anzahl: int) -> tuple[str, list]:
        return art.lies(mit_figuren(roh) if zeichnungen else roh, niveaus, anzahl)

    je_zeichnung = 40 if zeichnungen else 0
    return replace(art, regeln=regeln, schema=schema_mit, lies=lies, eigener_schluessel=True,
                   laenge=lambda anzahl, niveaus: art.laenge(anzahl, niveaus) + anzahl * niveaus * je_zeichnung)


def mit_figuren(roh: str) -> str:
    """Hängt jede Zeichnung an ihre Aufgabe und ihr Niveau. Eine unbrauchbare macht die Aufgabe ungültig, denn ohne sie ist sie oft nicht lösbar."""
    daten = lies_objekt(roh)
    aufgaben, zeichnungen = daten.get("aufgaben"), daten.get("zeichnungen")
    if not isinstance(aufgaben, list) or not isinstance(zeichnungen, list):
        return roh
    # Fassungen nennen die Nummer jeder Aufgabe, sonst zählt die Reihenfolge.
    nach_nr = {a["nr"]: a for a in aufgaben if isinstance(a, dict) and type(a.get("nr")) is int}
    for z in zeichnungen:
        try:
            teil = (nach_nr[z["nr"]] if nach_nr else aufgaben[z["nr"] - 1])["niveaus"][z["niveau"]] if z["nr"] >= 1 else None
            if teil is not None:
                teil["figur"] = {"art": z.get("art"), "werte": z.get("werte"), "namen": z.get("namen") or []}
        except (KeyError, IndexError, TypeError):
            continue
    return json.dumps(daten, ensure_ascii=False)


def lies_objekt(roh: str) -> dict[str, Any]:
    """Das JSON-Objekt aus der Antwort, auch mit Text darum herum. Unlesbares ergibt ein leeres."""
    try:
        daten = json.loads(roh[roh.index("{"):roh.rindex("}") + 1])
    except ValueError:
        return {}
    return _ohne_steuerzeichen(daten) if isinstance(daten, dict) else {}


def _ohne_steuerzeichen(x: Any) -> Any:
    """Schreibt ein Modell in JSON „\\frac“ mit nur einem Strich, entsteht ein Steuerzeichen. Das wird zurückgeholt."""
    if isinstance(x, str):
        return re.sub(r"[\x00-\x08\x0b-\x1f]", "", x.replace("\x0c", "\\f").replace("\x08", "\\b"))
    if isinstance(x, list):
        return [_ohne_steuerzeichen(v) for v in x]
    return {k: _ohne_steuerzeichen(v) for k, v in x.items()} if isinstance(x, dict) else x


def _lies_json(roh: str, name: str) -> tuple[str, list]:
    """Titel und Liste aus der Antwort. Unlesbares ergibt eine leere Liste."""
    daten = lies_objekt(roh)
    titel, liste = daten.get("titel"), daten.get(name)
    return titel.strip() if isinstance(titel, str) else "", liste if isinstance(liste, list) else []


def lies_antwort(roh: str, niveaus: list[Niveau], anzahl: int) -> tuple[str, list[Aufgabe]]:
    """Prüft jede Aufgabe einzeln, weil sich nicht jeder Anbieter streng an das Schema hält."""
    titel, liste = _lies_json(roh, "aufgaben")
    aus = []
    for a in liste[:anzahl]:
        try:
            # Dateinamen kommen nie von der KI, nur eine Kennung wie B1, die erzeugen.py auflöst.
            kennung = a.get("bild", "") if isinstance(a, dict) else ""
            if isinstance(a, dict):
                a = {k: v for k, v in a.items() if k not in ("bild", "bildtext")}
            auf = Aufgabe.model_validate(a)
            auf.bildtext = kennung if isinstance(kennung, str) else ""
        except ValidationError:
            continue
        if all(n in auf.niveaus for n in niveaus):
            auf.niveaus = {n: auf.niveaus[n] for n in NIVEAUS if n in niveaus}
            aus.append(auf)
    return titel, aus


def lies_arbeit(roh: str, niveaus: list[Niveau], anzahl: int) -> tuple[str, list[Aufgabe]]:
    """Wie lies_antwort. Eine Aufgabe ohne Punkte ist für eine Klassenarbeit nicht brauchbar."""
    titel, aufgaben = lies_antwort(roh, niveaus, anzahl)
    # Das Wort setzt das Layout davor.
    titel = re.sub(r"^Klassenarbeit\b[\s:–-]*", "", titel)
    return titel, [a for a in aufgaben if all(i.p for t in a.niveaus.values() for i in t.items)]


def lies_folien(roh: str, niveaus: list[Niveau], anzahl: int) -> tuple[str, list[Folie]]:
    """Prüft jede Folie einzeln, wie lies_antwort."""
    titel, liste = _lies_json(roh, "folien")
    aus = []
    for f in liste[:anzahl]:
        try:
            je_niveau = {n: [{"f": a["f"], "l": a["l"]} for a in f["aufgaben"] if a["niveau"] == n] for n in niveaus} if f["art"] == "aufgaben" else {}
            aus.append(Folie.model_validate({**f, "aufgaben": je_niveau}))
        except (ValidationError, KeyError, TypeError):
            continue
    return titel, aus


@dataclass(frozen=True)
class Art:
    """Was entstehen soll: Arbeitsblatt, Klassenarbeit, Folien oder die Prüfung davon (siehe pruefung.py)."""

    name: str
    regeln: str
    schema: Callable[[list[Niveau]], dict[str, Any]]
    lies: Callable[[str, list[Niveau], int], tuple[str, list]]
    stueck: tuple[str, str]
    # Erwartete Token der Antwort bei dieser Anzahl und so vielen Niveaus
    laenge: Callable[[int, int], int]
    # True: Regeln und Schema gehören zum Schlüssel des Zwischenspeichers, weil gleiche Anfragen sonst verwechselt würden.
    eigener_schluessel: bool = False


BLATT = Art("arbeitsblatt", REGELN, schema, lies_antwort, ("Aufgabe", "Aufgaben"), lambda anzahl, niveaus: 40 + anzahl * (60 + niveaus * 120))
KLASSENARBEIT = Art("klassenarbeit", REGELN_ARBEIT, schema_arbeit, lies_arbeit, ("Aufgabe", "Aufgaben"), lambda anzahl, niveaus: 40 + anzahl * (70 + niveaus * 190))
FOLIEN = Art("folien", REGELN_FOLIEN, schema_folien, lies_folien, ("Folie", "Folien"), lambda anzahl, niveaus: 40 + anzahl * 150 + niveaus * 250)


@dataclass
class Modell:
    id: str
    preis_ein: float
    preis_aus: float
    denken: str | None = None


@dataclass
class Antwort:
    text: str
    ein: int
    aus: int
    kosten: float
    geschaetzt: bool


def schaetze(anfrage: str, art: Art, anzahl: int, niveaus: list[Niveau], m: Modell) -> tuple[int, int, float, float]:
    """(Token hinein, Ausgabegrenze, erwartete Kosten, höchste Kosten)"""
    ein = math.ceil((len(art.regeln) + len(anfrage) + len(json.dumps(art.schema(niveaus)))) / 3)
    aus = art.laenge(anzahl, len(niveaus))
    grenze = 500 + aus * 3 + (4000 if m.denken else 0)
    erwartet = aus + (800 if m.denken else 0)
    return ein, grenze, ein * m.preis_ein + erwartet * m.preis_aus, ein * m.preis_ein + grenze * m.preis_aus


class Zugang:
    def __init__(self, anbieter: Anbieter, schluessel: str = "", basis: str | None = None, transport: httpx.BaseTransport | None = None):
        self.anbieter = anbieter
        self.name, standard = ANBIETER[anbieter]
        self._basis = basis or standard
        self._http = httpx.Client(timeout=180, transport=transport)
        self._schluessel = schluessel
        self._modelle: list[Modell] | None = None

    def modelle(self) -> list[Modell]:
        if self._modelle is None:
            self._modelle = self._lade_modelle()
        return self._modelle

    def _lade_modelle(self) -> list[Modell]:
        try:
            r = self._http.get(f"{self._basis}/models", timeout=30)
        except httpx.HTTPError as e:
            raise Fehler(txt("{name} ist nicht erreichbar. Bitte die Internetverbindung prüfen.", name=self.name)) from e
        if r.status_code != 200:
            raise Fehler(txt("{name} liefert keine Modellliste (Fehler {status}).", name=self.name, status=r.status_code))
        lies = _aus_eden if self.anbieter == "eden" else _aus_openrouter
        return sorted((m for d in r.json()["data"] if (m := lies(d)) and m.preis_ein >= 0 and m.preis_aus > 0), key=lambda m: m.preis_aus)

    def frage(self, modell: Modell, anfrage: str, art: Art, niveaus: list[Niveau], max_tokens: int) -> Antwort:
        koerper: dict[str, Any] = {
            "model": modell.id,
            "messages": [{"role": "system", "content": art.regeln}, {"role": "user", "content": anfrage}],
            "response_format": {"type": "json_schema", "json_schema": {"name": art.name, "strict": True, "schema": art.schema(niveaus)}},
            "max_tokens": max_tokens,
        }
        if self.anbieter == "openrouter":
            koerper |= {"provider": {"data_collection": "deny", "require_parameters": True}, "usage": {"include": True}}
            if modell.denken:
                koerper["reasoning"] = {"effort": modell.denken}
        elif modell.denken:
            koerper["reasoning_effort"] = modell.denken
        try:
            r = self._http.post(f"{self._basis}/chat/completions", json=koerper, headers={"Authorization": f"Bearer {self._schluessel}"})
        except httpx.HTTPError as e:
            raise Fehler(txt("{name} ist nicht erreichbar. Bitte die Internetverbindung prüfen.", name=self.name)) from e
        if r.status_code != 200:
            raise Fehler(self._fehlertext(r.status_code, modell.id))
        d = r.json()
        v = d.get("usage") or {}
        ein, aus = int(v.get("prompt_tokens") or 0), int(v.get("completion_tokens") or 0)
        genannt = v.get("cost", d.get("cost"))
        text = ((d.get("choices") or [{}])[0].get("message") or {}).get("content")
        bekannt = isinstance(genannt, (int, float))
        return Antwort(text if isinstance(text, str) else "", ein, aus, float(genannt) if bekannt else ein * modell.preis_ein + aus * modell.preis_aus, not bekannt)

    def _fehlertext(self, status: int, modell: str) -> str:
        return {
            401: txt("{name} hat den Schlüssel nicht angenommen.", name=self.name),
            402: txt("Das Guthaben bei {name} reicht nicht aus.", name=self.name),
            403: txt("{name} hat den Schlüssel nicht angenommen.", name=self.name),
            404: txt("{name} kann „{modell}“ mit den Datenschutzvorgaben nicht anbieten. Bitte ein anderes Modell wählen.", name=self.name, modell=modell),
            429: txt("{name} ist gerade überlastet. Bitte in einer Minute noch einmal versuchen.", name=self.name),
            451: txt("Das Modell „{modell}“ ist in der EU nicht verfügbar. Bitte ein anderes Modell wählen.", modell=modell),
        }.get(status, txt("{name} meldet einen Fehler ({status}). Bitte später noch einmal versuchen.", name=self.name, status=status))


def _kleinste(stufen: Any) -> str | None:
    return next((s for s in ("none", "minimal", "low", "medium", "high") if s in (stufen or [])), None)


def _aus_eden(m: dict) -> Modell | None:
    def eu(x: dict) -> bool:
        return any(r.get("code") == "eu" for r in x.get("regions") or [])

    kann = m.get("capabilities") or {}
    if m.get("mode") != "chat" or not kann.get("supports_response_schema") or not eu(m):
        return None
    # Der Preis kann je Region abweichen. Der höchste EU-Preis hält Schätzung und Monatsgrenze auf der sicheren Seite.
    preise = [e["pricing"] for e in m.get("endpoints") or [] if eu(e) and e.get("pricing")] or [m.get("pricing") or {}]
    ein, aus = (max(float(p.get(f) or 0) for p in preise) for f in ("input_cost_per_token", "output_cost_per_token"))
    return Modell(m["id"], ein, aus, _kleinste((m.get("reasoning") or {}).get("supported_efforts")) if kann.get("supports_reasoning") else None)


def _aus_openrouter(m: dict) -> Modell | None:
    kann = m.get("supported_parameters") or []
    # Varianten wie „:batch“ sind billiger, beantworten aber keine einzelnen Anfragen.
    wege = m.get("endpoints") or []
    if "structured_outputs" not in kann or (wege and not any(w.endswith("/chat/completions") for w in wege)):
        return None
    denken = (_kleinste((m.get("reasoning") or {}).get("supported_efforts")) or "low") if "reasoning" in kann else None
    p = m.get("pricing") or {}
    return Modell(m["id"], float(p.get("prompt") or -1), float(p.get("completion") or 0), denken)
