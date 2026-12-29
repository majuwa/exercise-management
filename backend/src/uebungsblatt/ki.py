"""Zugang zu Eden AI und OpenRouter und die Anfrage selbst."""

import json
import math
from dataclasses import dataclass, field
from typing import Any

import httpx
from pydantic import ValidationError

from .modelle import NIVEAUS, Anbieter, Aufgabe, Bezug, Fehler, Niveau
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


@dataclass
class Inhalt:
    fach: str
    klasse: str
    niveaus: list[Niveau]
    anzahl: int
    wunsch: str
    standards: list[Bezug]
    vorlagen: list[str] = field(default_factory=list)


def schreibe_anfrage(i: Inhalt) -> str:
    kopf = ", ".join(filter(None, [i.fach, f"Klasse {i.klasse}" if i.klasse else ""]))
    aus = [f"{kopf}. Niveaus: {', '.join(i.niveaus)}."]
    if i.standards:
        aus.append("Standards:\n" + "\n".join(f"- {s.bezug}: {_nach_niveau(s.texte, i.niveaus)}" for s in i.standards))
    if i.vorlagen:
        aus.append("Vorlagen:\n" + "\n".join(f'"""\n{v}\n"""' for v in i.vorlagen))
    aus.append(f"Wunsch der Lehrkraft: {i.wunsch.strip()}")
    aus.append("Erstelle genau 1 Aufgabe." if i.anzahl == 1 else f"Erstelle genau {i.anzahl} Aufgaben.")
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


def schema(niveaus: list[Niveau]) -> dict[str, Any]:
    def objekt(**p: Any) -> dict[str, Any]:
        return {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}

    text = {"type": "string"}
    teil = objekt(zusatz=text, items={"type": "array", "items": objekt(f=text, l=text)})
    aufgabe = objekt(titel=text, auftrag=text, zeilen={"type": "integer"}, niveaus=objekt(**dict.fromkeys(niveaus, teil)))
    return objekt(titel=text, aufgaben={"type": "array", "items": aufgabe})


def lies_antwort(roh: str, niveaus: list[Niveau], anzahl: int) -> tuple[str, list[Aufgabe]]:
    """Prüft jede Aufgabe einzeln, weil sich nicht jeder Anbieter streng an das Schema hält."""
    try:
        daten = json.loads(roh[roh.index("{"):roh.rindex("}") + 1])
    except ValueError:
        return "", []
    liste = daten.get("aufgaben") if isinstance(daten, dict) else None
    aus = []
    for a in liste[:anzahl] if isinstance(liste, list) else []:
        try:
            auf = Aufgabe.model_validate(a)
        except ValidationError:
            continue
        if all(n in auf.niveaus for n in niveaus):
            auf.niveaus = {n: auf.niveaus[n] for n in NIVEAUS if n in niveaus}
            aus.append(auf)
    titel = daten.get("titel") if isinstance(daten, dict) else ""
    return (titel.strip() if isinstance(titel, str) else ""), aus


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


def schaetze(anfrage: str, schema_: dict, anzahl: int, niveaus: int, m: Modell) -> tuple[int, int, float, float]:
    """(Token hinein, Ausgabegrenze, erwartete Kosten, höchste Kosten)"""
    ein = math.ceil((len(REGELN) + len(anfrage) + len(json.dumps(schema_))) / 3)
    aus = 40 + anzahl * (60 + niveaus * 120)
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

    def frage(self, modell: Modell, anfrage: str, schema_: dict, max_tokens: int) -> Antwort:
        koerper: dict[str, Any] = {
            "model": modell.id,
            "messages": [{"role": "system", "content": REGELN}, {"role": "user", "content": anfrage}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "arbeitsblatt", "strict": True, "schema": schema_}},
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
    if "structured_outputs" not in kann:
        return None
    denken = (_kleinste((m.get("reasoning") or {}).get("supported_efforts")) or "low") if "reasoning" in kann else None
    p = m.get("pricing") or {}
    return Modell(m["id"], float(p.get("prompt") or -1), float(p.get("completion") or 0), denken)
