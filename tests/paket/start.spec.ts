import { mkdirSync, mkdtempSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { _electron as electron, expect, test } from '@playwright/test'
import type { Arbeitsblatt } from '../../src/shared/types'
import { aufgabe } from '../hilfen'

test('die gepackte App startet und erstellt PDFs', async () => {
  // Eigenes Benutzerverzeichnis, damit nie echte Unterrichtsdaten berührt werden.
  const home = mkdtempSync(join(tmpdir(), 'home-'))
  const material = join(home, 'Unterricht', 'material')
  mkdirSync(join(material, 'arbeitsblaetter'), { recursive: true })
  const blatt: Arbeitsblatt = {
    id: 'probe', titel: 'Probeblatt', fach: 'Mathematik', klasse: '6', niveaus: ['G'], wunsch: '', standards: [],
    aufgaben: [{ ...aufgabe('Eins'), geprueft: true }], optionen: { schrift: 12, niveauAnzeige: 'name' },
    erstellt: new Date().toISOString(), geaendert: new Date().toISOString()
  }
  writeFileSync(join(material, 'arbeitsblaetter', 'probe.json'), JSON.stringify(blatt))

  const app = await electron.launch({
    executablePath: process.env.PAKET!,
    args: [`--user-data-dir=${join(home, 'daten')}`, ...(process.platform === 'linux' ? ['--no-sandbox', '--disable-gpu'] : [])],
    env: { ...process.env, HOME: home } as Record<string, string>
  })
  const seite = await app.firstWindow()
  await seite.getByRole('button', { name: /Probeblatt/ }).click()
  await seite.getByRole('button', { name: 'PDFs speichern' }).click()
  await expect(seite.locator('.dateien li')).toHaveCount(3)
  const pdfs = readdirSync(join(material, 'Probeblatt'))
  expect(pdfs).toHaveLength(2)
  for (const p of pdfs) expect(statSync(join(material, 'Probeblatt', p)).size).toBeGreaterThan(5000)

  const prozess = app.process()
  await app.close()
  await expect.poll(() => prozess.exitCode !== null || prozess.signalCode !== null).toBe(true)
})
