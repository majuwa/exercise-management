// Zeichnet Zahlenstrahl, Koordinatensystem, Figuren, Bruchstreifen und Balkendiagramm aus Daten.
// Die App legt diese Datei bei jedem Layout dazu; sie muss nicht angepasst werden.

#let zahl(x) = {
  let r = calc.round(x, digits: 3)
  str(if r == calc.round(r) { int(calc.round(r)) } else { r }).replace(".", ",").replace("−", "-").replace("-", "−")
}
#let farben = (rgb("#1d4a3a"), rgb("#a33a2a"), rgb("#2a5a9a"))

// Ein Punkt der Zeichnung mit Beschriftung, deren Mitte bei (x, y) liegt.
#let schrift(x, y, inhalt) = place(top + left, dx: x - 1.5cm, dy: y - 0.3cm, box(width: 3cm, height: 0.6cm, align(center + horizon, text(9pt, inhalt))))
#let strecke(x1, y1, x2, y2, stil: 0.8pt + black) = place(top + left, line(start: (x1, y1), end: (x2, y2), stroke: stil))
#let punkt(x, y, farbe: black) = place(top + left, dx: x - 2.2pt, dy: y - 2.2pt, circle(radius: 2.2pt, fill: farbe))

#let zahlenstrahl(w, namen) = {
  let (von, bis, schritt) = (w.at(0), w.at(1), w.at(2))
  let breite = 14cm
  let x(v) = 0.4cm + (v - von) / (bis - von) * breite
  let n = int(calc.floor((bis - von) / schritt + 0.001))
  // Bei vielen Strichen nur jeden zweiten oder vierten beschriften.
  let jeder = if n > 20 { 4 } else if n > 10 { 2 } else { 1 }
  box(width: breite + 1.2cm, height: 1.9cm, {
    strecke(0cm, 1cm, breite + 1cm, 1cm)
    place(top + left, polygon(fill: black, (breite + 1.1cm, 1cm), (breite + 0.85cm, 0.9cm), (breite + 0.85cm, 1.1cm)))
    for k in range(n + 1) {
      let v = von + k * schritt
      strecke(x(v), 0.85cm, x(v), 1.15cm)
      if calc.rem(k, jeder) == 0 { schrift(x(v), 1.45cm, zahl(v)) }
    }
    for (k, v) in w.slice(3).enumerate() {
      punkt(x(v), 1cm, farbe: farben.at(1))
      schrift(x(v), 0.4cm, namen.at(k, default: ""))
    }
  })
}

#let achsen(w, namen, geraden) = {
  let (xs, ys) = if geraden { ((-5, 5), (-5, 5)) } else {
    let gerade = range(int(w.len() / 2))
    (gerade.map(k => w.at(2 * k)), gerade.map(k => w.at(2 * k + 1)))
  }
  let xmin = calc.floor(calc.min(0, ..xs) - 1)
  let xmax = calc.ceil(calc.max(0, ..xs) + 1)
  let ymin = calc.floor(calc.min(0, ..ys) - 1)
  let ymax = calc.ceil(calc.max(0, ..ys) + 1)
  let schritt = calc.max(1, int(calc.ceil(calc.max(xmax - xmin, ymax - ymin) / 12)))
  let e = 9cm / calc.max(xmax - xmin, ymax - ymin)
  let px(v) = 0.5cm + (v - xmin) * e
  let py(v) = 0.5cm + (ymax - v) * e
  box(width: (xmax - xmin) * e + 1cm, height: (ymax - ymin) * e + 1cm, {
    for v in range(xmin, xmax + 1) { if calc.rem(v, schritt) == 0 {
      strecke(px(v), py(ymin), px(v), py(ymax), stil: 0.4pt + luma(200))
      if v != 0 { schrift(px(v), py(0) + 0.28cm, zahl(v)) }
    } }
    for v in range(ymin, ymax + 1) { if calc.rem(v, schritt) == 0 {
      strecke(px(xmin), py(v), px(xmax), py(v), stil: 0.4pt + luma(200))
      if v != 0 { schrift(px(0) - 0.3cm, py(v), zahl(v)) }
    } }
    strecke(px(xmin), py(0), px(xmax), py(0))
    strecke(px(0), py(ymin), px(0), py(ymax))
    schrift(px(xmax) + 0.25cm, py(0), [_x_])
    schrift(px(0), py(ymax) - 0.25cm, [_y_])
    if geraden {
      for k in range(int(w.len() / 2)) {
        let (m, b) = (w.at(2 * k), w.at(2 * k + 1))
        // Der Teil der Geraden, der im Feld liegt.
        let (a, z) = (xmin, xmax)
        if m != 0 {
          let grenzen = ((ymin - b) / m, (ymax - b) / m)
          a = calc.max(a, calc.min(..grenzen))
          z = calc.min(z, calc.max(..grenzen))
        }
        if a < z and (m != 0 or (b >= ymin and b <= ymax)) {
          strecke(px(a), py(m * a + b), px(z), py(m * z + b), stil: 1.3pt + farben.at(k))
          schrift(px(z) - 0.3cm, py(m * z + b) + (if m < 0 { -0.3cm } else { 0.3cm }), text(fill: farben.at(k), namen.at(k, default: "")))
        }
      }
    } else {
      for k in range(xs.len()) {
        punkt(px(xs.at(k)), py(ys.at(k)), farbe: farben.at(1))
        schrift(px(xs.at(k)) + 0.25cm, py(ys.at(k)) - 0.28cm, namen.at(k, default: ""))
      }
    }
  })
}

#let rechteck(w, namen) = {
  // Sehr schmale Rechtecke bleiben erkennbar.
  let v = calc.clamp(w.at(0) / w.at(1), 0.25, 4)
  let (b, h) = if v > 1.6 { (7cm, 7cm / v) } else { (4cm * v, 4cm) }
  box(width: b + 3cm, height: h + 1.2cm, {
    place(top + left, dx: 0.5cm, dy: 0.2cm, rect(width: b, height: h, stroke: 1pt))
    schrift(0.5cm + b / 2, h + 0.55cm, namen.at(0, default: zahl(w.at(0))))
    place(top + left, dx: b + 0.65cm, dy: h / 2 - 0.1cm, text(9pt, namen.at(1, default: zahl(w.at(1)))))
  })
}

#let dreieck(w, namen) = {
  let (a, b, c) = (w.at(0), w.at(1), w.at(2))
  // A links unten, B rechts unten, C aus den Seitenlängen.
  let cx = (b * b + c * c - a * a) / (2 * c)
  let cy = calc.sqrt(calc.max(0, b * b - cx * cx))
  let links = calc.min(0, cx)
  let weite = calc.max(c, cx) - links
  let e = calc.min(7cm / weite, 4.5cm / calc.max(cy, 0.001))
  let p(x, y) = (1.2cm + (x - links) * e, 0.6cm + (cy - y) * e)
  let (A, B, C) = (p(0, 0), p(c, 0), p(cx, cy))
  let mitte = ((A.at(0) + B.at(0) + C.at(0)) / 3, (A.at(1) + B.at(1) + C.at(1)) / 3)
  let seite(P, Q, t) = {
    let (mx, my) = ((P.at(0) + Q.at(0)) / 2, (P.at(1) + Q.at(1)) / 2)
    let (dx, dy) = ((mx - mitte.at(0)).cm(), (my - mitte.at(1)).cm())
    let l = calc.max(calc.sqrt(dx * dx + dy * dy), 0.01)
    schrift(mx + dx / l * 0.45cm, my + dy / l * 0.35cm, t)
  }
  box(width: weite * e + 2.4cm, height: cy * e + 1.4cm, {
    place(top + left, polygon(stroke: 1pt, A, B, C))
    seite(B, C, namen.at(0, default: zahl(a)))
    seite(A, C, namen.at(1, default: zahl(b)))
    seite(A, B, namen.at(2, default: zahl(c)))
  })
}

#let kreis(w, namen) = box(width: 4.4cm, height: 4.4cm, {
  place(top + left, dx: 0.2cm, dy: 0.2cm, circle(radius: 2cm, stroke: 1pt))
  punkt(2.2cm, 2.2cm)
  strecke(2.2cm, 2.2cm, 4.2cm, 2.2cm)
  schrift(3.2cm, 1.9cm, namen.at(0, default: zahl(w.at(0))))
})

#let bruch(w) = {
  let (z, n) = (int(w.at(0)), int(w.at(1)))
  let b = 10cm / n
  box(width: 10cm, height: 1.2cm, {
    for k in range(n) { place(top + left, dx: k * b, rect(width: b, height: 1cm, stroke: 0.8pt, fill: if k < z { farben.at(0).lighten(55%) })) }
  })
}

#let balken(w, namen) = {
  let groesste = calc.max(..w)
  let b = calc.min(1.8cm, 13cm / w.len())
  box(width: w.len() * b + 0.4cm, height: 5.6cm, {
    for (k, v) in w.enumerate() {
      let h = v / groesste * 4.2cm
      place(top + left, dx: 0.2cm + k * b + 0.15 * b, dy: 4.7cm - h, rect(width: 0.7 * b, height: h, fill: farben.at(0).lighten(55%), stroke: 0.8pt))
      schrift(0.2cm + k * b + b / 2, 4.45cm - h, zahl(v))
      schrift(0.2cm + k * b + b / 2, 5.05cm, namen.at(k))
    }
    strecke(0cm, 4.7cm, w.len() * b + 0.4cm, 4.7cm)
  })
}

#let zeichne(f) = {
  set par(leading: 0.4em)
  let (w, n) = (f.werte, f.namen)
  if f.art == "zahlenstrahl" { zahlenstrahl(w, n) }
  else if f.art == "koordinaten" { achsen(w, n, false) }
  else if f.art == "geraden" { achsen(w, n, true) }
  else if f.art == "rechteck" { rechteck(w, n) }
  else if f.art == "dreieck" { dreieck(w, n) }
  else if f.art == "kreis" { kreis(w, n) }
  else if f.art == "bruch" { bruch(w) }
  else if f.art == "balken" { balken(w, n) }
}

// Ein Bild aus einer Vorlage, höchstens 11 × 6 cm.
#let bild(pfad) = context {
  let m = measure(image(pfad))
  let f = calc.min(1, 11cm / m.width, 6cm / m.height)
  image(pfad, width: m.width * f)
}

// Zeichnung und Bild einer Aufgabe
#let abbildungen(a) = {
  if a.bild != none { block(sticky: true, bild(a.bild)) }
  if a.figur != none { block(sticky: true, breakable: false, zeichne(a.figur)) }
}
