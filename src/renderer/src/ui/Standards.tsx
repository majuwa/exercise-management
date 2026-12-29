import { useMemo, useState } from 'react'
import { type Bereich, type Bildungsplan, type Niveau, NIVEAUS, type Standard } from '../../../shared/types'
import { stufenText } from '../api'
import { Marke, Text } from './teile'

/** Gleicher Wortlaut auf mehreren Niveaus steht nur einmal da. */
export function Wortlaut({ s, niveaus = NIVEAUS }: { s: Pick<Standard, 'texte'>; niveaus?: readonly Niveau[] }) {
  const gruppen = new Map<string, Niveau[]>()
  for (const n of niveaus) {
    const t = s.texte[n]
    if (t) gruppen.set(t, [...(gruppen.get(t) ?? []), n])
  }
  return (
    <div className="wortlaut">
      {[...gruppen].map(([t, ns]) => (
        <div key={t}><span className="marken">{ns.map((n) => <Marke key={n} n={n} />)}</span><span><Text>{t}</Text></span></div>
      ))}
    </div>
  )
}

export interface Filter { stufe: string; niveau: Niveau | ''; suche: string }
export const LEERER_FILTER: Filter = { stufe: '', niveau: '', suche: '' }

export function StandardListe({ plan, filter, setFilter, gewaehlt, wechsle, beiUnsicher }: {
  plan: Bildungsplan
  filter: Filter
  setFilter: (f: Filter) => void
  gewaehlt?: string[]
  wechsle?: (id: string) => void
  beiUnsicher: (s: Standard, b: Bereich) => void
}) {
  const [offen, setOffen] = useState<Record<string, boolean>>({})
  const stufen = useMemo(() => [...new Set(plan.bereiche.map((b) => b.stufe))], [plan])
  const suche = filter.suche.trim().toLocaleLowerCase('de')
  const bereiche = useMemo(() => plan.bereiche
    .filter((b) => !filter.stufe || b.stufe === filter.stufe)
    .map((b) => ({
      ...b,
      standards: b.standards.filter((s) =>
        (!filter.niveau || s.texte[filter.niveau] || s.unsicher) &&
        (!suche || `${b.titel} ${s.gruppe ?? ''} ${Object.values(s.texte).join(' ')}`.toLocaleLowerCase('de').includes(suche)))
    }))
    .filter((b) => b.standards.length), [plan, filter.stufe, filter.niveau, suche])

  return (
    <>
      <div className="filter">
        <input type="search" placeholder="Standards durchsuchen, z. B. Brüche" aria-label="Standards durchsuchen" value={filter.suche} onChange={(e) => setFilter({ ...filter, suche: e.target.value })} />
        <select aria-label="Klassenstufe" value={filter.stufe} onChange={(e) => setFilter({ ...filter, stufe: e.target.value })}>
          <option value="">Alle Klassen</option>
          {stufen.map((s) => <option key={s} value={s}>{stufenText(s)}</option>)}
        </select>
        <select aria-label="Niveau" value={filter.niveau} onChange={(e) => setFilter({ ...filter, niveau: e.target.value as Niveau | '' })}>
          <option value="">Alle Niveaus</option>
          {NIVEAUS.map((n) => <option key={n} value={n}>Niveau {n}</option>)}
        </select>
      </div>
      {!bereiche.length && <p className="grau">Kein Standard passt zu dieser Auswahl.</p>}
      {bereiche.map((b) => {
        const schluessel = `${b.stufe}/${b.nr}`
        const auf = suche !== '' || offen[schluessel]
        const anzahl = gewaehlt ? b.standards.filter((s) => gewaehlt.includes(s.id)).length : 0
        return (
          <section key={schluessel} className="bereich">
            <button className="bereichskopf" aria-expanded={!!auf} onClick={() => setOffen({ ...offen, [schluessel]: !offen[schluessel] })}>
              <span className="nr">{b.nr}</span><span>{b.titel}</span>
              <small>{stufenText(b.stufe)} · {b.standards.length}{anzahl ? ` · ${anzahl} gewählt` : ''}</small>
            </button>
            {auf && b.standards.map((s, i) => (
              <div key={s.id}>
                {s.gruppe && s.gruppe !== b.standards[i - 1]?.gruppe && <h4>{s.gruppe}</h4>}
                <div className={`standard ${gewaehlt?.includes(s.id) ? 'an' : ''}`}>
                  {s.unsicher
                    ? <><span className="nr">({s.nr || '?'})</span><div><p>Der Wortlaut ließ sich nicht vollständig lesen.</p><Wortlaut s={s} /><button onClick={() => beiUnsicher(s, b)}>Wortlaut prüfen</button></div></>
                    : wechsle
                      ? <label><input type="checkbox" checked={gewaehlt?.includes(s.id) ?? false} onChange={() => wechsle(s.id)} /><span className="nr">({s.nr})</span><Wortlaut s={s} /></label>
                      : <><span className="nr">({s.nr})</span><Wortlaut s={s} /></>}
                </div>
              </div>
            ))}
          </section>
        )
      })}
    </>
  )
}
