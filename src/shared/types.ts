import { z } from 'zod'

export const NIVEAUS = ['G', 'M', 'E'] as const
export type Niveau = (typeof NIVEAUS)[number]
const niveau = z.enum(NIVEAUS)
const id = z.string().regex(/^[\w-]{1,120}$/)

// --- Bildungsplan ---

export const standardSchema = z.object({
  id: z.string(),
  nr: z.string(),
  gruppe: z.string().optional(),
  texte: z.partialRecord(niveau, z.string()),
  hinweise: z.partialRecord(niveau, z.string()).optional(),
  /** Nicht sicher gelesen: erst nach Bestätigung durch die Lehrkraft verwendbar. */
  unsicher: z.boolean().optional()
})
export type Standard = z.infer<typeof standardSchema>

export const bereichSchema = z.object({
  nr: z.string(),
  titel: z.string(),
  stufe: z.string(),
  url: z.string().optional(),
  standards: z.array(standardSchema)
})
export type Bereich = z.infer<typeof bereichSchema>

export const planSchema = z.object({
  id,
  code: z.string(),
  fach: z.string(),
  version: z.string(),
  quelle: z.string(),
  importiert: z.string(),
  bereiche: z.array(bereichSchema),
  meldungen: z.array(z.object({ ort: z.string(), text: z.string(), url: z.string().optional() }))
})
export type Bildungsplan = z.infer<typeof planSchema>

export interface FachEintrag {
  id: string
  code: string
  fach: string
  version: string
  url: string
  /** Falsch, wenn das Ministerium diese Fassung nur als PDF veröffentlicht. */
  lesbar: boolean
}

// --- Übungen ---

export const RECHTE = ['eigen', 'offen', 'verlag'] as const
export type Rechte = (typeof RECHTE)[number]

export const uebungSchema = z.object({
  id,
  name: z.string(),
  datei: z.string(),
  rechte: z.enum(RECHTE),
  fach: z.string(),
  klasse: z.string(),
  themen: z.array(z.string()),
  importiert: z.string(),
  teile: z.array(z.object({ titel: z.string(), text: z.string() }))
})
export type Uebung = z.infer<typeof uebungSchema>

// --- Arbeitsblatt ---

export const itemSchema = z.object({ f: z.string().trim().min(1), l: z.string().trim().min(1) })
export type Item = z.infer<typeof itemSchema>

const niveauTeil = z.object({ zusatz: z.string(), items: z.array(itemSchema).min(1).max(26) })

export const aufgabeSchema = z.object({
  titel: z.string().trim().min(1),
  auftrag: z.string(),
  /** Schreiblinien je Teilaufgabe, 0 bei kurzen Antworten. */
  zeilen: z.number().int().min(0).max(20),
  niveaus: z.partialRecord(niveau, niveauTeil)
})
export type Aufgabe = z.infer<typeof aufgabeSchema>

export const optionenSchema = z.object({
  schrift: z.number().min(9).max(18),
  niveauAnzeige: z.enum(['name', 'symbol', 'keine'])
})
export type Optionen = z.infer<typeof optionenSchema>

export const blattSchema = z.object({
  id,
  titel: z.string(),
  fach: z.string(),
  klasse: z.string(),
  niveaus: z.array(niveau).min(1),
  wunsch: z.string(),
  standards: z.array(z.object({ id: z.string(), bezug: z.string(), texte: z.partialRecord(niveau, z.string()) })),
  aufgaben: z.array(aufgabeSchema.extend({ geprueft: z.boolean() })),
  optionen: optionenSchema,
  erstellt: z.string(),
  geaendert: z.string()
})
export type Arbeitsblatt = z.infer<typeof blattSchema>

export const auswahlSchema = z.object({
  fach: z.string().max(200),
  klasse: z.string().max(20),
  niveaus: z.array(niveau).min(1),
  anzahl: z.number().int().min(1).max(10),
  wunsch: z.string().max(4000),
  standards: z.array(z.object({ plan: id, standard: z.string() })).min(1).max(20),
  uebungen: z.array(z.object({ id, teile: z.array(z.number().int().min(0)) })).max(20)
})
export type Auswahl = z.infer<typeof auswahlSchema>

// --- Anbieter und Kosten ---

export const ANBIETER = ['eden', 'openrouter'] as const
export type AnbieterId = (typeof ANBIETER)[number]

export const einstellungenSchema = z.object({
  ordner: z.string(),
  anbieter: z.enum(ANBIETER),
  modelle: z.object({ eden: z.string(), openrouter: z.string() }),
  /** Obergrenze je Kalendermonat in US-Dollar. */
  limit: z.number().min(0).max(1000)
})
export type Einstellungen = z.infer<typeof einstellungenSchema>

export interface Modell {
  id: string
  name: string
  /** US-Dollar je Token */
  preisEin: number
  preisAus: number
  /** Kleinste Denkstufe des Modells; fehlt, wenn es ohne Denkschritte antwortet. */
  denken?: string
}

export interface Vorschau {
  regeln: string
  anfrage: string
  /** Vollständiger Inhalt der Anfrage, so wie er gesendet wird. */
  roh: string
  tokensEin: number
  tokensAus: number
  kosten: number
  kostenMax: number
  restMonat: number
  imSpeicher: boolean
}

export interface Verbrauch {
  tokensEin: number
  tokensAus: number
  kosten: number
  /** Wahr, wenn der Anbieter die Kosten nicht genannt hat und sie berechnet sind. */
  geschaetzt: boolean
  ausSpeicher: boolean
}

export interface Status {
  einstellungen: Einstellungen
  schluessel: Record<AnbieterId, boolean>
  /** Falsch, wenn kein Schlüsselbund da ist und Schlüssel nur bis zum Beenden gelten. */
  schluesselDauerhaft: boolean
  verbrauchtMonat: number
}
