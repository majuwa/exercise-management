import type { Bereich, Bildungsplan, FachEintrag } from '../../shared/types'
import { BASIS, leseBereichslinks, leseBereichsseite, leseFaecherliste, leseV3, pruefe } from './lesen'

export type Laden = (url: string) => Promise<string>

export interface Quelle { laden: Laden; pause: number; basis?: string }

const LISTE = '/,Lde/BP2016BW_ALLG_SEK1'

export async function ladeFaecher(q: Quelle): Promise<FachEintrag[]> {
  const faecher = leseFaecherliste(await q.laden((q.basis ?? BASIS) + LISTE))
  if (!faecher.length) throw new Error('Die Fächerliste auf bildungsplaene-bw.de ließ sich nicht lesen. Vielleicht wurde die Seite umgebaut.')
  return faecher
}

export async function importiere(fach: FachEintrag, q: Quelle): Promise<Bildungsplan> {
  if (!fach.lesbar) throw new Error(`${fach.fach} (${fach.version}) gibt es nur als PDF. Diese Fassung kann die App noch nicht einlesen.`)
  const holen = (url: string) => q.laden(q.basis ? url.replace(BASIS, q.basis) : url)
  const start = await holen(fach.url)
  let bereiche: Bereich[] = []
  if (fach.version === 'V1' || fach.version === 'V2') {
    for (const link of leseBereichslinks(start)) {
      await new Promise((r) => setTimeout(r, q.pause))
      bereiche.push({ ...link, standards: leseBereichsseite(await holen(link.url)) })
    }
  } else {
    bereiche = leseV3(start, fach.url)
  }
  const meldungen = pruefe(bereiche)
  bereiche = bereiche.filter((b) => b.standards.length > 0)
  if (!bereiche.length) throw new Error(`Auf der Seite zu ${fach.fach} (${fach.version}) wurden keine Standards gefunden. Vielleicht wurde sie umgebaut.`)
  return {
    id: fach.id, code: fach.code, fach: fach.fach, version: fach.version, quelle: fach.url,
    importiert: new Date().toISOString(), bereiche, meldungen
  }
}
