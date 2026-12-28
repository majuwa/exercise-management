// Hilfen für Layouts. Diese Datei muss normalerweise nicht geändert werden.

#let lies-daten() = json("daten.json")

// Kästchen für eine Lücke.
#let luecke = box(width: 1.7cm, height: 1.5em, baseline: 0.45em, stroke: 0.7pt, radius: 2pt)

// Schreiblinien
#let linien(anzahl) = if anzahl > 0 {
  v(4pt)
  for _ in range(anzahl) { block(above: 0pt, below: 0pt, height: 9mm, width: 100%, align(bottom, line(length: 100%, stroke: 0.4pt + luma(120)))) }
}

// Setzt Text mit Formeln und Lücken. Text gilt immer wörtlich.
#let inhalt(stuecke) = for s in stuecke {
  if s.art == "text" { s.wert.split("\n").map(z => [#z]).join(linebreak()) } else if s.art == "luecke" { luecke } else {
    // „bounds“ lässt hohen Formeln wie Brüchen ihren Platz in der Zeile.
    text(top-edge: "bounds", bottom-edge: "bounds", math.equation(math.display(eval(s.wert, mode: "math"))))
  }
}
