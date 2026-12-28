import { fileURLToPath } from 'node:url'
import { mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, test } from 'vitest'
import { leseText, teile } from '../../src/main/exercises/text'
import { nachrechnen } from '../../src/shared/rechnen'
import { alsHtml } from '../../src/shared/rendern'

const pfad = (n: string) => fileURLToPath(new URL(`../fixtures/${n}`, import.meta.url))

describe('Übungen einlesen', () => {
  test('PDF mit acht Aufgaben ergibt acht Teile, ohne Kopf- und Fußzeilen', async () => {
    const t = teile(await leseText(pfad('acht-aufgaben.pdf')))
    expect(t).toHaveLength(8)
    expect(t[3]).toEqual({ titel: 'Aufgabe 4: Übungsteil', text: 'Aufgabe 4: Übungsteil\nSetze ein: ___ + 5 = 12' })
  })
  test('Word', async () => {
    const t = teile(await leseText(pfad('brueche.docx')))
    expect(t.map((x) => x.titel)).toEqual(['Vorspann', '1. Rechne aus: 3 + 4 =', '2. Runde 347 auf Zehner.', '3. Vergleiche 1/2 und 3/8.'])
  })
  test('Markdown und Text', async () => {
    const o = mkdtempSync(join(tmpdir(), 'ueb-'))
    writeFileSync(join(o, 'a.md'), '## Aufgabe 1\nLies den Text.\n\n## Aufgabe 2\nSchreibe weiter.')
    writeFileSync(join(o, 'b.txt'), 'Beschreibe das Bild in fünf Sätzen.')
    expect(teile(await leseText(join(o, 'a.md')))).toHaveLength(2)
    expect(teile(await leseText(join(o, 'b.txt')))).toHaveLength(1)
  })
  test('Scan wird erkannt', async () => {
    await expect(leseText(pfad('scan.pdf'))).rejects.toThrow('kein lesbarer Text')
  })
})

describe('nachrechnen', () => {
  test.each([
    ['$\\frac{3}{8}+\\frac{1}{8}=$', '$\\frac{1}{2}$', 'richtig'],
    ['$\\frac{3}{8}+\\frac{1}{8}=$', '$\\frac{4}{16}$', 'falsch'],
    ['$1\\frac{1}{2}+\\frac{2}{3}=$ ___', '$2\\frac{1}{6}$', 'richtig'],
    ['12 : 4 + 2 · 3 =', '9', 'richtig'],
    ['$2{,}5 \\cdot 4 =$', '$10{,}5$', 'falsch'],
    ['$(3-5)^2=$', '4', 'richtig'],
    ['$\\frac{1}{2}$ ___ $\\frac{2}{4}$', '=', 'richtig'],
    ['$\\frac{1}{2}$ ___ $\\frac{3}{8}$', '<', 'falsch'],
    ['$7 : 0 =$', '0', null],
    ['Wie viele Äpfel sind es?', '7', null],
    ['$x + 3 =$', '7', null],
    ['1.000 + 1 =', '1001', null],
    ['$3 \\cdot 4 =$', '12 cm', null]
  ])('%s mit Lösung %s', (f, l, erg) => expect(nachrechnen(f, l)).toBe(erg))
})

describe('Text zu HTML', () => {
  test('gilt wörtlich', () => {
    expect(alsHtml('=')).toBe('=')
    expect(alsHtml('<img src=x onerror=alert(1)>')).not.toContain('<')
    expect(alsHtml('Das kostet 5 $ oder 6 €')).toBe('Das kostet 5 $ oder 6 €')
  })
  test('Formeln und Lücken', () => {
    expect(alsHtml('$\\frac{1}{2}$ ___')).toMatch(/katex.*luecke/s)
  })
  test('kaputte und gefährliche Formeln bleiben Text', () => {
    expect(alsHtml('$\\frac{1$')).toBe('$\\frac{1$')
    expect(alsHtml('$\\href{javascript:alert(1)}{x}$')).not.toContain('<a')
    expect(alsHtml('$\\includegraphics{/etc/passwd}$')).not.toContain('<img')
  })
})
