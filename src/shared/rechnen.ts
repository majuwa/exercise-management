import Fraction from 'fraction.js'

/** Liest einen einfachen Rechenausdruck (LaTeX oder Klartext). Gibt null zurück, sobald etwas unklar ist. */
function werte(quelle: string): Fraction | null {
  const s = quelle
    .replace(/\$/g, '')
    .replace(/\\left|\\right|\\,|\\;|\\!|\\ /g, '')
    .replace(/\{,\}/g, ',')
    .replace(/\\[dt]frac/g, '\\frac')
    .replace(/\\cdot|\\times|·|×/g, '*')
    .replace(/\\div|÷|:/g, '/')
    .replace(/[−–]/g, '-')
  const teile = s.match(/\\frac|\d+(?:[.,]\d+)?|[-+*/^(){}]|\S/g) ?? []
  let i = 0
  const nimm = (t: string) => (teile[i] === t ? (i++, true) : false)
  const muss = (t: string) => { if (!nimm(t)) throw new Error() }

  function summe(): Fraction {
    let w = produkt()
    for (;;) {
      if (nimm('+')) w = w.add(produkt())
      else if (nimm('-')) w = w.sub(produkt())
      else return w
    }
  }
  function produkt(): Fraction {
    let w = potenz()
    for (;;) {
      if (nimm('*')) w = w.mul(potenz())
      else if (nimm('/')) w = w.div(potenz())
      else return w
    }
  }
  function potenz(): Fraction {
    const minus = nimm('-')
    let w = atom()
    if (nimm('^')) {
      const klammer = nimm('{')
      const e = teile[i++] ?? ''
      if (!/^\d$/.test(e)) throw new Error()
      if (klammer) muss('}')
      let p = new Fraction(1)
      for (let k = 0; k < Number(e); k++) p = p.mul(w)
      w = p
    }
    return minus ? w.neg() : w
  }
  function bruch(): Fraction {
    muss('{'); const z = summe(); muss('}')
    muss('{'); const n = summe(); muss('}')
    return z.div(n)
  }
  function atom(): Fraction {
    if (nimm('(')) { const w = summe(); muss(')'); return w }
    if (nimm('\\frac')) return bruch()
    const t = teile[i] ?? ''
    if (!/^\d/.test(t)) throw new Error()
    i++
    // "1.000" ist im Deutschen eine Tausenderschreibweise: lieber nicht raten.
    if (t.includes('.')) throw new Error()
    const zahl = new Fraction(t.replace(',', '.'))
    // Gemischte Zahl, z. B. 1\frac{1}{2}
    if (!t.includes(',') && nimm('\\frac')) return zahl.add(bruch())
    return zahl
  }

  try {
    const w = summe()
    return i === teile.length ? w : null
  } catch {
    return null
  }
}

/**
 * Rechnet einfache Aufgaben nach. "falsch" kommt nur, wenn Aufgabe und Lösung eindeutig lesbar sind;
 * in allen anderen Fällen ist das Ergebnis null und die Lehrkraft prüft selbst.
 */
export function nachrechnen(frage: string, loesung: string): 'richtig' | 'falsch' | null {
  const f = frage.trim()
  const vergleich = f.split(/_{3,}/)
  if (vergleich.length === 2 && vergleich[1]!.replace(/\$/g, '').trim()) {
    const [a, b] = [werte(vergleich[0]!), werte(vergleich[1]!)]
    const zeichen = loesung.replace(/\$/g, '').replace(/\\lt/, '<').replace(/\\gt/, '>').trim()
    if (!a || !b || !/^[<>=]$/.test(zeichen)) return null
    const c = a.compare(b)
    return zeichen === (c < 0 ? '<' : c > 0 ? '>' : '=') ? 'richtig' : 'falsch'
  }
  const gleichung = vergleich[0]!.replace(/\$/g, '').trim()
  if (!gleichung.endsWith('=')) return null
  const soll = werte(gleichung.slice(0, -1))
  if (!soll) return null
  const teile = loesung.replace(/\$/g, '').split('=')
  const ist = werte(teile[teile.length - 1]!)
  if (!ist) return null
  return ist.equals(soll) ? 'richtig' : 'falsch'
}
