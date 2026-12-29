import { fileURLToPath } from 'node:url'
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, test } from 'vitest'
import { execFileSync } from 'node:child_process'
import JSZip from 'jszip'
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
  test('Word: automatische Nummern, Formeln, Bilder und Textfelder', async () => {
    const zip = await JSZip.loadAsync(readFileSync(pfad('brueche.docx')))
    const m = (t: string) => `<m:r><m:t>${t}</m:t></m:r>`
    const bruch = (z: string, n: string) => `<m:f><m:num>${m(z)}</m:num><m:den>${m(n)}</m:den></m:f>`
    const p = (inhalt: string, nr = '', ebene = 0) => `<w:p>${nr ? `<w:pPr><w:numPr><w:ilvl w:val="${ebene}"/><w:numId w:val="${nr}"/></w:numPr></w:pPr>` : ''}${inhalt}</w:p>`
    const t = (s: string) => `<w:r><w:t xml:space="preserve">${s}</w:t></w:r>`
    zip.file('word/document.xml', `<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><w:body>${[
      p(t('Brüche &amp; Co')),
      p(t('Berechne.'), '1'),
      p(`<m:oMath>${bruch('1', '2')}${m('+')}${bruch('2,5', '4')}${m('=')}</m:oMath>`, '1', 1),
      p(`<m:oMathPara><m:oMath><m:sSup><m:e>${m('x')}</m:e><m:sup>${m('2')}</m:sup></m:sSup>${m('·3')}</m:oMath></m:oMathPara>`, '1', 1),
      p(t('Zwischentext')),
      p(`${t('Wie groß ist ')}<w:r><w:drawing><pic:pic/></w:drawing></w:r>${t(' die Fläche?')}`, '1'),
      p(`<m:oMath><m:rad><m:deg/><m:e>${m('16')}</m:e></m:rad></m:oMath>`, '1', 1),
      p(t('Neue Zählung'), '2'),
      `<w:tbl><w:tr><w:tc>${p(t('x'))}</w:tc><w:tc>${p('')}</w:tc><w:tc>${p(t('3'))}</w:tc></w:tr><w:tr><w:tc>${p(t('links')) + p(t('unten'))}</w:tc><w:tc>${p(t('rechts'))}</w:tc></w:tr></w:tbl>`
    ].join('')}</w:body></w:document>`)
    const lvl = (i: number, f: string, x: string) => `<w:lvl w:ilvl="${i}"><w:start w:val="1"/><w:numFmt w:val="${f}"/><w:lvlText w:val="${x}"/></w:lvl>`
    zip.file('word/numbering.xml', `<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:abstractNum w:abstractNumId="0">${lvl(0, 'decimal', '%1.')}${lvl(1, 'lowerLetter', '%2)')}</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="0"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num></w:numbering>`)
    const datei = join(mkdtempSync(join(tmpdir(), 'word-')), 'a.docx')
    writeFileSync(datei, await zip.generateAsync({ type: 'nodebuffer' }))
    const text = await leseText(datei)
    expect(text.split('\n')).toEqual([
      'Brüche & Co', '1. Berechne.', 'a) $\\frac{1}{2}+\\frac{2{,}5}{4}=$', 'b) ${x}^{2}\\cdot 3$', 'Zwischentext',
      '2. Wie groß ist [Bild] die Fläche?', 'a) $\\sqrt{16}$', '1. Neue Zählung',
      'x | | 3', 'links', 'unten', 'rechts'
    ])
    expect(teile(text)).toHaveLength(4)
    expect(alsHtml(text)).not.toContain('katex-error')
  })
  test.runIf(process.platform === 'darwin')('altes Word-Format (.doc)', async () => {
    const o = mkdtempSync(join(tmpdir(), 'doc-'))
    writeFileSync(join(o, 'a.txt'), 'Aufgabe 1\nRunde 347 auf Zehner.\nAufgabe 2\nÜbe größere Zahlen.')
    execFileSync('/usr/bin/textutil', ['-convert', 'doc', '-inputencoding', 'UTF-8', '-output', join(o, 'a.doc'), join(o, 'a.txt')])
    const t = teile(await leseText(join(o, 'a.doc')))
    expect(t).toHaveLength(2)
    expect(t[1]!.text).toContain('Übe größere Zahlen.')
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
