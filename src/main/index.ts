import { realpath } from 'node:fs/promises'
import { homedir } from 'node:os'
import { basename, extname, join, sep } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { app, BrowserWindow, dialog, ipcMain, net, safeStorage, session, shell } from 'electron'
import { type Api, KANAELE } from '../shared/api'
import { ANBIETER } from '../shared/types'
import { Dienst } from './dienst'
import { FORMATE } from './exercises/text'
import { druckePdf, katexCss } from './pdf/drucken'

const hier = fileURLToPath(new URL('.', import.meta.url))
// Testschalter gelten nur in der Entwicklung, nie in der ausgelieferten App.
const test = app.isPackaged ? {} : (JSON.parse(process.env.UEBUNGSBLATT_TEST ?? '{}') as {
  appDaten?: string; ordner?: string; adressen?: Record<string, string>; pause?: number; dateien?: string[]
})
if (test.appDaten) app.setPath('userData', test.appDaten)

let fenster: BrowserWindow | null = null

const dienst = new Dienst({
  appDaten: app.getPath('userData'),
  standardOrdner: test.ordner ?? join(homedir(), 'Unterricht'),
  laden: ((url: string, init?: RequestInit) => net.fetch(url, init)) as typeof fetch,
  tresor: {
    // Ohne Schlüsselbund würde Electron unter Linux nur verschleiern. Das zählt nicht als sicher.
    sicher: () => safeStorage.isEncryptionAvailable() && (process.platform !== 'linux' || safeStorage.getSelectedStorageBackend() !== 'basic_text'),
    verschluesseln: (s) => safeStorage.encryptString(s),
    entschluesseln: (b) => safeStorage.decryptString(b)
  },
  drucken: druckePdf,
  katexCss,
  ...(test.adressen ? { adressen: test.adressen } : {}),
  ...(test.pause !== undefined ? { pause: test.pause } : {})
})

const anbieterPruefen = (a: string) => {
  if (!(ANBIETER as readonly string[]).includes(a)) throw new Error('Unbekannter Anbieter.')
}

const api: Api = {
  status: () => dienst.status(),
  einstellungenSpeichern: ({ anbieter, modelle, limit }) => dienst.einstellungenSpeichern({
    ...(anbieter ? { anbieter } : {}), ...(modelle ? { modelle } : {}), ...(limit !== undefined ? { limit } : {})
  }),
  async ordnerWaehlen() {
    const r = await dialog.showOpenDialog(fenster!, { title: 'Ordner für Unterrichtsdaten', properties: ['openDirectory', 'createDirectory'] })
    return r.filePaths[0] ? dienst.einstellungenSpeichern({ ordner: r.filePaths[0] }) : dienst.status()
  },
  schluesselSpeichern: (a, s) => { anbieterPruefen(a); return dienst.schluesselSpeichern(a, String(s)) },
  modelle: (a) => { anbieterPruefen(a); return dienst.modelle(a) },
  faecher: () => dienst.faecher(),
  plaene: () => dienst.plaene(),
  planImportieren: (id) => dienst.planImportieren(id),
  standardBestaetigen: (p, s, t) => dienst.standardBestaetigen(p, s, t),
  async quelleOeffnen(url) {
    const u = new URL(url)
    if (u.protocol !== 'https:' || u.hostname !== 'www.bildungsplaene-bw.de') throw new Error('Diese Adresse öffnet die App nicht.')
    await shell.openExternal(u.href)
  },
  uebungen: () => dienst.uebungen(),
  async uebungenImportieren() {
    const pfade = test.dateien ?? (await dialog.showOpenDialog(fenster!, {
      title: 'Übungen hinzufügen', properties: ['openFile', 'multiSelections'], filters: [{ name: 'Übungen', extensions: FORMATE }]
    })).filePaths
    const ergebnis: Awaited<ReturnType<Api['uebungenImportieren']>> = []
    for (const p of pfade) {
      try {
        ergebnis.push({ name: basename(p), uebung: await dienst.uebungImportieren(p) })
      } catch (e) {
        ergebnis.push({ name: basename(p), fehler: e instanceof Error ? e.message : String(e) })
      }
    }
    return ergebnis
  },
  uebungAendern: (id, f) => dienst.uebungAendern(id, f),
  uebungEntfernen: (id) => dienst.uebungEntfernen(id),
  vorschau: (a, neu) => dienst.vorschau(a, neu),
  erzeugen: (a, neu) => dienst.erzeugen(a, neu),
  aufgabeVorschau: (b, i, w) => dienst.aufgabeVorschau(b, i, w),
  aufgabeNeu: (b, i, w) => dienst.aufgabeNeu(b, i, w),
  blaetter: () => dienst.blaetter(),
  blattSpeichern: (b) => dienst.blattSpeichern(b),
  exportieren: (id) => dienst.exportieren(id),
  async dateiOeffnen(pfad, imFinder) {
    const material = await realpath(join((await dienst.einstellungen()).ordner, 'material'))
    const ziel = await realpath(pfad)
    if (!ziel.startsWith(material + sep) || extname(ziel) !== '.pdf') throw new Error('Diese Datei öffnet die App nicht.')
    if (imFinder) shell.showItemInFolder(ziel)
    else {
      const fehler = await shell.openPath(ziel)
      if (fehler) throw new Error('Die PDF ließ sich nicht öffnen.')
    }
  }
}

const seite = process.env.ELECTRON_RENDERER_URL && !app.isPackaged
  ? process.env.ELECTRON_RENDERER_URL
  : pathToFileURL(join(hier, '../renderer/index.html')).href

for (const kanal of KANAELE) {
  ipcMain.handle(kanal, async (ereignis, ...args) => {
    if (ereignis.senderFrame?.parent !== null || ereignis.senderFrame.url.split('#')[0]?.replace(/\/$/, '') !== seite.replace(/\/$/, '')) {
      return { fehler: 'Zugriff verweigert.' }
    }
    try {
      return { wert: await (api[kanal] as (...a: unknown[]) => Promise<unknown>)(...args) }
    } catch (e) {
      return { fehler: e instanceof Error && e.name !== 'ZodError' ? e.message : 'Die Angaben sind unvollständig oder ungültig.' }
    }
  })
}

function oeffne() {
  fenster = new BrowserWindow({
    width: 1240, height: 840, minWidth: 900, minHeight: 620, title: 'Übungsblatt', backgroundColor: '#f6f8f7',
    webPreferences: {
      preload: join(hier, '../preload/index.cjs'), sandbox: true, contextIsolation: true, nodeIntegration: false,
      // Außerhalb von macOS lädt Chromium Wörterbücher von Google. Das soll nicht ungefragt passieren.
      spellcheck: process.platform === 'darwin'
    }
  })
  fenster.webContents.setWindowOpenHandler(() => ({ action: 'deny' }))
  fenster.on('closed', () => { fenster = null })
  void fenster.loadURL(seite)
}

app.on('web-contents-created', (_, inhalt) => {
  inhalt.on('will-navigate', (e) => e.preventDefault())
  inhalt.on('will-attach-webview', (e) => e.preventDefault())
})

if (!app.requestSingleInstanceLock()) app.quit()
else {
  app.on('second-instance', () => {
    if (fenster?.isMinimized()) fenster.restore()
    fenster?.focus()
  })
  app.on('window-all-closed', () => app.quit())
  void app.whenReady().then(() => {
    session.defaultSession.setPermissionRequestHandler((_, __, antwort) => antwort(false))
    oeffne()
  })
}
