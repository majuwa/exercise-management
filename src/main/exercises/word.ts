import { execFile } from 'node:child_process'
import { mkdtemp, readFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { promisify } from 'node:util'
import * as cheerio from 'cheerio'
import type { Element } from 'domhandler'

type Dok = cheerio.CheerioAPI

/**
 * Liest den Text einer Word-Datei. Mammoth allein lässt Formeln und automatische Nummern weg,
 * deshalb werden beide vorher als gewöhnlicher Text in das Dokument geschrieben.
 */
export async function leseDocx(pfad: string): Promise<string> {
  const JSZip = (await import('jszip')).default
  const mammoth = (await import('mammoth')).default
  let zip
  try {
    zip = await JSZip.loadAsync(await readFile(pfad))
  } catch {
    throw new Error('Diese Word-Datei lässt sich nicht öffnen. Vielleicht ist sie beschädigt oder mit einem Kennwort geschützt.')
  }
  const teil = async (name: string): Promise<Dok | null> => {
    const datei = zip.file(name)
    return datei ? cheerio.load(await datei.async('string'), { xml: true }) : null
  }
  const dok = await teil('word/document.xml')
  if (dok) {
    schreibeFormeln(dok)
    schreibeNummern(dok, await teil('word/numbering.xml'), await teil('word/styles.xml'))
    markiereBilder(dok)
    fasseZeilenZusammen(dok)
    zip.file('word/document.xml', dok.xml())
  }
  const text = (await mammoth.extractRawText({ buffer: await zip.generateAsync({ type: 'nodebuffer' }) })).value
  return text.replace(/\n{2,}/g, '\n')
}

/** Das alte .doc-Format wandelt ein Programm um, das zu macOS gehört. */
export async function leseDoc(pfad: string): Promise<string> {
  if (process.platform !== 'darwin') throw new Error('Alte Word-Dateien (.doc) kann die App nur auf dem Mac lesen. Speichere die Datei in Word als .docx.')
  const ordner = await mkdtemp(join(tmpdir(), 'uebungsblatt-'))
  try {
    const ziel = join(ordner, 'datei.docx')
    await promisify(execFile)('/usr/bin/textutil', ['-convert', 'docx', '-output', ziel, pfad], { timeout: 30_000 })
    return await leseDocx(ziel)
  } catch {
    throw new Error('Diese alte Word-Datei (.doc) lässt sich nicht lesen. Öffne sie in Word oder Pages und speichere sie als .docx.')
  } finally {
    await rm(ordner, { recursive: true, force: true })
  }
}

const lauf = (d: Dok, text: string) => d('<w:r/>').append(d('<w:t xml:space="preserve"/>').text(text))

// --- Tabellen ---

/** Eine Tabellenzeile bleibt eine Textzeile. Zellen mit mehreren Absätzen sind meist Seitenlayout und bleiben, wie sie sind. */
function fasseZeilenZusammen(d: Dok): void {
  d('w\\:tr').each((_, tr) => {
    const zellen = d(tr).children('w\\:tc')
    if (zellen.length < 2 || zellen.toArray().some((z) => d(z).find('w\\:p').length !== 1)) return
    const ziel = zellen.first().children('w\\:p')
    zellen.slice(1).each((_, z) => {
      ziel.append(lauf(d, ' | '))
      ziel.append(d(z).children('w\\:p').contents().not('w\\:pPr'))
      d(z).remove()
    })
  })
}

// --- Bilder ---

function markiereBilder(d: Dok): void {
  const ersetze = (el: Element, text: string) => d(el).replaceWith(d('<w:t xml:space="preserve"/>').text(text))
  d('w\\:object').each((_, el) => { ersetze(el, '[Objekt nicht lesbar]') })
  d('w\\:drawing, w\\:pict').each((_, el) => {
    // Textfelder sind auch Zeichnungen; ihr Text soll erhalten bleiben.
    if (d(el).find('pic\\:pic, v\\:imagedata').length && !d(el).find('w\\:txbxContent').length) ersetze(el, '[Bild]')
  })
}

// --- Automatische Nummern ---

interface Ebene { start: number; format: string; text: string }

function schreibeNummern(d: Dok, num: Dok | null, stile: Dok | null): void {
  if (!num) return
  const abstrakt = new Map<string, Map<number, Ebene>>()
  num('w\\:abstractNum').each((_, a) => {
    const ebenen = new Map<number, Ebene>()
    num(a).children('w\\:lvl').each((_, l) => {
      const wert = (n: string) => num(l).children(n).attr('w:val')
      ebenen.set(Number(num(l).attr('w:ilvl')), { start: Number(wert('w\\:start') ?? 1), format: wert('w\\:numFmt') ?? 'decimal', text: wert('w\\:lvlText') ?? '' })
    })
    abstrakt.set(num(a).attr('w:abstractNumId')!, ebenen)
  })
  const listen = new Map<string, { abstrakt: string; neustart: Map<number, number> }>()
  num('w\\:num').each((_, n) => {
    const neustart = new Map<number, number>()
    num(n).children('w\\:lvlOverride').each((_, o) => {
      const s = num(o).children('w\\:startOverride').attr('w:val')
      if (s !== undefined) neustart.set(Number(num(o).attr('w:ilvl')), Number(s))
    })
    listen.set(num(n).attr('w:numId')!, { abstrakt: num(n).children('w\\:abstractNumId').attr('w:val') ?? '', neustart })
  })

  const stilNummer = (id: string | undefined): { liste?: string; ebene?: number } => {
    const r: { liste?: string; ebene?: number } = {}
    for (let i = 0; stile && id && i < 20; i++) {
      const stil = stile('w\\:style').filter((_, s) => stile(s).attr('w:styleId') === id)
      const p = stil.find('w\\:numPr')
      r.liste ??= p.children('w\\:numId').attr('w:val')
      const e = p.children('w\\:ilvl').attr('w:val')
      if (e !== undefined) r.ebene ??= Number(e)
      id = stil.children('w\\:basedOn').attr('w:val')
    }
    return r
  }

  const zaehler = new Map<string, number[]>()
  const begonnen = new Set<string>()
  d('w\\:p').each((_, p) => {
    const eig = d(p).children('w\\:pPr')
    const direkt = eig.children('w\\:numPr')
    const ausStil = stilNummer(eig.children('w\\:pStyle').attr('w:val'))
    const id = direkt.children('w\\:numId').attr('w:val') ?? ausStil.liste
    const ebene = Number(direkt.children('w\\:ilvl').attr('w:val') ?? ausStil.ebene ?? 0)
    const liste = id ? listen.get(id) : undefined
    const ebenen = liste && abstrakt.get(liste.abstrakt)
    const art = ebenen?.get(ebene)
    if (!id || !liste || !ebenen || !art) return
    const stand = zaehler.get(liste.abstrakt) ?? []
    zaehler.set(liste.abstrakt, stand)
    const start = liste.neustart.get(ebene)
    if (start !== undefined && !begonnen.has(`${id}/${ebene}`)) stand[ebene] = start
    else stand[ebene] = stand[ebene] === undefined ? art.start : stand[ebene]! + 1
    begonnen.add(`${id}/${ebene}`)
    stand.length = ebene + 1
    const marke = art.format === 'bullet' ? '-'
      : art.format === 'none' ? ''
        : art.text.replace(/%(\d)/g, (_, n: string) => {
          const e = ebenen.get(Number(n) - 1)
          return alsNummer(stand[Number(n) - 1] ?? e?.start ?? 1, e?.format ?? 'decimal')
        })
    if (!marke) return
    const vorn = lauf(d, `${marke} `)
    if (eig.length) eig.after(vorn)
    else d(p).prepend(vorn)
  })
}

function alsNummer(n: number, format: string): string {
  const roemisch = () => {
    let s = ''
    for (const [w, z] of [[100, 'c'], [90, 'xc'], [50, 'l'], [40, 'xl'], [10, 'x'], [9, 'ix'], [5, 'v'], [4, 'iv'], [1, 'i']] as const) while (n >= w) { s += z; n -= w }
    return s
  }
  const buchstabe = () => String.fromCharCode(97 + ((n - 1) % 26)).repeat(Math.floor((n - 1) / 26) + 1)
  if (n < 1 || n > 399) return String(n)
  switch (format) {
    case 'lowerLetter': return buchstabe()
    case 'upperLetter': return buchstabe().toUpperCase()
    case 'lowerRoman': return roemisch()
    case 'upperRoman': return roemisch().toUpperCase()
    default: return String(n)
  }
}

// --- Formeln ---

function schreibeFormeln(d: Dok): void {
  const formel = (el: Element) => {
    const f = alsLatex(d, el).replace(/\s+/g, ' ').trim()
    return f ? `$${f}$` : ''
  }
  d('m\\:oMathPara').each((_, el) => {
    d(el).replaceWith(lauf(d, d(el).children('m\\:oMath').toArray().map((m) => formel(m as Element)).join(' ')))
  })
  d('m\\:oMath').each((_, el) => { d(el).replaceWith(lauf(d, formel(el))) })
}

const ZEICHEN: Record<string, string> = {
  '\\': '\\backslash ', '{': '\\{', '}': '\\}', $: '\\$', '%': '\\%', '#': '\\#', '&': '\\&', _: '\\_', '^': '\\wedge ', '~': '\\sim ',
  '−': '-', '–': '-', '×': '\\times ', '·': '\\cdot ', '⋅': '\\cdot ', '∙': '\\cdot ', '÷': ':', '∶': ':', '≤': '\\le ', '≥': '\\ge ', '≠': '\\ne ', '≈': '\\approx ',
  π: '\\pi ', α: '\\alpha ', β: '\\beta ', γ: '\\gamma ', δ: '\\delta ', '°': '^\\circ ', '∞': '\\infty ', '√': '\\surd ', '…': '\\dots ', '\u00a0': ' '
}
const FUNKTIONEN = new Set(['sin', 'cos', 'tan', 'log', 'ln', 'lg', 'exp', 'min', 'max', 'lim'])
const GROSS: Record<string, string> = { '∑': '\\sum', '∏': '\\prod', '∫': '\\int' }

function alsLatex(d: Dok, el: Element): string {
  const inhalt = (e: Element): string => d(e).children().toArray().map((k) => alsLatex(d, k as Element)).join('')
  const kind = (name: string): string => { const k = d(el).children(`m\\:${name}`)[0]; return k ? inhalt(k as Element).trim() : '' }
  const eig = (gruppe: string, name: string) => { const e = d(el).children(`m\\:${gruppe}`).children(`m\\:${name}`); return e.length ? e.attr('m:val') ?? '' : undefined }
  switch (el.name) {
    case 'm:r': {
      const t = d(el).children('m\\:t').text()
      if (FUNKTIONEN.has(t.trim())) return `\\${t.trim()} `
      return [...t].map((z) => ZEICHEN[z] ?? z).join('').replace(/(\d),(?=\d)/g, '$1{,}')
    }
    case 'm:f': return eig('fPr', 'type') === 'lin' ? `${kind('num')}/${kind('den')}` : `\\frac{${kind('num')}}{${kind('den')}}`
    case 'm:sSup': return `{${kind('e')}}^{${kind('sup')}}`
    case 'm:sSub': return `{${kind('e')}}_{${kind('sub')}}`
    case 'm:sSubSup': return `{${kind('e')}}_{${kind('sub')}}^{${kind('sup')}}`
    case 'm:rad': return kind('deg') ? `\\sqrt[${kind('deg')}]{${kind('e')}}` : `\\sqrt{${kind('e')}}`
    case 'm:d': {
      const klammer = (z: string | undefined, sonst: string) => { const k = z ?? sonst; return k === '' ? '.' : k === '{' || k === '}' ? `\\${k}` : k }
      const teile = d(el).children('m\\:e').toArray().map((e) => inhalt(e as Element).trim())
      return `\\left${klammer(eig('dPr', 'begChr'), '(')}${teile.join(eig('dPr', 'sepChr') ?? '|')}\\right${klammer(eig('dPr', 'endChr'), ')')}`
    }
    case 'm:nary': {
      const z = eig('naryPr', 'chr') ?? '∫'
      return `${GROSS[z] ?? z}${kind('sub') && `_{${kind('sub')}}`}${kind('sup') && `^{${kind('sup')}}`} ${kind('e')}`
    }
    case 'm:func': return `${kind('fName')} ${kind('e')}`
    case 'm:limLow': return `${kind('e')}_{${kind('lim')}}`
    case 'm:bar': return `\\overline{${kind('e')}}`
    case 'm:acc': return `${eig('accPr', 'chr') === '⃗' ? '\\vec' : eig('accPr', 'chr') === '̅' ? '\\overline' : '\\hat'}{${kind('e')}}`
    case 'm:m': return `\\begin{matrix}${d(el).children('m\\:mr').toArray().map((r) => d(r).children('m\\:e').toArray().map((e) => inhalt(e as Element).trim()).join(' & ')).join(' \\\\ ')}\\end{matrix}`
    case 'm:eqArr': return `\\begin{matrix}${d(el).children('m\\:e').toArray().map((e) => inhalt(e as Element).trim()).join(' \\\\ ')}\\end{matrix}`
    default: return el.name.endsWith('Pr') ? '' : inhalt(el)
  }
}
