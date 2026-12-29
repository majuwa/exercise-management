// Layout für Arbeitsblätter und Klassenarbeiten. Alles hier darf geändert werden.
// Bilder wie ein Schullogo einfach in diesen Ordner legen: #image("logo.png", width: 2cm)

#import "bausteine.typ": inhalt, linien, lies-daten
#import "zeichnen.typ": abbildungen

#let daten = lies-daten()
#let farbe = rgb("#1d4a3a")
#let niveau-namen = (G: "Niveau G", M: "Niveau M", E: "Niveau E")

// None bei einem Arbeitsblatt. Sonst Arbeitszeit, Hilfsmittel und ob es Noten gibt.
#let arbeit = daten.arbeit
#let titel = if arbeit != none { "Klassenarbeit: " } + daten.titel
#let grau = luma(90)
#let bp(zahl) = [#zahl #if zahl == 1 [Punkt] else [Punkte]]

#set document(title: titel)
#set text(font: ("Helvetica Neue", "Arial", "Liberation Sans", "Libertinus Serif"), size: 12pt, lang: "de", hyphenate: false)
#set par(leading: 0.75em)

#for (i, blatt) in daten.blaetter.enumerate() {
  set page(
    paper: "a4",
    margin: (x: 2cm, top: 2.4cm, bottom: 2cm),
    header: [
      #set text(9pt)
      #daten.fach#if daten.klasse != "" [ · Klasse #daten.klasse] #h(1fr) #niveau-namen.at(blatt.niveau)#if daten.gruppe != "" [ · *Gruppe #daten.gruppe*]
      #v(-6pt) #line(length: 100%, stroke: 0.6pt + farbe)
    ],
    footer: context align(center, text(8pt, counter(page).display())),
  )
  counter(page).update(1)

  text(17pt, weight: "bold", fill: farbe, titel + if daten.loesungen { " – Lösungen" })
  if not daten.loesungen {
    v(2pt)
    grid(columns: (3fr, 1.3fr), column-gutter: 16pt,
      [Name: #box(width: 1fr, line(length: 100%, stroke: 0.5pt))],
      [Datum: #box(width: 1fr, line(length: 100%, stroke: 0.5pt))])
    if arbeit != none {
      v(4pt)
      block(width: 100%, stroke: 0.6pt + farbe, radius: 2pt, inset: 9pt, grid(columns: (1fr, auto), column-gutter: 16pt, align: (left + horizon, right + horizon),
        [Arbeitszeit: #arbeit.minuten Minuten #linebreak() Hilfsmittel: #arbeit.hilfsmittel],
        [Punkte: #box(width: 1.2cm, line(length: 100%, stroke: 0.5pt)) von #blatt.punkte #if arbeit.noten [#h(12pt) Note: #box(width: 1.2cm, line(length: 100%, stroke: 0.5pt))]]))
    }
  } else if arbeit != none and arbeit.noten {
    v(2pt)
    block(breakable: false, {
      [Notenschlüssel (#bp(blatt.punkte))]
      v(-4pt)
      table(columns: (auto,) + (1fr,) * 6, align: center, stroke: 0.5pt + luma(160), inset: 6pt,
        [Note], ..range(1, 7).map(n => strong(str(n))),
        [ab Punkten], ..blatt.grenzen, [darunter])
    })
  } else if arbeit != none { v(2pt); [Insgesamt #bp(blatt.punkte)] }
  v(8pt)

  for (nr, a) in blatt.aufgaben.enumerate(start: 1) {
    block(above: 20pt, below: 9pt, sticky: true, text(13pt, weight: "bold")[Aufgabe #nr: #inhalt(a.titel) #if arbeit != none { h(1fr); text(10pt, weight: "regular", fill: grau, if daten.loesungen { bp(a.punkte) } else [\_\_\_ / #bp(a.punkte)]) }])
    if not daten.loesungen {
      if a.auftrag.len() > 0 { block(sticky: true, inhalt(a.auftrag)) }
      if a.zusatz.len() > 0 { block(sticky: true, inhalt(a.zusatz)) }
      abbildungen(a)
    }
    let teile = a.items.enumerate().map(((k, item)) => block(breakable: false, {
      set par(hanging-indent: if a.items.len() > 1 { 1.6em } else { 0pt })
      if a.items.len() > 1 { box(width: 1.6em, strong(numbering("a)", k + 1))) }
      if daten.loesungen {
        inhalt(item.loesung)
        if item.geprueft == false { text(9pt, fill: red.darken(20%))[ #h(4pt) Bitte prüfen: Ergebnis stimmt nicht.] }
        if arbeit != none {
          text(9pt, fill: grau)[ #h(4pt) (#item.punkte P.#if item.bewertung.len() > 0 [: #inhalt(item.bewertung)])]
        }
      } else {
        inhalt(item.frage)
        // Bei nur einer Teilaufgabe stehen die Punkte schon neben dem Titel.
        if arbeit != none and a.items.len() > 1 { text(9pt, fill: grau)[ #h(4pt) (#item.punkte P.)] }
        linien(a.zeilen)
      }
    }))
    grid(columns: if a.kurz { (1fr, 1fr) } else { (1fr,) }, column-gutter: 1cm, row-gutter: 16pt, ..teile)
  }
  if not daten.loesungen and daten.woerter.len() > 0 {
    v(14pt)
    block(sticky: true, text(13pt, weight: "bold")[Wörter])
    table(columns: (auto, 1fr), stroke: 0.5pt + luma(160), inset: 6pt, ..daten.woerter.map(w => (strong(w.wort), inhalt(w.erklaerung))).flatten())
  }
  if not daten.loesungen and daten.checkliste.len() > 0 {
    v(14pt)
    block(breakable: false, {
      text(13pt, weight: "bold")[Checkliste]
      v(2pt)
      table(columns: (1fr, 2cm, 2.8cm), stroke: 0.5pt + luma(160), inset: 6pt, align: (left, center + horizon, center + horizon),
        [], [sicher], [noch üben], ..daten.checkliste.map(z => (inhalt(z), [☐], [☐])).flatten())
    })
  }
  if i < daten.blaetter.len() - 1 { pagebreak() }
}
