// Nimmt die Bilder für docs/handbuch.md auf. Vorher in einem zweiten Terminal: uv run python tests/demo.py
// Braucht einmalig „npm install“ und „npx playwright install chromium“ im Hauptordner.
const { chromium } = require('playwright')
const { join } = require('node:path')

const ziel = join(__dirname, '..', '..', 'docs', 'bilder')

;(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM })
  const p = await browser.newPage({ viewport: { width: 1240, height: 840 }, deviceScaleFactor: 2 })
  p.setDefaultTimeout(20000)
  const bild = async (name) => {
    await p.mouse.move(1235, 835)
    await p.waitForTimeout(600)
    await p.screenshot({ path: join(ziel, `${name}.png`) })
  }
  const reiter = (name) => p.getByRole('tab', { name, exact: true }).click()
  const knopf = (name) => p.getByRole('button', { name }).click()
  // Meldungen am unteren Rand verschwinden nach einigen Sekunden.
  const ohneMeldung = () => p.waitForFunction(() => !document.querySelector('.q-notification'))
  try {
    await p.goto('http://127.0.0.1:8123/?k=demo')
    await p.getByText('Lade zuerst unter Einstellungen').waitFor()
    await bild('1-start')

    await reiter('Einstellungen')
    await knopf('Fächerliste holen')
    await p.getByText('Fachpläne verfügbar').waitFor()
    await p.getByRole('combobox', { name: 'Fach' }).last().fill('Mathematik')
    await p.getByRole('option', { name: 'Mathematik (V2)' }).click()
    await p.getByRole('button', { name: 'Laden', exact: true }).click()
    await p.getByText('Standards geladen').waitFor({ timeout: 90000 })
    await bild('2-einstellungen')

    await reiter('Sammlung')
    await p.getByLabel('Ordner oder Datei').fill('~/Documents/Mathe')
    await p.getByLabel('Herkunft').first().click()
    await p.getByRole('option', { name: 'Selbst erstellt' }).click()
    await knopf('Einlesen')
    await p.getByText('Dateien gelesen').waitFor()
    await bild('3-sammlung')

    await reiter('Neues Blatt')
    await p.getByLabel('Was soll entstehen?').fill('Bruchrechnung, Thema Fußball')
    await p.getByLabel('Klasse').first().click()
    await p.getByRole('option', { name: '6', exact: true }).click()
    await p.getByLabel('Aufgaben', { exact: true }).first().fill('3')
    await bild('4-wunsch')
    await knopf('Passendes suchen')
    await p.getByText(/^Etwa/).waitFor()
    await p.setViewportSize({ width: 1240, height: 1180 })
    await bild('5-auswahl')
    await p.setViewportSize({ width: 1240, height: 840 })

    await knopf('Arbeitsblatt erzeugen')
    await p.locator('.q-img__image').first().waitFor()
    await ohneMeldung()
    await bild('6-vorschau')

    await knopf('Aufgabe 1 bearbeiten')
    await p.getByText('Drei Unterstriche').waitFor()
    await bild('7-bearbeiten')
  } catch (e) {
    await p.screenshot({ path: '/tmp/bilder-fehler.png' })
    console.error(e.message)
    process.exitCode = 1
  }
  await browser.close()
})()
