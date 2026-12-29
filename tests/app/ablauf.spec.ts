import { existsSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { createServer, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { _electron as electron, type ElectronApplication, expect, type Page, test } from '@playwright/test'
import type { Aufgabe } from '../../src/shared/types'
import { aufgabe, edenModelle } from '../hilfen'

const fixture = (n: string) => join(import.meta.dirname, '..', 'fixtures', n)
const lies = (n: string) => readFileSync(fixture(n), 'utf8')
const bilder = process.env.BILDER

let server: Server
let anfragen: any[]
let app: ElectronApplication
let seite: Page
let ordner: string
let umgebung: string

const formeln: Aufgabe = {
  titel: 'Brüche addieren', auftrag: 'Berechne. Kürze, wenn es geht.', zeilen: 0, niveaus: {
    G: { zusatz: 'Die Nenner sind gleich.', items: [{ f: '$\\frac{1}{5}+\\frac{2}{5}=$ ___', l: '$\\frac{3}{5}$' }, { f: '$\\frac{3}{8}+\\frac{1}{8}=$ ___', l: '$\\frac{1}{2}$' }, { f: '$\\frac{2}{7}+\\frac{4}{7}=$ ___', l: '$\\frac{6}{7}$' }] },
    M: { zusatz: '', items: [{ f: '$\\frac{1}{2}+\\frac{1}{4}=$ ___', l: '$\\frac{3}{4}$' }, { f: '$\\frac{1}{3}+\\frac{1}{6}=$ ___', l: '$\\frac{2}{3}$' }] },
    E: { zusatz: '', items: [{ f: '$1\\frac{1}{2}+\\frac{2}{3}=$ ___', l: '$2\\frac{1}{6}$' }, { f: '$\\frac{5}{6}+\\frac{3}{8}=$ ___', l: '$1\\frac{5}{24}$' }] }
  }
}
const sachaufgabe: Aufgabe = {
  titel: 'Beim Turnier', auftrag: 'Lies genau und antworte mit einem Satz.', zeilen: 3, niveaus: {
    G: { zusatz: '', items: [{ f: 'Von den Zuschauern sind $\\frac{2}{6}$ Kinder und $\\frac{3}{6}$ Eltern. Welcher Anteil ist das zusammen?', l: 'Zusammen sind es $\\frac{5}{6}$ der Zuschauer.' }] },
    M: { zusatz: '', items: [{ f: 'Von den Zuschauern sind $\\frac{1}{3}$ Kinder und $\\frac{1}{2}$ Eltern. Welcher Anteil bleibt übrig?', l: 'Es bleibt $\\frac{1}{6}$ übrig.' }] },
    E: { zusatz: '', items: [{ f: 'Lena sagt: „Mehr als ein Viertel der Zuschauer sind weder Kinder ($\\frac{1}{3}$) noch Eltern ($\\frac{1}{2}$).“ Prüfe und begründe.', l: 'Übrig bleibt $\\frac{1}{6}$. Das ist weniger als $\\frac{1}{4}$, also stimmt es nicht.' }] }
  }
}

async function starte() {
  app = await electron.launch({
    args: [...(process.platform === 'linux' ? ['--no-sandbox', '--disable-gpu'] : []), join(import.meta.dirname, '../..')],
    env: { ...process.env, UEBUNGSBLATT_TEST: umgebung } as Record<string, string>
  })
  seite = await app.firstWindow()
  await expect(seite.getByRole('heading', { level: 1 })).toBeVisible()
}
const bild = async (name: string) => { if (bilder) await seite.screenshot({ path: join(bilder, `${name}.png`) }) }

test.beforeEach(async () => {
  anfragen = []
  server = createServer((req, res) => {
    const pfad = decodeURIComponent(req.url ?? '')
    if (req.method === 'POST') {
      let text = ''
      req.on('data', (d) => (text += d)).on('end', () => {
        const body = JSON.parse(text)
        anfragen.push(body)
        const eine = body.messages[1].content.includes('genau 1 Aufgabe')
        const inhalt = { titel: 'Brüche im Stadion', aufgaben: eine ? [aufgabe('Ersatz')] : [formeln, sachaufgabe] }
        res.setHeader('Content-Type', 'application/json')
        res.end(JSON.stringify({ choices: [{ message: { content: JSON.stringify(inhalt) } }], usage: { prompt_tokens: 1200, completion_tokens: 900 } }))
      })
      return
    }
    if (pfad.endsWith('/models')) { res.setHeader('Content-Type', 'application/json'); res.end(JSON.stringify(edenModelle)); return }
    res.setHeader('Content-Type', 'text/html; charset=utf-8')
    if (pfad.endsWith('BP2016BW_ALLG_SEK1')) res.end(lies('faecher.html'))
    else if (pfad.endsWith('SEK1_M.V2')) res.end(lies('m-v2-start.html'))
    else if (pfad.includes('SEK1_M.V2_IK_')) res.end(lies('m-v2-bereich.html'))
    else { res.statusCode = 404; res.end() }
  })
  await new Promise<void>((r) => server.listen(0, '127.0.0.1', r))
  const basis = `http://127.0.0.1:${(server.address() as AddressInfo).port}`
  ordner = mkdtempSync(join(tmpdir(), 'unterricht-'))
  umgebung = JSON.stringify({
    appDaten: mkdtempSync(join(tmpdir(), 'app-')), ordner, pause: 0, adressen: { eden: basis, openrouter: basis, bildungsplan: basis },
    dateien: [fixture('acht-aufgaben.pdf'), fixture('scan.pdf')]
  })
  await starte()
})
test.afterEach(async () => {
  await app.close().catch(() => {})
  server.closeAllConnections()
  await new Promise((r) => server.close(r))
})

const nav = (name: string) => seite.getByRole('navigation').getByRole('button', { name }).click()

test('vom leeren Start bis zum PDF', async () => {
  await bild('1-start')

  await seite.getByRole('button', { name: 'Fach laden' }).click()
  await seite.getByLabel('Fach und Fassung').selectOption('SEK1-EnglischalsersteFremdsprache-V2')
  await expect(seite.getByText('nur als PDF veröffentlicht')).toBeVisible()
  await expect(seite.getByRole('button', { name: 'Laden', exact: true })).toBeDisabled()
  await seite.getByLabel('Fach und Fassung').selectOption('SEK1-M-V2')
  await seite.getByRole('button', { name: 'Laden', exact: true }).click()
  await expect(seite.getByText(/Mathematik \(V2\): \d+ Standards geladen/)).toBeVisible()
  await seite.getByLabel('Standards durchsuchen').fill('Primzahlen')
  await expect(seite.getByText('Eigenschaften natürlicher Zahlen untersuchen').first()).toBeVisible()
  await bild('2-bildungsplan')

  await nav('Übungen')
  await seite.getByRole('button', { name: 'Übungen hinzufügen' }).click()
  await expect(seite.getByRole('alert')).toContainText('kein lesbarer Text')
  await expect(seite.getByLabel('Herkunft')).toHaveValue('verlag')
  await seite.getByLabel('Herkunft').selectOption('eigen')
  await expect(seite.getByText('Verlagsmaterial bleibt')).toHaveCount(0)
  await seite.getByRole('combobox', { name: 'Klasse', exact: true }).selectOption('6')
  await seite.getByLabel('Übungen durchsuchen').fill('Teiler von 24')
  await expect(seite.getByRole('heading', { name: 'acht-aufgaben' })).toBeVisible()
  await seite.getByLabel('Nach Klasse filtern').selectOption('6')
  await seite.getByLabel('Übungen durchsuchen').fill('Vokabeln')
  await expect(seite.getByText('Keine Übung passt')).toBeVisible()
  await seite.getByLabel('Übungen durchsuchen').fill('')
  await bild('3-uebungen')
  await seite.getByRole('button', { name: 'acht-aufgaben entfernen' }).click()
  await seite.getByRole('button', { name: 'Behalten' }).click()
  await expect(seite.getByRole('heading', { name: 'acht-aufgaben' })).toBeVisible()

  await nav('Einstellungen')
  await seite.getByLabel(/Schlüssel \(API-Key\)/).fill('sk-geheim')
  await seite.getByRole('button', { name: 'Schlüssel speichern' }).click()
  await expect(seite.getByPlaceholder('Ein Schlüssel ist hinterlegt')).toHaveValue('')
  expect(await seite.content()).not.toContain('sk-geheim')
  await bild('4-einstellungen')

  await nav('Neues Blatt')
  await expect(seite.getByRole('button', { name: 'Arbeitsblatt erzeugen' })).toBeDisabled()
  await seite.getByRole('button', { name: /3\.1\.1/ }).click()
  await seite.getByRole('checkbox', { name: /natürliche Zahlen bis zur Größenordnung/ }).check()
  await seite.getByText('acht-aufgaben').click()
  await seite.getByRole('checkbox', { name: /Runde 347/ }).check()
  await seite.getByLabel('Wunsch').fill('Thema Stadion')
  await seite.getByRole('spinbutton', { name: 'Aufgaben' }).fill('2')
  await expect(seite.getByText(/^Etwa .*höchstens/)).toBeVisible()
  await bild('5-neu')
  await seite.getByRole('button', { name: 'Was wird gesendet?' }).click()
  await expect(seite.locator('.anfrage pre').first()).toContainText('Thema Stadion')
  const gezeigt = await seite.locator('.anfrage pre').first().textContent()
  await seite.getByRole('button', { name: 'Arbeitsblatt erzeugen' }).click()

  await expect(seite.getByLabel('Titel des Arbeitsblatts')).toHaveValue('Brüche im Stadion')
  expect(anfragen).toHaveLength(1)
  expect(anfragen[0].messages[1].content).toBe(gezeigt)
  expect(gezeigt).toContain('Runde 347')
  expect(gezeigt).not.toContain('Teiler von 24')
  await expect(seite.getByText('nachgerechnet')).toHaveCount(3)
  // Auf Niveau M steckt absichtlich ein falsches Ergebnis in der Antwort.
  await seite.getByRole('tab', { name: /Niveau M/ }).click()
  await expect(seite.getByText('Ergebnis stimmt nicht')).toHaveCount(1)
  await bild('6-blatt')

  const erste = seite.locator('.aufgabe').first()
  await erste.getByRole('button', { name: 'Bearbeiten' }).click()
  await erste.getByLabel('Lösung').nth(1).fill('$\\frac{1}{2}$')
  await bild('7-bearbeiten')
  await erste.getByRole('button', { name: 'Speichern' }).click()
  await expect(seite.getByText('Ergebnis stimmt nicht')).toHaveCount(0)

  await seite.locator('.aufgabe').nth(1).getByRole('button', { name: 'Neu erzeugen' }).click()
  await seite.getByLabel('Was soll anders werden?').fill('leichter')
  await seite.getByRole('button', { name: 'Aufgabe ersetzen' }).click()
  await expect(seite.getByRole('heading', { name: 'Aufgabe 2: Ersatz' })).toBeVisible()
  await expect(erste.getByText('nachgerechnet')).toHaveCount(2)

  // Ab hier ohne Netz: neu starten, wieder öffnen, ausgeben.
  await app.close()
  server.closeAllConnections()
  await new Promise((r) => server.close(r))
  await starte()
  await seite.getByRole('button', { name: /Brüche im Stadion/ }).click()
  await expect(seite.getByText('Bei 2 Aufgaben sind die Lösungen noch nicht geprüft.')).toBeVisible()
  // Titel verlassen und sofort abhaken: Beide Änderungen müssen ankommen.
  await seite.getByLabel('Titel des Arbeitsblatts').fill('Brüche im Zoo')
  await seite.locator('.aufgabe').first().getByLabel(/Lösungen geprüft/).check()
  const datei = join(ordner, 'material', 'arbeitsblaetter')
  await expect.poll(() => {
    const b = JSON.parse(readFileSync(join(datei, readdirSync(datei).find((d) => d.endsWith('.json'))!), 'utf8'))
    return [b.titel, b.aufgaben[0].geprueft]
  }).toEqual(['Brüche im Zoo', true])
  await seite.getByLabel('Niveau auf dem Blatt').selectOption('symbol')
  await seite.getByRole('button', { name: 'PDFs speichern' }).click()
  await expect(seite.locator('.dateien li')).toHaveCount(5)
  await bild('8-pdf')
  const pdfs = join(ordner, 'material', 'Brüche im Zoo')
  expect(readdirSync(pdfs)).toHaveLength(4)

  const { getDocument } = await import('pdfjs-dist/legacy/build/pdf.mjs')
  const pdfText = async (name: string) => {
    const pdf = await getDocument({ data: new Uint8Array(readFileSync(join(pdfs, name))), verbosity: 0 }).promise
    let text = ''
    for (let n = 1; n <= pdf.numPages; n++) text += (await (await pdf.getPage(n)).getTextContent()).items.map((i) => ('str' in i ? i.str : '')).join(' ')
    // macOS schreibt andere Wortabstände in die PDF als Linux.
    return text.replace(/\s+/g, ' ')
  }
  const g = await pdfText('Brüche im Zoo – G.pdf')
  expect(g).toContain('Aufgabe 1')
  expect(g).not.toMatch(/Niveau|LOESUNG|Lösung/)
  expect(await pdfText('Brüche im Zoo – Lösungen.pdf')).toMatch(/Niveau G.*LOESUNG/s)
  if (bilder) for (const d of readdirSync(pdfs)) writeFileSync(join(bilder, d), readFileSync(join(pdfs, d)))
})

test('die Oberfläche ist abgeschottet', async () => {
  expect(await seite.evaluate(() => [typeof (globalThis as any).require, typeof (globalThis as any).process])).toEqual(['undefined', 'undefined'])
  await seite.evaluate(() => { location.href = 'https://example.com' })
  await seite.waitForTimeout(300)
  expect(seite.url()).toMatch(/^file:/)
  const datei = join(ordner, 'geheim.txt')
  writeFileSync(datei, 'x')
  expect(await seite.evaluate((d) => (window as any).api.dateiOeffnen(d, false), datei)).toHaveProperty('fehler')
  expect(await seite.evaluate(() => (window as any).api.quelleOeffnen('file:///etc/passwd'))).toHaveProperty('fehler')
  expect(await seite.evaluate(() => (window as any).api.uebungAendern('../../x', { name: 'y' }))).toHaveProperty('fehler')
  expect(existsSync(datei)).toBe(true)
})

test('läuft nur einmal', async () => {
  const zweite = electron.launch({
    args: [...(process.platform === 'linux' ? ['--no-sandbox', '--disable-gpu'] : []), join(import.meta.dirname, '../..')],
    env: { ...process.env, UEBUNGSBLATT_TEST: umgebung } as Record<string, string>, timeout: 8000
  })
  // Die zweite Kopie beendet sich, bevor sie ein Fenster zeigt.
  await zweite.then((z) => expect(z.windows()).toHaveLength(0), () => {})
  expect(app.windows()).toHaveLength(1)
})
