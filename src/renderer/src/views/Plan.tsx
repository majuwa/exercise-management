import { useEffect, useState } from 'react'
import { type Bereich, type Bildungsplan, type FachEintrag, type Niveau, NIVEAUS, type Standard } from '../../../shared/types'
import { api } from '../api'
import { LEERER_FILTER, StandardListe } from '../ui/Standards'
import { Meldung, useAktion } from '../ui/teile'

export function Plan({ plaene, neuGeladen }: { plaene: Bildungsplan[]; neuGeladen: () => Promise<void> }) {
  const [id, setId] = useState(plaene[0]?.id ?? '')
  const [filter, setFilter] = useState(LEERER_FILTER)
  const [importieren, setImportieren] = useState(plaene.length === 0)
  const [faecher, setFaecher] = useState<FachEintrag[]>([])
  const [fachId, setFachId] = useState('')
  const [bericht, setBericht] = useState<Bildungsplan>()
  const [pruefen, setPruefen] = useState<{ s: Standard; b: Bereich }>()
  const { laeuft, fehler, tue, vergiss } = useAktion()
  const plan = plaene.find((p) => p.id === id) ?? plaene[0]
  const fach = faecher.find((f) => f.id === fachId)

  useEffect(() => {
    if (importieren && !faecher.length) void tue('liste', async () => setFaecher(await api.faecher()))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [importieren])

  return (
    <>
      <header><h1>Bildungsplan</h1>{!importieren && <button onClick={() => setImportieren(true)}>Fach laden</button>}</header>
      {fehler && <Meldung zu={vergiss}>{fehler}</Meldung>}
      {importieren && (
        <section className="karte">
          <h2>Fach von bildungsplaene-bw.de laden</h2>
          <p>Gemeinsamer Bildungsplan der Sekundarstufe I, wörtlich und mit den Niveaus G, M und E. Das kostet nichts und dauert je nach Fach bis zu einer Minute.</p>
          {laeuft === 'liste' && <p className="grau">Die Fächerliste wird geladen …</p>}
          {!faecher.length && laeuft !== 'liste' && <button onClick={() => tue('liste', async () => setFaecher(await api.faecher()))}>Fächerliste erneut laden</button>}
          {faecher.length > 0 && (
            <label className="feld">Fach und Fassung
              <select value={fachId} disabled={!!laeuft} onChange={(e) => setFachId(e.target.value)}>
                <option value="">Bitte wählen</option>
                {faecher.map((f) => <option key={f.id} value={f.id}>{f.fach} ({f.version}{f.lesbar ? '' : ', nur PDF'})</option>)}
              </select>
            </label>
          )}
          <p className="klein">Manche Fächer gibt es in mehreren Fassungen. V3.0 gilt seit dem Schuljahr 2026/27 schrittweise, beginnend mit den unteren Klassen.</p>
          {fach && !fach.lesbar && <Meldung art="hinweis">Diese Fassung hat das Ministerium nur als PDF veröffentlicht. Die App kann sie noch nicht einlesen. <button className="link" onClick={() => tue('quelle', () => api.quelleOeffnen(fach.url))}>Seite des Ministeriums öffnen</button></Meldung>}
          <div className="knoepfe">
            <button className="haupt" disabled={!fach?.lesbar || !!laeuft} onClick={() => tue('import', async () => {
              const p = await api.planImportieren(fachId)
              await neuGeladen(); setId(p.id); setFilter(LEERER_FILTER); setBericht(p); setImportieren(false); setFachId('')
            })}>{laeuft === 'import' ? 'Standards werden gelesen …' : 'Laden'}</button>
            {plaene.length > 0 && <button disabled={!!laeuft} onClick={() => setImportieren(false)}>Abbrechen</button>}
          </div>
        </section>
      )}
      {bericht && (
        <Meldung art={bericht.meldungen.length ? 'hinweis' : 'gut'} zu={() => setBericht(undefined)}>
          <b>{bericht.fach} ({bericht.version}): {bericht.bereiche.reduce((n, b) => n + b.standards.length, 0)} Standards geladen.</b>
          {bericht.meldungen.length === 0 ? ' Nummerierung und Wortlaut sind vollständig.' : (
            <ul>{bericht.meldungen.map((m, i) => <li key={i}>{m.ort}: {m.text} {m.url && <button className="link" onClick={() => tue('quelle', () => api.quelleOeffnen(m.url!))}>Original ansehen</button>}</li>)}</ul>
          )}
        </Meldung>
      )}
      {pruefen && plan && <Pruefen {...pruefen} key={pruefen.s.id} zu={() => setPruefen(undefined)} speichern={(t) => tue('pruefen', async () => { await api.standardBestaetigen(plan.id, pruefen.s.id, t); await neuGeladen(); setPruefen(undefined) })}
        quelle={() => tue('quelle', () => api.quelleOeffnen(pruefen.b.url ?? plan.quelle))} />}
      {plan && (
        <section className="karte">
          <div className="feldreihe">
            <label className="feld">Fach
              <select value={plan.id} onChange={(e) => { setId(e.target.value); setFilter(LEERER_FILTER) }}>
                {plaene.map((p) => <option key={p.id} value={p.id}>{p.fach} ({p.version})</option>)}
              </select>
            </label>
            {plan.importiert && <p className="klein">Geladen am {new Date(plan.importiert).toLocaleDateString('de-DE')}. <button className="link" onClick={() => tue('quelle', () => api.quelleOeffnen(plan.quelle))}>Original ansehen</button></p>}
          </div>
          <StandardListe plan={plan} filter={filter} setFilter={setFilter} beiUnsicher={(s, b) => { setPruefen({ s, b }); window.scrollTo(0, 0) }} />
        </section>
      )}
    </>
  )
}

function Pruefen({ s, b, zu, speichern, quelle }: { s: Standard; b: Bereich; zu: () => void; speichern: (t: Partial<Record<Niveau, string>>) => void; quelle: () => void }) {
  const [texte, setTexte] = useState<Partial<Record<Niveau, string>>>(s.texte)
  return (
    <section className="karte">
      <h2>Wortlaut prüfen: {b.nr} ({s.nr || '?'})</h2>
      <p>Bitte mit dem Original vergleichen. Niveaus ohne Standard bleiben leer. <button className="link" onClick={quelle}>Original ansehen</button></p>
      {NIVEAUS.map((n) => <label key={n} className="feld">Niveau {n}<textarea rows={2} value={texte[n] ?? ''} onChange={(e) => setTexte({ ...texte, [n]: e.target.value })} /></label>)}
      <div className="knoepfe"><button className="haupt" onClick={() => speichern(texte)}>Wortlaut bestätigen</button><button onClick={zu}>Abbrechen</button></div>
    </section>
  )
}
