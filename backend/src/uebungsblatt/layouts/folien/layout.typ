// Aussehen der Folien im PDF. Maße und Seitenaufteilung kommen aus folien.py, damit PDF und PowerPoint übereinstimmen.

#import "bausteine.typ": inhalt, lies-daten

#let daten = lies-daten()
#let m = daten.masse
#let farbe = rgb("#1d4a3a")

#set document(title: daten.titel)
#set page(width: m.breite * 1cm, height: m.hoehe * 1cm, margin: 0cm)
#set text(font: ("Arial", "Helvetica Neue", "Liberation Sans", "Libertinus Serif"), size: m.schrift * 1pt, lang: "de", hyphenate: false)
#set par(leading: 0.5em)

#let feld(x, y, breite, hoehe, body) = place(top + left, dx: x * 1cm, dy: y * 1cm, block(width: breite * 1cm, height: hoehe * 1cm, body))
#let nutzbar = m.breite - 2 * m.rand

#for (nr, s) in daten.seiten.enumerate() {
  if nr > 0 { pagebreak() }
  // Leerer Inhalt, damit auch eine Seite aus lauter platzierten Teilen entsteht.
  box()
  if nr == 0 {
    feld(m.rand, 5.4, nutzbar, 4, align(bottom, text(48pt, weight: "bold", fill: farbe, inhalt(s.titel))))
    feld(m.rand, 10.4, nutzbar, 3, text(24pt, fill: rgb("#5f6b66"), s.untertitel))
    continue
  }
  feld(m.rand, 1.2, nutzbar, 2.4, align(horizon, text(36pt, weight: "bold", fill: farbe, inhalt(s.titel))))
  if s.spalten.len() == 0 {
    feld(m.rand, m.oben, nutzbar, m.innen, for z in s.zeilen {
      block(below: 0.85cm, par(hanging-indent: 1.2cm, { box(width: 1.2cm)[•]; inhalt(z) }))
    })
  } else {
    set text(m.klein * 1pt)
    let versatz = if s.zeilen.len() > 0 { m.anweisung } else { 0 }
    if versatz > 0 { feld(m.rand, m.oben, nutzbar, m.anweisung, for z in s.zeilen { inhalt(z) }) }
    for (i, sp) in s.spalten.enumerate() {
      if sp.zeilen.len() == 0 { continue }
      feld(m.rand + i * (s.spaltenbreite + m.abstand), m.oben + versatz, s.spaltenbreite, m.innen - versatz,
        block(width: 100%, height: 100%, fill: rgb("#e8f0ec"), inset: 0.6cm, {
          block(below: 0.8cm, strong(text(fill: farbe)[Niveau #sp.niveau]))
          for z in sp.zeilen { block(below: 0.8cm, inhalt(z)) }
        }))
    }
  }
}
