"""Lädt Fachpläne von bildungsplaene-bw.de im Wortlaut und findet Standards darin."""

import re
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urljoin

import httpx
from bs4 import BeautifulSoup, Tag
from pydantic import BaseModel, ValidationError

from .bedeutung import Bedeutung, Fortschritt
from .einstellungen import schreibe_json
from .modelle import NIVEAUS, Bereich, Bezug, Bildungsplan, Fehler, Meldung, Niveau, Standard
from .suche import rangfolge, verbinde
from .texte import txt

BASIS = "https://www.bildungsplaene-bw.de"
LISTE = BASIS + "/,Lde/BP2016BW_ALLG_SEK1"
Laden = Callable[[str], str]


class FachEintrag(BaseModel):
    id: str
    code: str
    fach: str
    version: str
    url: str
    lesbar: bool


def _suppe(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def _wortlaut(el: Tag | None) -> str:
    """Text eines Elements: ohne weiche Trennzeichen, Formeln als $LaTeX$."""
    if el is None:
        return ""
    aus = []
    for k in el.descendants:
        if isinstance(k, Tag):
            if k.name in ("br", "li", "p"):
                aus.append(" ")
        elif type(k).__name__ == "NavigableString":
            aus.append(str(k))
    t = re.sub(r"\\\((.+?)\\\)", lambda m: f"${m[1].strip()}$", "".join(aus).replace("\u00ad", ""), flags=re.DOTALL)
    return re.sub(r" ([,;.)])", r"\1", re.sub(r"\s+", " ", t)).strip()


def lies_faecher(html: str) -> list[FachEintrag]:
    aus: dict[str, FachEintrag] = {}
    for a in _suppe(html).select("a[href]"):
        href, titel = unquote(str(a["href"])), _wortlaut(a)
        m = re.search(r"SEK1_([A-Z0-9]+)(?:\.(V\d+)|\((V[\d.]+)\))?$", href)
        im_titel = re.search(r"\((V[\d.]+)\)", titel)
        version = (m[2] or m[3] or "V1") if m else (im_titel[1] if im_titel else "")
        nur_pdf = not m and re.search(r"/\d+$", href) and version
        if not titel or not (m or nur_pdf):
            continue
        fach = re.sub(r"\s+(?:–\s+)?(?:Überarbeitete Fassung\s+)?vom\s.*$", "", titel)
        code = m[1] if m else ""
        id_ = f"SEK1-{code or re.sub(r'[^A-Za-z]+', '', fach)}-{version}".replace(".", "_")[:120]
        aus[id_] = FachEintrag(id=id_, code=code or "–", fach=fach, version=version, url=urljoin(BASIS, href), lesbar=bool(m))
    return list(aus.values())


def lies_bereichslinks(html: str) -> list[dict[str, str]]:
    aus = {}
    for a in _suppe(html).select('a[href*="_IK_"]'):
        href = str(a["href"])
        m, stufe = re.match(r"(\d+(?:\.\d+)+)\s+(.+)$", _wortlaut(a)), re.search(r"_IK_([\d-]+)_", href)
        # Oberpunkte verweisen auf dieselbe Seite wie ihr erster Unterpunkt; der spätere Eintrag ist der genauere.
        if m and stufe:
            aus[href] = {"url": urljoin(BASIS, href), "nr": m[1], "titel": m[2], "stufe": stufe[1]}
    return list(aus.values())


def lies_bereichsseite(html: str) -> list[Standard]:
    """Seite eines Kompetenzbereichs in V1 oder V2."""
    aus: list[Standard] = []
    gruppe = None
    for tr in _suppe(html).select("table.tktable tr"):
        klassen = tr.get("class") or []
        zellen = tr.find_all("td", recursive=False)
        if "ITK_S1_ZEILE_SUBHEAD" in klassen:
            gruppe = _wortlaut(tr) or None
        elif "ITK_S1_ZEILE_TK_HINWEISE" in klassen:
            if aus:
                aus[-1].hinweise = {n: t for n, td in zip(NIVEAUS, zellen, strict=False) if (t := _wortlaut(td))}
        elif "ITK_S1_ZEILE_TK_SINGLE" in klassen:
            nr = tr.select_one(".teilkompetenzNumber")
            texte: dict[Niveau, str] = {}
            unsicher = len(zellen) < 3
            # Das Niveau folgt aus der Spalte. Die CSS-Klassen der Zellen sind auf der Website vereinzelt vertauscht.
            for n, td in zip(NIVEAUS, zellen, strict=False):
                if t := " ".join(x for e in td.select(".teilkompetenzText") if (x := _wortlaut(e))):
                    texte[n] = t
                kennung = str(td.get("data-bpid") or "")
                # Eine leere Zelle ohne Nummer heißt: auf diesem Niveau kein Standard. Mit Nummer fehlt der Text.
                unsicher |= bool((kennung and not kennung.endswith(f"_{n}")) or (n not in texte and td.select(".teilkompetenzNumber")) or td.select(".teilkompetenzText img"))
            aus.append(Standard(id=str(tr.get("data-bpid") or ""), nr=re.sub(r"[()\s]", "", nr.get_text()) if nr else "", texte=texte, gruppe=gruppe, unsicher=unsicher or None))
    return aus


def lies_v3(html: str, url: str) -> list[Bereich]:
    """Ganzer Fachplan auf einer Seite (V3.0)."""
    aus: list[Bereich] = []
    stufe, gruppe, bereich = "", None, None
    for el in _suppe(html).select("h4[id], h5[id], h6[id], tr"):
        if el.name != "tr":
            bereich = gruppe = None
            m = re.match(r"(3(?:\.\d+)+)\s+(.+)$", _wortlaut(el))
            if not m:
                continue
            if k := re.fullmatch(r"Klassen?\s+([\d/]+)", m[2]):
                stufe = k[1].replace("/", "-")
            else:
                bereich = Bereich(nr=m[1], titel=m[2], stufe=stufe, url=f"{url}#{m[1]}", standards=[])
                aus.append(bereich)
            continue
        klassen = el.get("class") or []
        if bereich is None:
            continue
        if "bp_allg_content_item_table_subhead_bpx" in klassen:
            gruppe = _wortlaut(el) or None
        if "bp_allg_content_item_table_item_bpx" not in klassen:
            continue
        nr, texte = "", {}
        for td in el.find_all("td", recursive=False):
            nummer = td.select_one(".text-number")
            m = re.search(r"\((\d+)\.?([GME](?:[/, ]*[GME])*)?\)", nummer.get_text() if nummer else "")
            if not m:
                continue
            nr = m[1]
            if inhalt := _wortlaut(td.select_one(".text-body")):
                texte |= dict.fromkeys(re.findall("[GME]", m[2]) if m[2] else NIVEAUS, inhalt)
        bereich.standards.append(Standard(id=f"{bereich.nr}({nr})", nr=nr, texte=texte, gruppe=gruppe, unsicher=bool(el.select(".text-body img")) or None))
    return [b for b in aus if b.standards]


def pruefe(bereiche: list[Bereich]) -> list[Meldung]:
    """Lückenlose Nummern, kein Standard ohne Text. Unklare Standards werden als unsicher markiert."""
    aus = []
    for b in bereiche:
        ort = txt("{nr} {titel} (Klasse {stufe})", nr=b.nr, titel=b.titel, stufe=b.stufe)
        if not b.standards:
            aus.append(Meldung(ort=ort, text=txt("Dieser Abschnitt enthält keine einzelnen Standards."), url=b.url))
        for i, s in enumerate(b.standards, 1):
            if s.nr != str(i):
                aus.append(Meldung(ort=ort, text=txt("Auf Platz {i} steht Standard ({nummer}). Möglicherweise fehlt etwas.", i=i, nummer=s.nr or '?'), url=b.url))
            if not s.nr or not s.texte:
                s.unsicher = True
            if s.unsicher:
                aus.append(Meldung(ort=ort, text=txt("Standard ({nummer}) ließ sich nicht vollständig lesen und wird nicht verwendet.", nummer=s.nr or '?'), url=b.url))
    return aus


def netz() -> Laden:
    """Holt Seiten von der Webseite des Bildungsplans."""
    http = httpx.Client(timeout=30, follow_redirects=True)

    def laden(url: str) -> str:
        try:
            r = http.get(url)
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise Fehler(txt("bildungsplaene-bw.de ist nicht erreichbar.")) from e
        return r.text

    return laden


def importiere(fach: FachEintrag, laden: Laden, pause: float = 0.3) -> Bildungsplan:
    if not fach.lesbar:
        raise Fehler(txt("{fach} ({version}) gibt es nur als PDF. Diese Fassung kann noch nicht eingelesen werden.", fach=fach.fach, version=fach.version))
    start = laden(fach.url)
    if fach.version in ("V1", "V2"):
        bereiche = []
        for link in lies_bereichslinks(start):
            time.sleep(pause)
            bereiche.append(Bereich(**link, standards=lies_bereichsseite(laden(link["url"]))))
    else:
        bereiche = lies_v3(start, fach.url)
    meldungen = pruefe(bereiche)
    bereiche = [b for b in bereiche if b.standards]
    if not bereiche:
        raise Fehler(txt("Auf der Seite zu {fach} ({version}) wurden keine Standards gefunden. Vielleicht wurde sie umgebaut.", fach=fach.fach, version=fach.version))
    return Bildungsplan(id=fach.id, code=fach.code, fach=fach.fach, version=fach.version, quelle=fach.url,
                        importiert=datetime.now(UTC).isoformat(), bereiche=bereiche, meldungen=meldungen)


# --- Gespeicherte Pläne ---

def _ordner(unterricht: Path) -> Path:
    return unterricht / "bildungsplan" / "importiert"


def speichere(plan: Bildungsplan, unterricht: Path) -> None:
    schreibe_json(_ordner(unterricht) / f"{plan.id}.json", plan.model_dump(exclude_none=True))


def lade(unterricht: Path) -> list[Bildungsplan]:
    aus = []
    for d in sorted(_ordner(unterricht).glob("*.json")):
        try:
            aus.append(Bildungsplan.model_validate_json(d.read_text("utf-8")))
        except ValidationError as e:
            raise Fehler(txt("{d} ist kein lesbarer Bildungsplan. Bitte neu laden.", d=d)) from e
    return aus


def waehle_plan(plaene: list[Bildungsplan], fach: str) -> Bildungsplan:
    f = fach.strip().lower()
    treffer = [p for p in plaene if f in (p.id.lower(), p.code.lower(), p.fach.lower())]
    if not treffer:
        raise Fehler(txt("Für „{fach}“ ist kein Bildungsplan geladen. Mit „uebung plan faecher“ siehst du die Kürzel, mit „uebung plan laden KÜRZEL“ lädst du einen.", fach=fach))
    if len(treffer) > 1:
        raise Fehler(txt("Für „{fach}“ sind mehrere Fassungen geladen: {fassungen}. Bitte eine davon als --fach angeben.", fach=fach, fassungen=', '.join(p.id for p in treffer)))
    return treffer[0]


def _passt(stufe: str, klasse: str) -> bool:
    zahlen = [int(z) for z in re.findall(r"\d+", stufe)]
    return not klasse.isdigit() or not zahlen or zahlen[0] <= int(klasse) <= zahlen[-1]


def _suchtext(s: Standard) -> str:
    return " ".join(dict.fromkeys(s.texte.values()))


def _bereich(plan: Bildungsplan) -> str:
    return f"plan:{plan.id}"


def gleiche_bedeutung_ab(plan: Bildungsplan, bedeutung: Bedeutung, fortschritt: Fortschritt) -> None:
    """Bereitet die Suche nach Bedeutung für alle Standards eines Plans vor."""
    bedeutung.gleiche_ab(_bereich(plan), [_suchtext(s) for b in plan.bereiche for s in b.standards], fortschritt)


def finde_standards(plan: Bildungsplan, frage: str, klasse: str, niveaus: list[Niveau], hoechstens: int = 3, bedeutung: Bedeutung | None = None) -> list[Bezug]:
    alle = [(b, s) for b in plan.bereiche if _passt(b.stufe, klasse) for s in b.standards
            if not s.unsicher and any(n in s.texte for n in niveaus)]
    texte = [_suchtext(s) for _, s in alle]
    rang = rangfolge(frage, texte)
    if bedeutung:
        rang = verbinde(rang, bedeutung.naehe(_bereich(plan), frage, texte))
    return [_bezug(*alle[i], niveaus) for i, w in rang[:hoechstens] if w >= rang[0][1] * 0.5]


def nenne_standards(plan: Bildungsplan, nummern: list[str], niveaus: list[Niveau]) -> list[Bezug]:
    """Von Hand genannte Standards, zum Beispiel „3.1.1 (16)“."""
    aus = []
    for nummer in nummern:
        m = re.fullmatch(r"\s*([\d.]+?)\s*\((\d+)\)\s*", nummer)
        s = next(((b, s) for b in plan.bereiche for s in b.standards if m and b.nr == m[1] and s.nr == m[2]), None)
        if s is None:
            raise Fehler(txt("Den Standard „{nummer}“ gibt es in {fach} ({version}) nicht. Schreibweise: 3.1.1 (16)", nummer=nummer, fach=plan.fach, version=plan.version))
        if s[1].unsicher:
            raise Fehler(txt("Der Standard „{nummer}“ ließ sich nicht sicher lesen und kann nicht verwendet werden.", nummer=nummer))
        b = _bezug(*s, niveaus)
        if not b.texte:
            raise Fehler(txt("Für „{nummer}“ gibt es auf {niveaus} keinen Standard.", nummer=nummer, niveaus=', '.join(niveaus)))
        aus.append(b)
    return aus


def _bezug(b: Bereich, s: Standard, niveaus: list[Niveau]) -> Bezug:
    return Bezug(bezug=f"{b.nr} ({s.nr})", texte={n: s.texte[n] for n in niveaus if n in s.texte})
