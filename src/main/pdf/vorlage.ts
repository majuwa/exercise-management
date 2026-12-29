import type { Arbeitsblatt, Niveau } from '../../shared/types'
import { alsHtml, maskieren } from '../../shared/rendern'

export const SYMBOLE: Record<Niveau, string> = { G: '●', M: '▲', E: '■' }

const buchstabe = (i: number) => `${String.fromCharCode(97 + i)})`

function kennung(b: Arbeitsblatt, n: Niveau, loesung: boolean): string {
  if (loesung) return `Niveau ${n}${b.optionen.niveauAnzeige === 'symbol' ? ` ${SYMBOLE[n]}` : ''}`
  if (b.optionen.niveauAnzeige === 'keine') return ''
  return b.optionen.niveauAnzeige === 'symbol' ? SYMBOLE[n] : `Niveau ${n}`
}

const kopf = (b: Arbeitsblatt, rechts: string) =>
  `<div class="kopf"><span>${maskieren([b.fach, b.klasse && `Klasse ${b.klasse}`].filter(Boolean).join(' · '))}</span><span>${rechts}</span></div>`

/** Seite für die Schülerinnen und Schüler. Enthält nie eine Lösung. */
export function schuelerblatt(b: Arbeitsblatt, n: Niveau): string {
  const aufgaben = b.aufgaben.map((a, nr) => {
    const teil = a.niveaus[n]
    if (!teil) return ''
    const einzeln = teil.items.length === 1
    const kurz = a.zeilen === 0 && !einzeln && teil.items.every((i) => i.f.length <= 48)
    const items = teil.items.map((it, i) => `<div class="item"><div class="frage">${einzeln ? '' : `<b>${buchstabe(i)}</b>`}<div>${alsHtml(it.f)}</div></div>${'<div class="linie"></div>'.repeat(a.zeilen)}</div>`).join('')
    return `<section><h2>Aufgabe ${nr + 1}: ${alsHtml(a.titel)}</h2>${absatz(a.auftrag)}${absatz(teil.zusatz)}<div class="${kurz ? 'items kurz' : 'items'}">${items}</div></section>`
  }).join('')
  return `${kopf(b, kennung(b, n, false))}<h1>${alsHtml(b.titel)}</h1><div class="name"><span>Name:<i></i></span><span>Datum:<i></i></span></div>${aufgaben}`
}

/** Lösungen aller Niveaus, mit derselben Nummerierung wie auf den Blättern. */
export function loesungsblatt(b: Arbeitsblatt): string {
  return b.niveaus.map((n) => {
    const aufgaben = b.aufgaben.map((a, nr) => {
      const items = a.niveaus[n]?.items ?? []
      const kurz = items.length > 1 && items.every((i) => i.l.length <= 48)
      return `<section><h2>Aufgabe ${nr + 1}: ${alsHtml(a.titel)}${a.geprueft ? '' : ' <small>ungeprüft</small>'}</h2><div class="${kurz ? 'items kurz eng' : 'items eng'}">${items.map((it, i) => `<div class="item"><div class="frage">${items.length === 1 ? '' : `<b>${buchstabe(i)}</b>`}<div>${alsHtml(it.l)}</div></div></div>`).join('')}</div></section>`
    }).join('')
    return `<article>${kopf(b, kennung(b, n, true))}<h1>${alsHtml(b.titel)} – Lösungen</h1>${aufgaben}</article>`
  }).join('')
}

const absatz = (s: string) => (s.trim() ? `<p>${alsHtml(s)}</p>` : '')

export function dokument(titel: string, inhalt: string, schrift: number, katexCss: string): string {
  return `<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; font-src data:">
<title>${maskieren(titel)}</title><style>${katexCss}
@page { size: A4; margin: 17mm 18mm 18mm 20mm }
* { box-sizing: border-box }
body { margin: 0; font: ${schrift}pt/1.45 "Helvetica Neue", Helvetica, Arial, "Liberation Sans", sans-serif; color: #000; overflow-wrap: anywhere }
.kopf { display: flex; justify-content: space-between; font-size: .85em; border-bottom: .6pt solid #000; padding-bottom: 3pt }
h1 { font-size: 1.55em; line-height: 1.2; margin: 10pt 0 8pt }
.name { display: flex; gap: 10mm; margin-bottom: 6pt }
.name span { display: flex; flex: 2; align-items: baseline; gap: 4pt }
.name span + span { flex: 1 }
.name i { flex: 1; border-bottom: .6pt solid #000 }
section { margin-top: 17pt }
h2 { font-size: 1.08em; margin: 0 0 3pt; break-after: avoid }
h2 small { font-weight: normal; font-size: .8em; border: .5pt solid; border-radius: 2pt; padding: 0 3pt }
p { margin: 0 0 5pt; break-after: avoid }
.items { display: grid; gap: 13pt 10mm; margin-top: 7pt }
.items.kurz { grid-template-columns: 1fr 1fr; row-gap: 22pt }
.items.eng { gap: 7pt 10mm }
.item { break-inside: avoid; min-width: 0 }
.frage { display: flex; gap: 6pt; align-items: baseline }
.frage > div { min-width: 0 }
.linie { height: 9mm; border-bottom: .5pt solid #777 }
.luecke { display: inline-block; width: 3em; height: 1.5em; border: .6pt solid #000; vertical-align: -.4em; margin: 0 .3em }
.katex { font-size: 1.05em }
article + article { break-before: page }
</style></head><body>${inhalt}</body></html>`
}
