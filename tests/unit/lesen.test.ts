import { readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { importiere } from '../../src/main/curriculum/import'
import { leseBereichslinks, leseBereichsseite, leseFaecherliste, leseMarkdown, leseV3, pruefe } from '../../src/main/curriculum/lesen'

const datei = (n: string) => readFileSync(new URL(`../fixtures/${n}`, import.meta.url), 'utf8')

describe('Fächerliste', () => {
  const faecher = leseFaecherliste(datei('faecher.html'))
  test('nennt Fassungen getrennt', () => {
    expect(faecher.filter((f) => f.code === 'BIO').map((f) => f.version)).toEqual(['V1', 'V2', 'V3.0'])
    expect(faecher.find((f) => f.id === 'SEK1-M-V2')).toMatchObject({ fach: 'Mathematik', lesbar: true })
  })
  test('markiert Fassungen, die es nur als PDF gibt', () => {
    expect(faecher.filter((f) => !f.lesbar).map((f) => f.fach)).toContain('Englisch als erste Fremdsprache')
  })
})

describe('V1 und V2', () => {
  test('Mathematik im Wortlaut', () => {
    const s = leseBereichsseite(datei('m-v2-bereich.html'))
    const t = (nr: number) => s[nr - 1]!.texte
    expect(t(1)).toEqual({
      G: 'die Prinzipien des dezimalen Stellenwertsystems beschreiben',
      M: 'die Prinzipien des dezimalen Stellenwertsystems im Vergleich zum römischen Zahlensystem beschreiben',
      E: 'die Prinzipien des dezimalen Stellenwertsystems im Vergleich zu einem anderen Zahlensystem beschreiben'
    })
    expect(t(2).G).toBe('natürliche Zahlen bis zur Größenordnung Billion lesen und nach Hören in Ziffern schreiben')
    expect(t(3).E).toBe('Eigenschaften natürlicher Zahlen untersuchen (einfache Primzahlen erkennen, Primfaktoren bestimmen, die Teilbarkeitsregeln für 2, 3, 5, 6, 9, 10 anwenden)')
    expect(s[0]!.gruppe).toBe('Zahlbereiche erkunden')
    expect(s.every((x) => !x.unsicher)).toBe(true)
  })
  test('leere Zelle heißt: kein Standard auf diesem Niveau', () => {
    expect(leseBereichsseite(datei('m-v2-bereich.html'))[7]!.texte).toEqual({ E: 'den Betrag einer Zahl angeben' })
  })
  test('Religion im Wortlaut', () => {
    const s = leseBereichsseite(datei('rev-v1-bereich.html'))
    expect(s.map((x) => x.nr)).toEqual(['1', '2', '3'])
    expect(s[1]!.texte.G).toBe('Ausdrucksformen für Klage, Trauer, Wut, Dank, Vertrauen und Bitte in den Psalmen beschreiben und kreativ gestalten')
  })
  test('vertauschte CSS-Klassen auf der Website verwechseln die Niveaus nicht', () => {
    const t = leseBereichsseite(datei('d-v2-bereich.html'))[5]!.texte
    expect(t.G).toMatch(/– Reim, Vers, Strophe$/)
    expect(t.E).toMatch(/Dialog, Regieanweisung$/)
  })
  test('Verweise auf Bereiche', () => {
    const l = leseBereichslinks(datei('m-v2-start.html'))
    expect(l).toHaveLength(5)
    expect(l[0]).toMatchObject({ nr: '3.1.1', titel: 'Leitidee Zahl – Variable – Operation', stufe: '5-6' })
  })
})

test('V3.0: Biologie im Wortlaut', () => {
  const b = leseV3(datei('bio-v3.html'), 'https://x')
  expect(b.map((x) => [x.nr, x.stufe, x.standards.length])).toEqual([['3.1.1', '5-6', 7], ['3.1.2', '5-6', 8], ['3.3.1', '10', 2]])
  expect(b[0]!.standards[0]!.texte.E).toBe('Kennzeichen der Lebewesen beschreiben und Lebewesen von unbelebten Objekten (zum Beispiel Robotern) abgrenzen')
  expect(b[2]!.standards[0]!.texte.G).toBeUndefined()
  expect(pruefe(b)).toEqual([])
})

describe('Selbstprüfung', () => {
  test('meldet Lücken in der Nummerierung', () => {
    const kaputt = datei('m-v2-bereich.html').replace(/<tr[^>]*id="[^"]*_00_02".*?<\/tr>/, '')
    const m = pruefe([{ nr: '3.1.1', titel: 'Zahl', stufe: '5-6', url: 'https://x', standards: leseBereichsseite(kaputt) }])
    expect(m[0]).toMatchObject({ ort: '3.1.1 Zahl (Klasse 5-6)', url: 'https://x' })
    expect(m[0]!.text).toContain('Auf Platz 2 steht Standard (3)')
  })
  test('markiert einen Standard ohne Wortlaut als unsicher', () => {
    const kaputt = datei('m-v2-bereich.html').replace(/<div class="teilkompetenzText">.*?<\/div>/, '')
    const s = leseBereichsseite(kaputt)
    expect(s[0]!.unsicher).toBe(true)
    expect(pruefe([{ nr: '3.1.1', titel: 'Zahl', stufe: '5-6', standards: s }])[0]!.text).toContain('nicht vollständig lesen')
  })
  test('eine umgebaute Seite ergibt eine klare Meldung', async () => {
    const fach = { id: 'SEK1-M-V2', code: 'M', fach: 'Mathematik', version: 'V2', url: 'https://x', lesbar: true }
    await expect(importiere(fach, { laden: async () => '<p>neu</p>', pause: 0 })).rejects.toThrow('keine Standards gefunden')
  })
})

test('Markdown aus dem Ordner', () => {
  const b = leseMarkdown('# X\n\n## 3.1.1 Mensch\n\nEinleitung\n\n### 3.1.1 (1)\n- G: a\n- M/E: b\n- Verweise: G: 2.1\n\n### 3.1.1 (2)\n- G: (auf diesem Niveau kein Standard)\n- E: c\n', '5-6')
  expect(b[0]!.standards.map((s) => s.texte)).toEqual([{ G: 'a', M: 'b', E: 'b' }, { E: 'c' }])
})
