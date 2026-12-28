import { z } from 'zod'
import type { Aufgabe, Niveau } from '../../shared/types'
import { aufgabeSchema } from '../../shared/types'

export interface Inhalt {
  fach: string
  klasse: string
  niveaus: Niveau[]
  anzahl: number
  wunsch: string
  standards: { bezug: string; texte: Partial<Record<Niveau, string>> }[]
  vorlagen: string[]
  /** Nur beim Neuerzeugen einer einzelnen Aufgabe. */
  bisher?: Aufgabe
}

export const REGELN = `Du schreibst Übungsaufgaben für die Sekundarstufe I in Baden-Württemberg. Antworte nur mit JSON nach Schema, auf Deutsch (Fremdsprachenunterricht: Aufgabeninhalt in der Fremdsprache).
- Jede Aufgabe übt die genannten Standards. Niveaus: G grundlegend, M mittel, E erweitert; gleiche Aufgabe, passende Schwierigkeit.
- auftrag: gemeinsame Arbeitsanweisung für alle Niveaus. zusatz: nur was ein Niveau zusätzlich braucht (Hilfe, Text), sonst "".
- items: Teilaufgaben. f = Frage oder Term, l = vollständige, richtige Lösung. Keine Nummern oder Buchstaben davor.
- zeilen: Schreiblinien je Teilaufgabe, 0 bei kurzen Ergebnissen.
- Formeln als LaTeX zwischen $...$, Lücken als ___. Dezimalkomma in Formeln als {,}. Sonst reiner Text, kein Markdown.
- Vorlagen zeigen Art und Stil. Neue Zahlen, Namen und Kontexte verwenden, nichts abschreiben.
- Rechne jede Lösung nach. Nichts verlangen, was ein Bild braucht, das nicht da ist.`

export function schreibeAnfrage(i: Inhalt): string {
  const teile = [`${i.fach}, Klasse ${i.klasse}. Niveaus: ${i.niveaus.join(', ')}.`]
  teile.push('Standards:\n' + i.standards.map((s) => `- ${s.bezug}: ${nachNiveau(s.texte, i.niveaus)}`).join('\n'))
  if (i.vorlagen.length) teile.push('Vorlagen:\n' + i.vorlagen.map((v) => `"""\n${v}\n"""`).join('\n'))
  if (i.bisher) teile.push('Ersetze diese Aufgabe:\n' + JSON.stringify(i.bisher))
  teile.push(`Wunsch der Lehrkraft: ${i.wunsch.trim() || 'keine besonderen Vorgaben'}`)
  teile.push(i.anzahl === 1 ? 'Erstelle genau 1 Aufgabe.' : `Erstelle genau ${i.anzahl} Aufgaben.`)
  return teile.join('\n\n')
}

/** Gleicher Wortlaut auf mehreren Niveaus wird nur einmal geschickt. */
function nachNiveau(texte: Partial<Record<Niveau, string>>, niveaus: Niveau[]): string {
  const gruppen = new Map<string, Niveau[]>()
  for (const n of niveaus) {
    const t = texte[n]
    if (t) gruppen.set(t, [...(gruppen.get(t) ?? []), n])
  }
  if (gruppen.size === 1 && [...gruppen.values()][0]!.length === niveaus.length) return [...gruppen.keys()][0]!
  return [...gruppen].map(([t, n]) => `[${n.join('/')}] ${t}`).join(' ')
}

export function antwortSchema(niveaus: Niveau[]) {
  const text = { type: 'string' }
  const objekt = (properties: Record<string, unknown>) =>
    ({ type: 'object', properties, required: Object.keys(properties), additionalProperties: false })
  const teil = objekt({ zusatz: text, items: { type: 'array', items: objekt({ f: text, l: text }) } })
  return objekt({
    titel: text,
    aufgaben: {
      type: 'array',
      items: objekt({ titel: text, auftrag: text, zeilen: { type: 'integer' }, niveaus: objekt(Object.fromEntries(niveaus.map((n) => [n, teil]))) })
    }
  })
}

export interface Ergebnis { titel: string; aufgaben: Aufgabe[]; mangelhaft: number }

/** Prüft die Antwort lokal, weil sich nicht jeder Anbieter streng an das Schema hält. */
export function lesAntwort(roh: string, niveaus: Niveau[], anzahl: number): Ergebnis {
  const start = roh.indexOf('{')
  const ende = roh.lastIndexOf('}')
  let daten: unknown
  try {
    daten = JSON.parse(roh.slice(start, ende + 1))
  } catch {
    return { titel: '', aufgaben: [], mangelhaft: anzahl }
  }
  const huelle = z.object({ titel: z.string().catch(''), aufgaben: z.array(z.unknown()).catch([]) }).safeParse(daten)
  if (!huelle.success) return { titel: '', aufgaben: [], mangelhaft: anzahl }
  const aufgaben: Aufgabe[] = []
  for (const a of huelle.data.aufgaben.slice(0, anzahl)) {
    const p = aufgabeSchema.safeParse(a)
    if (p.success && niveaus.every((n) => p.data.niveaus[n])) {
      aufgaben.push({ ...p.data, niveaus: Object.fromEntries(niveaus.map((n) => [n, p.data.niveaus[n]])) })
    }
  }
  return { titel: huelle.data.titel, aufgaben, mangelhaft: anzahl - aufgaben.length }
}

/** Grobe Schätzung; deutscher Text mit Formeln braucht etwa ein Token je drei Zeichen. */
export const schaetzeTokens = (s: string) => Math.ceil(s.length / 3)

export function schaetzeAusgabe(anzahl: number, niveaus: number, denkt: boolean) {
  const erwartet = 40 + anzahl * (60 + niveaus * 120)
  return {
    erwartet: erwartet + (denkt ? 800 : 0),
    grenze: 500 + erwartet * 3 + (denkt ? 4000 : 0)
  }
}
