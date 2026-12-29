// Nimmt die Bilder für die Handbücher auf: „node tests/bilder.cjs“ für Deutsch, „node tests/bilder.cjs en“ für Englisch.
// Vorher jedes Mal in einem zweiten Terminal neu starten: uv run python tests/demo.py
// Braucht einmalig „npm install“ und „npx playwright install chromium“ im Hauptordner.
const { chromium } = require('playwright')
const { join } = require('node:path')

const englisch = process.argv[2] === 'en'
const ziel = join(__dirname, '..', '..', 'docs', 'bilder', englisch ? 'en' : '')
const texte = englisch ? require('../src/uebungsblatt/sprachen/en.json') : {}
const L = (text, nr) => (texte[text] ?? text).replace('{nummer}', nr)

;(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM })
  const p = await browser.newPage({ viewport: { width: 1240, height: 840 }, deviceScaleFactor: 2 })
  p.setDefaultTimeout(20000)
  const bild = async (name) => {
    await p.mouse.move(1235, 835)
    await p.waitForTimeout(600)
    await p.screenshot({ path: join(ziel, `${name}.png`) })
  }
  const reiter = (name) => p.getByRole('tab', { name: L(name), exact: true }).click()
  const knopf = (name) => p.getByRole('button', { name: L(name) }).click()
  // Meldungen am unteren Rand verschwinden nach einigen Sekunden.
  const ohneMeldung = () => p.waitForFunction(() => !document.querySelector('.q-notification'))
  try {
    await p.goto('http://127.0.0.1:8123/?k=demo')
    if (englisch) {
      await p.getByRole('tab', { name: 'Einstellungen' }).click()
      await p.getByRole('radio', { name: 'English' }).click()
    }
    await p.getByText(L('Neues Arbeitsblatt'), { exact: true }).waitFor()
    await bild('1-start')

    await reiter('Einstellungen')
    await knopf('Fächerliste holen')
    await p.getByText(/Fachpläne verfügbar|curricula available/).waitFor()
    await p.getByRole('combobox', { name: L('Fach') }).last().fill('Mathematik')
    await p.getByRole('option', { name: 'Mathematik (V2)' }).click()
    await p.getByRole('button', { name: L('Laden'), exact: true }).click()
    await p.getByText(/Standards geladen|standards loaded/).waitFor({ timeout: 90000 })
    await bild('2-einstellungen')

    await reiter('Sammlung')
    await p.getByLabel(L('Ordner oder Datei')).fill('~/Documents/Mathe')
    await p.getByLabel(L('Herkunft')).first().click()
    await p.getByRole('option', { name: L('Selbst erstellt') }).click()
    await knopf('Einlesen')
    await p.getByText(/Dateien gelesen|Files read/).waitFor()
    await bild('3-sammlung')

    await reiter('Neues Blatt')
    await p.getByLabel(L('Was soll entstehen?')).fill('Bruchrechnung, Thema Fußball')
    await p.getByLabel(L('Klasse')).first().click()
    await p.getByRole('option', { name: '6', exact: true }).click()
    await p.getByLabel(L('Aufgaben'), { exact: true }).first().fill('3')
    await bild('4-wunsch')
    await knopf('Passendes suchen')
    await p.getByText(/^(Etwa|About) /).waitFor()
    await p.setViewportSize({ width: 1240, height: 1180 })
    await bild('5-auswahl')
    await p.setViewportSize({ width: 1240, height: 840 })

    await knopf('Arbeitsblatt erzeugen')
    await p.locator('.q-img__image').first().waitFor()
    await ohneMeldung()
    await bild('6-vorschau')

    await p.getByRole('button', { name: L('Aufgabe {nummer} bearbeiten', 1) }).click()
    await p.getByText(/Drei Unterstriche|Three underscores/).waitFor()
    await bild('7-bearbeiten')
  } catch (e) {
    await p.screenshot({ path: '/tmp/bilder-fehler.png' })
    console.error(e.message)
    process.exitCode = 1
  }
  await browser.close()
})()
