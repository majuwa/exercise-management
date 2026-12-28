import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { pathToFileURL } from 'node:url'
import { BrowserWindow, session } from 'electron'

let css: Promise<string> | undefined

/** KaTeX-Stil mit eingebetteten Schriften, damit die Druckseite nichts nachladen muss. */
export function katexCss(): Promise<string> {
  return (css ??= (async () => {
    const datei = join(dirname(createRequire(import.meta.url).resolve('katex')), 'katex.min.css')
    let text = await readFile(datei, 'utf8')
    for (const [, name] of [...text.matchAll(/url\((fonts\/[\w-]+\.woff2)\)/g)]) {
      const schrift = await readFile(join(dirname(datei), name!))
      text = text.replace(`url(${name})`, `url(data:font/woff2;base64,${schrift.toString('base64')})`)
    }
    return text.replace(/,url\(fonts\/[^)]+\) format\("[^"]+"\)/g, '')
  })())
}

/** Druckt HTML in einem verborgenen Fenster ohne JavaScript und ohne Netz. */
export async function druckePdf(html: string): Promise<Uint8Array> {
  const ordner = await mkdtemp(join(tmpdir(), 'uebungsblatt-'))
  const datei = join(ordner, 'blatt.html')
  const url = pathToFileURL(datei).href
  const sitzung = session.fromPartition('druck')
  sitzung.webRequest.onBeforeRequest((d, weiter) =>
    weiter({ cancel: !(d.url.startsWith('data:') || (d.url.startsWith('file:') && d.url.endsWith('/blatt.html'))) }))
  const fenster = new BrowserWindow({ show: false, webPreferences: { session: sitzung, javascript: false, sandbox: true, contextIsolation: true, nodeIntegration: false, spellcheck: false } })
  try {
    await writeFile(datei, html, 'utf8')
    await fenster.loadURL(url)
    return await fenster.webContents.printToPDF({
      preferCSSPageSize: true, printBackground: true, displayHeaderFooter: true, headerTemplate: '<span></span>',
      footerTemplate: '<div style="width:100%;text-align:center;font:8pt Helvetica,Arial,sans-serif;color:#555"><span class="pageNumber"></span> / <span class="totalPages"></span></div>'
    })
  } finally {
    fenster.destroy()
    await rm(ordner, { recursive: true, force: true })
  }
}
