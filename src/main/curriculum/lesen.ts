import * as cheerio from 'cheerio'
import type { Bereich, Bildungsplan, FachEintrag, Niveau, Standard } from '../../shared/types'
import { NIVEAUS } from '../../shared/types'

export const BASIS = 'https://www.bildungsplaene-bw.de'

/** Text eines Elements im Wortlaut: ohne weiche Trennzeichen, Formeln als $LaTeX$. */
function wortlaut(html: string | null): string {
  if (!html) return ''
  const $ = cheerio.load(html, null, false)
  $('br, li, p').each((_, e) => { $(e).append(' ') })
  $('br').replaceWith(' ')
  return $.root().text()
    .replace(/\u00ad/g, '')
    .replace(/\\\((.+?)\\\)/gs, (_, f: string) => `$${f.trim()}$`)
    .replace(/\s+/g, ' ')
    .replace(/ ([,;.)])/g, '$1')
    .trim()
}

export function leseFaecherliste(html: string): FachEintrag[] {
  const $ = cheerio.load(html)
  const ergebnis = new Map<string, FachEintrag>()
  $('a[href]').each((_, a) => {
    const href = decodeURIComponent($(a).attr('href') ?? '')
    const titel = wortlaut($(a).html())
    const m = href.match(/SEK1_([A-Z0-9]+)(?:\.(V\d+)|\((V[\d.]+)\))?$/)
    const version = m ? (m[2] ?? m[3] ?? 'V1') : (titel.match(/\((V[\d.]+)\)/)?.[1] ?? '')
    const nurPdf = !m && /\/\d+$/.test(href) && version !== ''
    if (!titel || (!m && !nurPdf)) return
    const fach = titel.replace(/\s+(?:–\s+)?(?:Überarbeitete Fassung\s+)?vom\s.*$/, '')
    const code = m?.[1] ?? ''
    const id = `SEK1-${code || fach.replace(/[^A-Za-z]+/g, '')}-${version}`.replace(/\./g, '_').slice(0, 120)
    ergebnis.set(id, { id, code: code || '–', fach, version, url: new URL(href, BASIS).href, lesbar: !!m })
  })
  return [...ergebnis.values()]
}

/** Verweise auf die Seiten der inhaltsbezogenen Kompetenzen (V1 und V2). */
export function leseBereichslinks(html: string): { url: string; nr: string; titel: string; stufe: string }[] {
  const $ = cheerio.load(html)
  const ergebnis = new Map<string, { url: string; nr: string; titel: string; stufe: string }>()
  $('a[href*="_IK_"]').each((_, a) => {
    const href = $(a).attr('href')!
    const m = wortlaut($(a).html()).match(/^(\d+(?:\.\d+)+)\s+(.+)$/)
    const stufe = href.match(/_IK_([\d-]+)_/)?.[1]
    // Oberpunkte verweisen auf dieselbe Seite wie ihr erster Unterpunkt; der spätere Eintrag ist der genauere.
    if (m && stufe) ergebnis.set(href, { url: new URL(href, BASIS).href, nr: m[1]!, titel: m[2]!, stufe })
  })
  return [...ergebnis.values()]
}

/** Seite eines Kompetenzbereichs in V1 oder V2: jede Zelle trägt eine Kennung mit Nummer und Niveau. */
export function leseBereichsseite(html: string): Standard[] {
  const $ = cheerio.load(html)
  const standards: Standard[] = []
  let gruppe: string | undefined
  $('table.tktable tr').each((_, tr) => {
    const zeile = $(tr)
    if (zeile.hasClass('ITK_S1_ZEILE_SUBHEAD')) {
      gruppe = wortlaut(zeile.html()) || undefined
      return
    }
    if (zeile.hasClass('ITK_S1_ZEILE_TK_HINWEISE')) {
      const letzter = standards.at(-1)
      if (letzter) letzter.hinweise = zellen(zeile, (td) => td.html())
      return
    }
    if (!zeile.hasClass('ITK_S1_ZEILE_TK_SINGLE')) return
    const nr = zeile.find('.teilkompetenzNumber').first().text().replace(/[()\s]/g, '')
    const texte = zellen(zeile, (td) => td.find('.teilkompetenzText').map((_, e) => $(e).html()).get().join(' '))
    // Eine leere Zelle ohne Nummer heißt: auf diesem Niveau kein Standard. Mit Nummer fehlt der Text.
    const unsicher = NIVEAUS.some((n, i) => {
      const td = zeile.children('td').eq(i)
      const kennung = td.attr('data-bpid')
      return !td.length || (!!kennung && !kennung.endsWith(`_${n}`)) || (!texte[n] && td.find('.teilkompetenzNumber').length > 0) || td.find('.teilkompetenzText img').length > 0
    })
    standards.push({ id: zeile.attr('data-bpid') ?? '', nr, texte, ...(gruppe ? { gruppe } : {}), ...(unsicher ? { unsicher } : {}) })
  })
  return standards

  // Das Niveau folgt aus der Spalte. Die CSS-Klassen der Zellen sind auf der Website vereinzelt vertauscht.
  function zellen(zeile: ReturnType<typeof $>, inhalt: (td: ReturnType<typeof $>) => string | null) {
    const texte: Partial<Record<Niveau, string>> = {}
    for (const [i, n] of NIVEAUS.entries()) {
      const td = zeile.children('td').eq(i)
      const text = td.length ? wortlaut(inhalt(td)) : ''
      if (text) texte[n] = text
    }
    return texte
  }
}

/** Ganzer Fachplan auf einer Seite (V3.0). */
export function leseV3(html: string, url: string): Bereich[] {
  const $ = cheerio.load(html)
  const bereiche: Bereich[] = []
  let stufe = ''
  let gruppe: string | undefined
  let bereich: Bereich | undefined
  $('h4[id], h5[id], h6[id], tr').each((_, e) => {
    const el = $(e)
    if (e.tagName !== 'tr') {
      const m = wortlaut(el.html()).match(/^(3(?:\.\d+)+)\s+(.+)$/)
      bereich = undefined
      gruppe = undefined
      if (!m) return
      const klassen = m[2]!.match(/^Klassen?\s+([\d/]+)$/)
      if (klassen) stufe = klassen[1]!.replace(/\//g, '-')
      else {
        bereich = { nr: m[1]!, titel: m[2]!, stufe, url: `${url}#${m[1]}`, standards: [] }
        bereiche.push(bereich)
      }
      return
    }
    if (!bereich) return
    if (el.hasClass('bp_allg_content_item_table_subhead_bpx')) gruppe = wortlaut(el.html()) || undefined
    if (!el.hasClass('bp_allg_content_item_table_item_bpx')) return
    const texte: Partial<Record<Niveau, string>> = {}
    let nr = ''
    el.children('td').each((_, td) => {
      const m = $(td).find('.text-number').first().text().match(/\((\d+)\.?([GME](?:[/, ]*[GME])*)?\)/)
      const inhalt = wortlaut($(td).find('.text-body').first().html())
      if (!m) return
      nr = m[1]!
      const niveaus = (m[2]?.match(/[GME]/g) ?? [...NIVEAUS]) as Niveau[]
      if (inhalt) for (const n of niveaus) texte[n] = inhalt
    })
    const unsicher = el.find('.text-body img').length > 0
    bereich.standards.push({ id: `${bereich.nr}(${nr})`, nr, texte, ...(gruppe ? { gruppe } : {}), ...(unsicher ? { unsicher } : {}) })
  })
  return bereiche.filter((b) => b.standards.length > 0)
}

/** Selbstprüfung: lückenlose Nummern, kein Standard ohne Text. Unklare Standards werden als unsicher markiert. */
export function pruefe(bereiche: Bereich[]): Bildungsplan['meldungen'] {
  const meldungen: Bildungsplan['meldungen'] = []
  for (const b of bereiche) {
    const melde = (text: string) => meldungen.push({ ort: `${b.nr} ${b.titel} (Klasse ${b.stufe})`, text, ...(b.url ? { url: b.url } : {}) })
    if (!b.standards.length) melde('Dieser Abschnitt enthält keine einzelnen Standards.')
    b.standards.forEach((s, i) => {
      if (Number(s.nr) !== i + 1) melde(`Auf Platz ${i + 1} steht Standard (${s.nr || '?'}). Möglicherweise fehlt etwas.`)
      if (!s.nr || !NIVEAUS.some((n) => s.texte[n])) s.unsicher = true
      if (s.unsicher) melde(`Standard (${s.nr || '?'}) ließ sich nicht vollständig lesen. Bitte den Wortlaut vor der Verwendung bestätigen.`)
    })
  }
  return meldungen
}

/** Liest Fachpläne, die schon als Markdown im Ordner liegen (Format des Planungs-Workflows). */
export function leseMarkdown(md: string, stufe: string): Bereich[] {
  const bereiche: Bereich[] = []
  let standard: Standard | undefined
  for (const zeile of md.split('\n')) {
    let m = zeile.match(/^## (\S+) (.+)$/)
    if (m) {
      bereiche.push({ nr: m[1]!, titel: m[2]!, stufe, standards: [] })
      standard = undefined
      continue
    }
    m = zeile.match(/^### (\S+) \((\d+)\)$/)
    if (m) {
      standard = { id: `${m[1]}(${m[2]})`, nr: m[2]!, texte: {} }
      bereiche.at(-1)?.standards.push(standard)
      continue
    }
    m = zeile.match(/^- (?:([GME](?:\/[GME])*): )?(.+)$/)
    if (!m || !standard || m[2]!.startsWith('Verweise:') || m[2]!.startsWith('(auf diesem Niveau')) continue
    for (const n of (m[1]?.split('/') ?? NIVEAUS) as Niveau[]) standard.texte[n] = m[2]!
    if (m[2]!.includes('UNSICHER')) standard.unsicher = true
  }
  return bereiche
}
