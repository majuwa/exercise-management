import re

import pytest
import typst
from conftest import FIXTURES

from uebungsblatt import bildungsplan as bp
from uebungsblatt.formeln import latex_nach_omml, latex_nach_text, latex_nach_typst, omml_nach_latex
from uebungsblatt.ki import BLATT, Zugang
from uebungsblatt.modelle import Fehler
from uebungsblatt.rechnen import nachrechnen
from uebungsblatt.suche import rangfolge


def html(n):
    return (FIXTURES / n).read_text("utf-8")


# --- Bildungsplan, gegen Auszüge der echten Website ---

def test_mathematik_im_wortlaut():
    s = bp.lies_bereichsseite(html("m-v2-bereich.html"))
    assert s[0].texte == {
        "G": "die Prinzipien des dezimalen Stellenwertsystems beschreiben",
        "M": "die Prinzipien des dezimalen Stellenwertsystems im Vergleich zum römischen Zahlensystem beschreiben",
        "E": "die Prinzipien des dezimalen Stellenwertsystems im Vergleich zu einem anderen Zahlensystem beschreiben"}
    assert s[2].texte["E"] == "Eigenschaften natürlicher Zahlen untersuchen (einfache Primzahlen erkennen, Primfaktoren bestimmen, die Teilbarkeitsregeln für 2, 3, 5, 6, 9, 10 anwenden)"
    assert s[7].texte == {"E": "den Betrag einer Zahl angeben"}
    assert s[0].gruppe == "Zahlbereiche erkunden"
    assert not any(x.unsicher for x in s)


def test_andere_fassungen():
    rev = bp.lies_bereichsseite(html("rev-v1-bereich.html"))
    assert rev[1].texte["G"] == "Ausdrucksformen für Klage, Trauer, Wut, Dank, Vertrauen und Bitte in den Psalmen beschreiben und kreativ gestalten"
    # Auf dieser Seite sind CSS-Klassen vertauscht; maßgeblich ist die Spalte.
    d = bp.lies_bereichsseite(html("d-v2-bereich.html"))[5].texte
    assert d["G"].endswith("– Reim, Vers, Strophe")
    assert d["E"].endswith("Dialog, Regieanweisung")
    bio = bp.lies_v3(html("bio-v3.html"), "https://x")
    assert [(b.nr, b.stufe, len(b.standards)) for b in bio] == [("3.1.1", "5-6", 7), ("3.1.2", "5-6", 8), ("3.3.1", "10", 2)]
    assert "G" not in bio[2].standards[0].texte
    assert bp.pruefe(bio) == []


def test_faecherliste():
    f = bp.lies_faecher(html("faecher.html"))
    assert [x.version for x in f if x.code == "BIO"] == ["V1", "V2", "V3.0"]
    assert "Englisch als erste Fremdsprache" in [x.fach for x in f if not x.lesbar]


def test_luecken_und_umbau_werden_gemeldet():
    kaputt = re.sub(r'<div class="teilkompetenzText">.*?</div>', "", html("m-v2-bereich.html"), count=1, flags=re.DOTALL)
    s = bp.lies_bereichsseite(kaputt)
    assert s[0].unsicher
    m = bp.pruefe([bp.Bereich(nr="3.1.1", titel="Zahl", stufe="5-6", standards=s[:1] + s[2:])])
    assert "nicht vollständig" in m[0].text
    assert "Auf Platz 2 steht Standard (3)" in m[1].text
    fach = bp.FachEintrag(id="M", code="M", fach="Mathematik", version="V2", url="https://x", lesbar=True)
    with pytest.raises(Fehler, match="keine Standards"):
        bp.importiere(fach, lambda _: "<p>neu</p>", 0)


def test_finde_standards():
    plan = bp.Bildungsplan(id="SEK1-M-V2", code="M", fach="Mathematik", version="V2", quelle="", importiert="",
                           bereiche=[bp.Bereich(nr="3.1.1", titel="Zahl", stufe="5-6", standards=bp.lies_bereichsseite(html("m-v2-bereich.html")))])
    treffer = bp.finde_standards(plan, "Bruchrechnung, Thema Fußball", "6", ["G"])
    assert treffer
    assert all(re.search("[Bb]r[uü]ch", t.texte["G"]) for t in treffer)
    assert bp.finde_standards(plan, "Bruchrechnung", "9", ["G"]) == []
    assert bp.nenne_standards(plan, ["3.1.1(8)"], ["G", "E"])[0].texte == {"E": "den Betrag einer Zahl angeben"}
    with pytest.raises(Fehler, match="keinen Standard"):
        bp.nenne_standards(plan, ["3.1.1 (8)"], ["G"])


# --- Suche ---

def test_suche_findet_verwandte_woerter():
    texte = ["Vokabeln: Schreibe die Wörter ab.", "Addiere die Brüche und kürze.", r"Berechne $\frac{1}{2}+\frac{1}{3}$", "Beschreibe das Fußballfeld."]
    assert {i for i, _ in rangfolge("Bruchrechnung", texte)} == {1, 2}
    assert rangfolge("Aufgabe über", texte) == []


# --- Formeln und Nachrechnen ---

@pytest.mark.parametrize("tex", [
    r"\frac{1}{2}+\frac{2{,}5}{4}=", r"{x}^{2}\cdot 3", r"\sqrt[3]{27}", r"\sqrt{16}", r"\left(\frac{1}{2}\right)^2", r"45^\circ", r"90^{\circ}",
    r"3 \text{ cm} \le x < 5", r"\frac12", r"2\frac{1}{3} : 6", r"x_{1,2} = \pm 3", r"\overline{AB} \parallel \overline{CD}", r"\{1; 2; 3\}", r"50\,\%", r"\left|x\right|", "a/b", "f(x)=3x-2"])
def test_formeln_lassen_sich_setzen(tex):
    assert typst.compile(f'#let s = {_typst_str(latex_nach_typst(tex))}\n#eval(s, mode: "math")'.encode()).startswith(b"%PDF")


@pytest.mark.parametrize("tex", [
    r"1\frac{1}{2}+\frac{2{,}5}{4}=", r"\sqrt[3]{27}", r"\sqrt{16}", r"{\left(\frac{1}{2}\right)}^{2}", r"\overline{AB}", r"\vec{a}", r"{x}_{1}^{2}", r"3\cdot 4\le x"])
def test_formeln_fuer_powerpoint_hin_und_zurueck(tex):
    assert omml_nach_latex(latex_nach_omml(tex)) == tex


@pytest.mark.parametrize(("tex", "text"), [
    (r"1\frac{1}{2}+\frac{x+1}{3}", "1 1/2 + (x + 1)/3"), (r"\left(\frac12\right)^2", "(1/2)²"), (r"\sqrt{16}=4", "√16 = 4"), (r"x_1^{n+1}", "x_1^(n + 1)"), (r"45^\circ", "45°")])
def test_formeln_als_text(tex, text):
    assert latex_nach_text(tex) == text


def _typst_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


@pytest.mark.parametrize("tex", [r"\input{x}", "#read(1)", r"\frac{1", r"\begin{matrix}1\end{matrix}", '"'])
def test_unbekannte_formeln_werden_abgelehnt(tex):
    for wandle in (latex_nach_typst, latex_nach_omml, latex_nach_text):
        with pytest.raises((ValueError, IndexError)):
            wandle(tex)


@pytest.mark.parametrize(("f", "l", "erg"), [
    (r"$\frac{3}{8}+\frac{1}{8}=$", r"$\frac{1}{2}$", True), (r"$\frac{3}{8}+\frac{1}{8}=$", r"$\frac{4}{16}$", False),
    (r"$1\frac{1}{2}+\frac{2}{3}=$ ___", r"$2\frac{1}{6}$", True), ("12 : 4 + 2 · 3 =", "9", True), (r"$2{,}5 \cdot 4 =$", "$10{,}5$", False),
    ("$(3-5)^2=$", "4", True), (r"$\frac{1}{2}$ ___ $\frac{3}{8}$", "<", False), ("$7 : 0 =$", "0", None), ("Wie viele Äpfel sind es?", "7", None),
    ("$x + 3 =$", "7", None), ("1.000 + 1 =", "1001", None), (r"$3 \cdot 4 =$", "12 cm", None)])
def test_nachrechnen(f, l, erg):
    assert nachrechnen(f, l) is erg


def test_openrouter_ohne_datensammler():
    import httpx
    gesehen = {}

    def antwort(r):
        import json
        gesehen.update(json.loads(r.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "x"}}], "usage": {"prompt_tokens": 1, "completion_tokens": 1, "cost": 0.0007}})

    from uebungsblatt.ki import Modell
    a = Zugang("openrouter", "k", transport=httpx.MockTransport(antwort)).frage(Modell("m", 1, 1, "low"), "x", BLATT, ["G"], 10)
    assert gesehen["provider"] == {"data_collection": "deny", "require_parameters": True}
    assert (a.kosten, a.geschaetzt) == (0.0007, False)
