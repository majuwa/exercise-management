import { mkdtempSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { mkdir } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { beforeEach, describe, expect, test } from 'vitest'
import { Dienst } from '../../src/main/dienst'
import { ladeModelle } from '../../src/main/ai/anbieter'
import { schreibeNeu } from '../../src/main/dateien'
import type { Auswahl, Bildungsplan } from '../../src/shared/types'
import { aufgabe, edenModelle, openrouterModelle } from '../hilfen'

const SCHLUESSEL = 'sk-geheim-12345'
let ordner: string, appDaten: string, dienst: Dienst
let gesendet: { url: string; init: RequestInit; body: any }[]
let antworten: (string | number | { text: string; cost?: number; ohneVerbrauch?: boolean })[]
let gedruckt: string[]

const plan: Bildungsplan = {
  id: 'SEK1-M-V2', code: 'M', fach: 'Mathematik', version: 'V2', quelle: 'https://x', importiert: '2026-12-28', meldungen: [],
  bereiche: [{
    nr: '3.1.1', titel: 'Zahl', stufe: '5-6', standards: [
      { id: 's1', nr: '1', texte: { G: 'Brüche mit gleichem Nenner addieren', M: 'Brüche addieren', E: 'Brüche addieren' } },
      { id: 's2', nr: '2', texte: { E: 'den Betrag einer Zahl angeben' } },
      { id: 's3', nr: '3', texte: {}, unsicher: true }
    ]
  }]
}
const auswahl = (a: Partial<Auswahl> = {}): Auswahl => ({
  fach: 'Mathematik', klasse: '6', niveaus: ['G', 'M', 'E'], anzahl: 2, wunsch: 'Thema Fußball', standards: [{ plan: plan.id, standard: 's1' }], uebungen: [], ...a
})
const blattText = (n: number) => JSON.stringify({ titel: 'Brüche', aufgaben: Array.from({ length: n }, (_, i) => aufgabe(`Aufgabe ${i}`)) })

const laden = (async (url: string, init: RequestInit = {}) => {
  if (url.endsWith('/models')) return Response.json(url.includes('eden') ? edenModelle : openrouterModelle)
  gesendet.push({ url, init, body: JSON.parse(String(init.body)) })
  const a = antworten.shift()
  if (a === undefined) throw new Error('offline')
  if (typeof a === 'number') return new Response('', { status: a })
  const [text, cost] = typeof a === 'string' ? [a, undefined] : [a.text, a.cost]
  if (typeof a === 'object' && a.ohneVerbrauch) return Response.json({ choices: [{ message: { content: text }, finish_reason: 'stop' }] })
  return Response.json({ choices: [{ message: { content: text }, finish_reason: 'stop' }], usage: { prompt_tokens: 1000, completion_tokens: 500, ...(cost ? { cost } : {}) } })
}) as typeof fetch

beforeEach(async () => {
  ordner = mkdtempSync(join(tmpdir(), 'unterricht-'))
  appDaten = mkdtempSync(join(tmpdir(), 'app-'))
  gesendet = []
  antworten = []
  gedruckt = []
  dienst = new Dienst({
    appDaten, standardOrdner: ordner, laden, katexCss: async () => '', pause: 0,
    drucken: async (html) => { gedruckt.push(html); return new TextEncoder().encode('%PDF') },
    tresor: { sicher: () => true, verschluesseln: (s) => Buffer.from([...s].reverse().join('')), entschluesseln: (b) => [...b.toString()].reverse().join('') }
  })
  await mkdir(join(ordner, 'bildungsplan', 'importiert'), { recursive: true })
  writeFileSync(join(ordner, 'bildungsplan', 'importiert', 'SEK1-M-V2.json'), JSON.stringify(plan))
  await dienst.schluesselSpeichern('eden', SCHLUESSEL)
  await dienst.schluesselSpeichern('openrouter', SCHLUESSEL)
})

describe('Anfrage', () => {
  test('Eden AI: EU-Adresse, Schema, kleinste Denkstufe', async () => {
    antworten = [blattText(2)]
    const { blatt, verbrauch } = await dienst.erzeugen(auswahl(), false)
    expect(gesendet[0]!.url).toBe('https://api.eu.edenai.run/v3/chat/completions')
    expect(gesendet[0]!.body).toMatchObject({ model: 'mistral-5-flash', reasoning_effort: 'low', response_format: { type: 'json_schema' } })
    expect(blatt.aufgaben).toHaveLength(2)
    expect(blatt.aufgaben.every((a) => !a.geprueft)).toBe(true)
    // Berechnet mit dem höheren EU-Preis aus der Modellliste.
    expect(verbrauch).toMatchObject({ tokensEin: 1000, tokensAus: 500, geschaetzt: true })
    expect(verbrauch.kosten).toBeCloseTo(1000 * 9.24e-8 + 500 * 2.64e-7, 9)
  })
  test('OpenRouter: nur Anbieter, die keine Daten sammeln; Kosten laut Antwort', async () => {
    await dienst.einstellungenSpeichern({ anbieter: 'openrouter' })
    antworten = [{ text: blattText(2), cost: 0.0007 }]
    const { verbrauch } = await dienst.erzeugen(auswahl(), false)
    expect(gesendet[0]!.url).toContain('openrouter.ai')
    expect(gesendet[0]!.body.provider).toEqual({ data_collection: 'deny', require_parameters: true })
    expect(verbrauch).toMatchObject({ kosten: 0.0007, geschaetzt: false })
  })
  test('Vorschau zeigt genau das, was gesendet wird, und bleibt klein', async () => {
    const v = await dienst.vorschau(auswahl(), false)
    antworten = [blattText(2)]
    await dienst.erzeugen(auswahl(), false)
    expect(JSON.parse(v.roh)).toEqual(gesendet[0]!.body)
    expect(gesendet[0]!.body.messages[1].content).toBe(v.anfrage)
    expect(v.tokensEin).toBeLessThan(2500)
    expect(v.anfrage).toContain('[G] Brüche mit gleichem Nenner addieren [M/E] Brüche addieren')
  })
  test('Fehler werden verständlich', async () => {
    for (const [code, text] of [[401, 'Schlüssel'], [402, 'Guthaben'], [451, 'in der EU nicht verfügbar']] as const) {
      antworten = [code]
      await expect(dienst.erzeugen(auswahl(), false)).rejects.toThrow(text)
    }
    await expect(dienst.erzeugen(auswahl(), false)).rejects.toThrow('nicht erreichbar')
  })
})

describe('Prüfung der Antwort', () => {
  test('fragt nur fehlende Aufgaben ein zweites Mal an', async () => {
    const ohneLoesung = aufgabe('kaputt')
    ohneLoesung.niveaus.M!.items[0]!.l = ' '
    antworten = [JSON.stringify({ titel: 'T', aufgaben: [aufgabe('gut'), ohneLoesung] }), blattText(1)]
    const { blatt } = await dienst.erzeugen(auswahl(), false)
    expect(gesendet[1]!.body.messages[1].content).toContain('genau 1 Aufgabe')
    expect(blatt.aufgaben.map((a) => a.titel)).toEqual(['gut', 'Aufgabe 0'])
  })
  test('wiederholt höchstens einmal und nennt dann das Problem', async () => {
    antworten = ['kein JSON', '{"titel":"x"}', blattText(2)]
    await expect(dienst.erzeugen(auswahl(), false)).rejects.toThrow('zweimal keine brauchbaren Aufgaben')
    expect(gesendet).toHaveLength(2)
  })
  test('behält brauchbare Aufgaben mit Hinweis', async () => {
    antworten = [blattText(1), 'nichts']
    const e = await dienst.erzeugen(auswahl(), false)
    expect(e.blatt.aufgaben).toHaveLength(1)
    expect(e.hinweis).toContain('Von 2 gewünschten Aufgaben waren 1 brauchbar')
  })
})

describe('Kosten', () => {
  test('gleiche Anfrage kommt aus dem Speicher, eine neue Variante nicht', async () => {
    antworten = [blattText(2), blattText(2)]
    await dienst.erzeugen(auswahl(), false)
    expect((await dienst.vorschau(auswahl(), false)).imSpeicher).toBe(true)
    expect((await dienst.erzeugen(auswahl(), false)).verbrauch).toMatchObject({ ausSpeicher: true, kosten: 0 })
    expect(gesendet).toHaveLength(1)
    await dienst.erzeugen(auswahl(), true)
    expect(gesendet).toHaveLength(2)
  })
  test('Monatsgrenze verhindert die Anfrage', async () => {
    await dienst.einstellungenSpeichern({ limit: 0.0001 })
    await expect(dienst.erzeugen(auswahl(), false)).rejects.toThrow('Es wurde nichts gesendet')
    expect(gesendet).toHaveLength(0)
  })
  test('zählt die Schätzung, wenn der Anbieter keinen Verbrauch nennt', async () => {
    antworten = [{ text: blattText(2), ohneVerbrauch: true }]
    const { kosten } = await dienst.vorschau(auswahl(), false)
    const { verbrauch } = await dienst.erzeugen(auswahl(), false)
    expect(kosten).toBeGreaterThan(0)
    expect(verbrauch).toMatchObject({ kosten, geschaetzt: true })
    expect((await dienst.status()).verbrauchtMonat).toBeCloseTo(kosten, 12)
  })
  test('zählt den laufenden Monat', async () => {
    antworten = [blattText(2)]
    const { verbrauch } = await dienst.erzeugen(auswahl(), false)
    expect((await dienst.status()).verbrauchtMonat).toBeCloseTo(verbrauch.kosten, 12)
  })
})

describe('Schutz', () => {
  test('Verlagsmaterial geht nie in eine Anfrage und ist die Voreinstellung', async () => {
    const u = await dienst.uebungImportieren(fileURLToPath(new URL('../fixtures/acht-aufgaben.pdf', import.meta.url)))
    expect(u.rechte).toBe('verlag')
    const a = auswahl({ uebungen: [{ id: u.id, teile: [1] }] })
    await expect(dienst.vorschau(a, false)).rejects.toThrow('Verlagsmaterial')
    await expect(dienst.erzeugen(a, false)).rejects.toThrow('Verlagsmaterial')
    expect(gesendet).toHaveLength(0)
    await dienst.uebungAendern(u.id, { rechte: 'eigen' })
    const { anfrage } = await dienst.vorschau(a, false)
    expect(anfrage).toContain('Runde 347')
    expect(anfrage).not.toContain('Teiler von 24')
  })
  test('Schlüssel stehen nirgends im Klartext', async () => {
    antworten = [blattText(2)]
    await dienst.erzeugen(auswahl(), false)
    expect(JSON.stringify(await dienst.status())).not.toContain(SCHLUESSEL)
    for (const d of readdirSync(appDaten, { recursive: true }) as string[]) {
      if (statSync(join(appDaten, d)).isFile()) expect(readFileSync(join(appDaten, d), 'utf8')).not.toContain(SCHLUESSEL)
    }
  })
  test('unbestätigte Standards und falsche Niveaus werden abgelehnt', async () => {
    await expect(dienst.vorschau(auswahl({ standards: [{ plan: plan.id, standard: 's3' }] }), false)).rejects.toThrow('noch nicht bestätigt')
    await expect(dienst.vorschau(auswahl({ niveaus: ['G'], standards: [{ plan: plan.id, standard: 's2' }] }), false)).rejects.toThrow('auf den gewählten Niveaus nicht')
    await dienst.standardBestaetigen(plan.id, 's3', { G: 'Zahlen ordnen' })
    expect((await dienst.vorschau(auswahl({ standards: [{ plan: plan.id, standard: 's3' }] }), false)).anfrage).toContain('Zahlen ordnen')
  })
  test('Übung: schnelle Änderungen bleiben beide erhalten, Entfernen lässt die Datei liegen', async () => {
    const u = await dienst.uebungImportieren(fileURLToPath(new URL('../fixtures/brueche.docx', import.meta.url)))
    await Promise.all([dienst.uebungAendern(u.id, { fach: 'Mathematik' }), dienst.uebungAendern(u.id, { klasse: '6' })])
    expect((await dienst.uebungen())[0]).toMatchObject({ fach: 'Mathematik', klasse: '6' })
    await dienst.uebungEntfernen(u.id)
    expect(await dienst.uebungen()).toEqual([])
    expect(readdirSync(join(ordner, 'vorlagen'))).toContain('brueche.docx')
  })
  test('überschreibt keine vorhandenen Dateien', async () => {
    const a = await schreibeNeu(ordner, 'a.pdf', Buffer.from('1'))
    const b = await schreibeNeu(ordner, 'a.pdf', Buffer.from('2'))
    expect(b).toMatch(/a \(2\)\.pdf$/)
    expect(readFileSync(a, 'utf8')).toBe('1')
  })
})

describe('Arbeitsblatt', () => {
  test('eine Aufgabe neu erzeugen lässt die anderen unberührt', async () => {
    antworten = [blattText(2)]
    const { blatt } = await dienst.erzeugen(auswahl(), false)
    blatt.aufgaben[0]!.niveaus.G!.items[0]!.f = 'von Hand'
    await dienst.blattSpeichern(blatt)
    antworten = [JSON.stringify({ titel: '', aufgaben: [aufgabe('ganz neu')] })]
    const neu = (await dienst.aufgabeNeu(blatt.id, 1, 'leichter')).blatt
    expect(neu.aufgaben[0]!.niveaus.G!.items[0]!.f).toBe('von Hand')
    expect(neu.aufgaben[1]!.titel).toBe('ganz neu')
    expect(gesendet[1]!.body.messages[1].content).not.toContain('von Hand')
  })
  test('Export: Schülerblätter ohne Lösungen, neutrales Zeichen ohne Niveau', async () => {
    antworten = [blattText(2)]
    const { blatt } = await dienst.erzeugen(auswahl(), false)
    await dienst.blattSpeichern({ ...blatt, optionen: { schrift: 14, niveauAnzeige: 'symbol' } })
    const pfade = await dienst.exportieren(blatt.id)
    expect(pfade).toHaveLength(4)
    for (const html of gedruckt.slice(0, 3)) {
      expect(html).not.toContain('LOESUNG')
      expect(html).not.toContain('Niveau')
      expect(html).toContain('font: 14pt')
    }
    expect(gedruckt[3]).toContain('LOESUNG')
    expect((await dienst.exportieren(blatt.id))[0]).toContain('(2)')
  })
})

test('Eden AI: nur Modelle mit EU-Region und festem Antwortformat', async () => {
  expect((await ladeModelle('eden', 'https://eden', laden)).map((m) => m.id)).toEqual(['mistral-5-flash'])
})
