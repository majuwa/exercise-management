// Layout für Arbeitsblätter. Alles hier darf geändert werden.
// Bilder wie ein Schullogo einfach in diesen Ordner legen: #image("logo.png", width: 2cm)

#import "bausteine.typ": inhalt, linien, lies-daten

#let daten = lies-daten()
#let farbe = rgb("#1d4a3a")
#let niveau-namen = (G: "Niveau G", M: "Niveau M", E: "Niveau E")

#set document(title: daten.titel)
#set text(font: ("Helvetica Neue", "Arial", "Liberation Sans", "Libertinus Serif"), size: 12pt, lang: "de", hyphenate: false)
#set par(leading: 0.75em)

#for (i, blatt) in daten.blaetter.enumerate() {
  set page(
    paper: "a4",
    margin: (x: 2cm, top: 2.4cm, bottom: 2cm),
    header: [
      #set text(9pt)
      #daten.fach#if daten.klasse != "" [ · Klasse #daten.klasse] #h(1fr) #niveau-namen.at(blatt.niveau)
      #v(-6pt) #line(length: 100%, stroke: 0.6pt + farbe)
    ],
    footer: context align(center, text(8pt, counter(page).display())),
  )
  counter(page).update(1)

  text(17pt, weight: "bold", fill: farbe, daten.titel + if daten.loesungen { " – Lösungen" })
  if not daten.loesungen {
    v(2pt)
    grid(columns: (3fr, 1.3fr), column-gutter: 16pt,
      [Name: #box(width: 1fr, line(length: 100%, stroke: 0.5pt))],
      [Datum: #box(width: 1fr, line(length: 100%, stroke: 0.5pt))])
  }
  v(8pt)

  for (nr, a) in blatt.aufgaben.enumerate(start: 1) {
    block(above: 20pt, below: 9pt, sticky: true, text(13pt, weight: "bold")[Aufgabe #nr: #inhalt(a.titel)])
    if not daten.loesungen {
      if a.auftrag.len() > 0 { block(sticky: true, inhalt(a.auftrag)) }
      if a.zusatz.len() > 0 { block(sticky: true, inhalt(a.zusatz)) }
    }
    let teile = a.items.enumerate().map(((k, item)) => block(breakable: false, {
      set par(hanging-indent: if a.items.len() > 1 { 1.6em } else { 0pt })
      if a.items.len() > 1 { box(width: 1.6em, strong(numbering("a)", k + 1))) }
      if daten.loesungen {
        inhalt(item.loesung)
        if item.geprueft == false { text(9pt, fill: red.darken(20%))[ #h(4pt) Bitte prüfen: Ergebnis stimmt nicht.] }
      } else {
        inhalt(item.frage)
        linien(a.zeilen)
      }
    }))
    grid(columns: if a.kurz { (1fr, 1fr) } else { (1fr,) }, column-gutter: 1cm, row-gutter: 16pt, ..teile)
  }
  if i < daten.blaetter.len() - 1 { pagebreak() }
}
