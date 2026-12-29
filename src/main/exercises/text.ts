import { readFile } from 'node:fs/promises'
import { extname } from 'node:path'
import { leseDoc, leseDocx } from './word'

export const FORMATE = ['pdf', 'docx', 'doc', 'md', 'txt']

/** Liest den Text einer Datei. Alles geschieht lokal. */
export async function leseText(pfad: string): Promise<string> {
  const ext = extname(pfad).slice(1).toLowerCase()
  let text: string
  if (ext === 'pdf') text = await lesePdf(pfad)
  else if (ext === 'docx') text = await leseDocx(pfad)
  else if (ext === 'doc') text = await leseDoc(pfad)
  else if (ext === 'md' || ext === 'txt') text = await readFile(pfad, 'utf8')
  else throw new Error('Dieses Format kann die App nicht lesen. Möglich sind PDF, Word, Markdown und Text.')
  text = saeubere(text)
  if (text.replace(/\W/g, '').length < 10) {
    throw new Error(ext === 'pdf'
      ? 'In dieser PDF steckt kein lesbarer Text. Wahrscheinlich ist es ein Scan; Scans kann die App noch nicht lesen.'
      : 'In dieser Datei wurde kein Text gefunden.')
  }
  return text
}

async function lesePdf(pfad: string): Promise<string> {
  const { getDocument } = await import('pdfjs-dist/legacy/build/pdf.mjs')
  const auftrag = getDocument({ data: new Uint8Array(await readFile(pfad)), useSystemFonts: true, verbosity: 0 })
  try {
    const pdf = await auftrag.promise
    const seiten: string[][] = []
    for (let n = 1; n <= pdf.numPages; n++) {
      const inhalt = await (await pdf.getPage(n)).getTextContent()
      const zeilen: string[] = []
      let zeile = ''
      let y: number | undefined
      for (const teil of inhalt.items) {
        if (!('str' in teil)) continue
        const hoehe = teil.transform[5] as number
        // Hoch- und tiefgestellte Zeichen bleiben in ihrer Zeile.
        if (y !== undefined && Math.abs(hoehe - y) > 6) { zeilen.push(zeile); zeile = '' }
        zeile += teil.str
        if (teil.str.trim()) y = hoehe
        if (teil.hasEOL) { zeilen.push(zeile); zeile = ''; y = undefined }
      }
      if (zeile) zeilen.push(zeile)
      seiten.push(zeilen)
    }
    return ohneKopfUndFuss(seiten).join('\n')
  } finally {
    await auftrag.destroy()
  }
}

/** Entfernt Zeilen, die am Rand mehrerer Seiten gleich stehen, und reine Seitenzahlen. */
export function ohneKopfUndFuss(seiten: string[][]): string[] {
  const norm = (z: string) => z.trim().replace(/\d+/g, '#')
  const rand = new Map<string, number>()
  for (const s of seiten) {
    const zeilen = s.filter((z) => z.trim())
    for (const z of new Set([zeilen[0], zeilen.at(-1)].filter((z) => z !== undefined).map(norm))) rand.set(z, (rand.get(z) ?? 0) + 1)
  }
  return seiten.flatMap((s) => {
    const voll = s.filter((z) => z.trim())
    return voll.filter((z, i) => {
      if (i !== 0 && i !== voll.length - 1) return true
      return !(seiten.length > 1 && (rand.get(norm(z)) ?? 0) > 1) && !/^(Seite\s*)?\d+(\s*(\/|von)\s*\d+)?$/.test(z.trim())
    })
  })
}

export function saeubere(text: string): string {
  return text
    .replace(/\u00ad/g, '')
    .replace(/[ \t\u00a0]+/g, ' ')
    .replace(/_{4,}/g, '___')
    .replace(/\.{5,}/g, '___')
    .split('\n').map((z) => z.trim()).join('\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
}

const MIT_WORT = /^(?:#+\s*)?(?:\*\*)?(?:Aufgabe|Übung|Nr\.|Station)\s*\d+/i
const MIT_NUMMER = /^(?:#+\s*)?(?:\*\*)?\d{1,2}\s*[.)]\s+\S/

/** Teilt ein Blatt in seine Aufgaben, damit die Lehrkraft nur einzelne auswählen kann. */
export function teile(text: string): { titel: string; text: string }[] {
  const zeilen = text.split('\n')
  const muster = [MIT_WORT, MIT_NUMMER].find((m) => zeilen.filter((z) => m.test(z)).length >= 2)
    ?? (zeilen.some((z) => MIT_WORT.test(z)) ? MIT_WORT : null)
  const bloecke: string[][] = [[]]
  for (const z of zeilen) {
    if (muster?.test(z)) bloecke.push([])
    bloecke.at(-1)!.push(z)
  }
  return bloecke
    .map((b, i) => ({ vorspann: i === 0 && bloecke.length > 1, text: b.join('\n').trim() }))
    .filter((b) => b.text)
    .map((b) => ({
      titel: b.vorspann ? 'Vorspann' : b.text.split('\n')[0]!.replace(/[#*]/g, '').trim().slice(0, 90),
      text: b.text
    }))
}
