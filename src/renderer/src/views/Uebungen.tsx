import { useState } from 'react'
import type { Rechte, Uebung } from '../../../shared/types'
import { api } from '../api'
import { Leer, Meldung, useAktion } from '../ui/teile'

const RECHTE: Record<Rechte, string> = { eigen: 'Selbst erstellt', offen: 'Freie Lizenz (OER)', verlag: 'Verlagsmaterial' }

export function Uebungen({ uebungen, neuGeladen }: { uebungen: Uebung[]; neuGeladen: () => Promise<void> }) {
  const [suche, setSuche] = useState('')
  const [fach, setFach] = useState('')
  const [klasse, setKlasse] = useState('')
  const [ergebnis, setErgebnis] = useState<{ name: string; fehler?: string }[]>([])
  const { laeuft, fehler, tue, vergiss } = useAktion()
  const s = suche.trim().toLocaleLowerCase('de')
  const treffer = uebungen.filter((u) => (!fach || u.fach === fach) && (!klasse || u.klasse === klasse) &&
    (!s || `${u.name} ${u.themen.join(' ')} ${u.teile.map((t) => t.text).join(' ')}`.toLocaleLowerCase('de').includes(s)))
  const werte = (feld: 'fach' | 'klasse') => [...new Set(uebungen.map((u) => u[feld]).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'de', { numeric: true }))
  const hinzufuegen = () => tue('import', async () => { setErgebnis(await api.uebungenImportieren()); await neuGeladen() })
  const knopf = <button className="haupt" disabled={!!laeuft} onClick={hinzufuegen}>{laeuft === 'import' ? 'Dateien werden gelesen …' : 'Übungen hinzufügen'}</button>
  const probleme = ergebnis.filter((e) => e.fehler)
  const gelungen = ergebnis.length - probleme.length

  return (
    <>
      <header><h1>Übungen</h1>{uebungen.length > 0 && knopf}</header>
      {fehler && <Meldung zu={vergiss}>{fehler}</Meldung>}
      {probleme.map((e) => <Meldung key={e.name}><b>{e.name}</b>: {e.fehler}</Meldung>)}
      {gelungen > 0 && <Meldung art="gut" zu={() => setErgebnis([])}>{gelungen === 1 ? 'Eine Datei wurde' : `${gelungen} Dateien wurden`} hinzugefügt. Lege fest, woher das Material stammt, damit du es als Vorlage nutzen kannst.</Meldung>}
      {!uebungen.length
        ? <Leer titel="Eigene Übungen als Vorlage nutzen"><p>PDF, Word, Markdown oder Text. Die App liest den Text auf diesem Computer aus.</p>{knopf}</Leer>
        : (
          <>
            <div className="filter">
              <input type="search" aria-label="Übungen durchsuchen" placeholder="Text und Themen durchsuchen" value={suche} onChange={(e) => setSuche(e.target.value)} />
              <select aria-label="Nach Fach filtern" value={fach} onChange={(e) => setFach(e.target.value)}><option value="">Alle Fächer</option>{werte('fach').map((f) => <option key={f}>{f}</option>)}</select>
              <select aria-label="Nach Klasse filtern" value={klasse} onChange={(e) => setKlasse(e.target.value)}><option value="">Alle Klassen</option>{werte('klasse').map((f) => <option key={f} value={f}>Klasse {f}</option>)}</select>
            </div>
            {!treffer.length && <p className="grau">Keine Übung passt zu dieser Suche.</p>}
            {treffer.map((u) => <Karte key={u.id} u={u} aendere={(f) => tue('aendern', async () => { await api.uebungAendern(u.id, f); await neuGeladen() })}
              entferne={() => tue('entfernen', async () => { await api.uebungEntfernen(u.id); await neuGeladen() })} />)}
          </>
        )}
    </>
  )
}

function Karte({ u, aendere, entferne }: { u: Uebung; entferne: () => void; aendere: (f: Parameters<typeof api.uebungAendern>[1]) => void }) {
  const [fach, setFach] = useState(u.fach)
  const [fragt, setFragt] = useState(false)
  const [themen, setThemen] = useState(u.themen.join(', '))
  return (
    <section className="karte uebungskarte">
      <h2>{u.name}</h2>
      <div className="feldreihe">
        <label className="feld">Herkunft
          <select value={u.rechte} onChange={(e) => aendere({ rechte: e.target.value as Rechte })}>{Object.entries(RECHTE).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
        </label>
        <label className="feld">Fach<input value={fach} onChange={(e) => setFach(e.target.value)} onBlur={() => fach.trim() !== u.fach && aendere({ fach: fach.trim() })} /></label>
        <label className="feld">Klasse
          <select value={u.klasse} onChange={(e) => aendere({ klasse: e.target.value })}><option value="">–</option>{['5', '6', '7', '8', '9', '10'].map((k) => <option key={k}>{k}</option>)}</select>
        </label>
        <label className="feld">Themen, mit Komma getrennt<input value={themen} onChange={(e) => setThemen(e.target.value)} onBlur={() => themen !== u.themen.join(', ') && aendere({ themen: themen.split(',').map((t) => t.trim()).filter(Boolean) })} /></label>
      </div>
      {u.rechte === 'verlag' && <p className="klein">Verlagsmaterial bleibt auf diesem Computer und wird nie an die KI gesendet. Inhalte aus Schulbüchern dürfen Lehrkräfte in der Regel nicht in KI-Systeme eingeben.</p>}
      <details><summary>{u.teile.length} {u.teile.length === 1 ? 'Teil' : 'Teile'} ansehen</summary>{u.teile.map((t, i) => <p key={i} className="vortext">{t.text}</p>)}</details>
      {fragt
        ? <div className="knoepfe"><span>Aus der Sammlung entfernen? Die Datei bleibt im Ordner „vorlagen“.</span><button className="gefahr" onClick={entferne}>Entfernen</button><button onClick={() => setFragt(false)}>Behalten</button></div>
        : <div className="knoepfe"><button aria-label={`${u.name} entfernen`} onClick={() => setFragt(true)}>Entfernen</button></div>}
    </section>
  )
}
