import { useEffect, useMemo, useState } from 'react'
import type { Arbeitsblatt, Auswahl, Bildungsplan, Niveau, Status, Uebung, Vorschau } from '../../../shared/types'
import type { Ort } from '../App'
import { api, geld } from '../api'
import { type Filter, LEERER_FILTER, StandardListe } from '../ui/Standards'
import { Meldung, NiveauWahl, useAktion } from '../ui/teile'

export interface Entwurf {
  plan: string
  filter: Filter
  standards: string[]
  uebungen: Record<string, number[]>
  klasse: string
  niveaus: Niveau[]
  anzahl: number
  wunsch: string
}
export const LEERER_ENTWURF: Entwurf = { plan: '', filter: LEERER_FILTER, standards: [], uebungen: {}, klasse: '', niveaus: ['G', 'M', 'E'], anzahl: 3, wunsch: '' }

export function Neu({ entwurf: e, setEntwurf, plaene, uebungen, status, gehe, fertig }: {
  entwurf: Entwurf
  setEntwurf: (e: Entwurf) => void
  plaene: Bildungsplan[]
  uebungen: Uebung[]
  status: Status
  gehe: (o: Ort) => void
  fertig: (b: Arbeitsblatt, text: string | null) => void
}) {
  const setze = (teil: Partial<Entwurf>) => setEntwurf({ ...e, ...teil })
  const plan = plaene.find((p) => p.id === e.plan) ?? plaene[0]
  const { laeuft, fehler, tue, vergiss } = useAktion()
  const [vorschau, setVorschau] = useState<Vorschau>()
  const [vorschauFehler, setVorschauFehler] = useState<string | null>(null)
  const [neueVariante, setNeueVariante] = useState(false)
  const [zeigeAnfrage, setZeigeAnfrage] = useState(false)
  const [suche, setSuche] = useState('')

  const auswahl = useMemo<Auswahl | null>(() => plan && e.standards.length && e.niveaus.length && e.klasse ? {
    fach: plan.fach, klasse: e.klasse, niveaus: e.niveaus, anzahl: e.anzahl, wunsch: e.wunsch,
    standards: e.standards.map((standard) => ({ plan: plan.id, standard })),
    uebungen: Object.entries(e.uebungen).filter(([, t]) => t.length).map(([id, teile]) => ({ id, teile }))
  } : null, [plan, e.klasse, e.niveaus, e.anzahl, e.wunsch, e.standards, e.uebungen])

  useEffect(() => {
    setVorschauFehler(null)
    if (!auswahl) { setVorschau(undefined); return }
    let aktuell = true
    const uhr = setTimeout(() => {
      api.vorschau(auswahl, neueVariante)
        .then((v) => { if (aktuell) setVorschau(v) })
        .catch((f: Error) => { if (aktuell) { setVorschau(undefined); setVorschauFehler(f.message) } })
    }, 250)
    return () => { aktuell = false; clearTimeout(uhr) }
  }, [auswahl, neueVariante, status])

  if (!plan) {
    return <><header><h1>Neues Blatt</h1></header><div className="leer"><h2>Zuerst ein Fach laden</h2><p>Ein Arbeitsblatt baut immer auf Standards des Bildungsplans auf.</p><button className="haupt" onClick={() => gehe('plan')}>Fach laden</button></div></>
  }

  const stufen = [...new Set(plan.bereiche.filter((b) => b.standards.some((s) => e.standards.includes(s.id))).flatMap((b) => b.stufe.split('-')))]
  const klassen = stufen.length ? stufen : ['5', '6', '7', '8', '9', '10']
  const wechsleStandard = (id: string) => {
    const standards = e.standards.includes(id) ? e.standards.filter((x) => x !== id) : [...e.standards, id]
    const moeglich = plan.bereiche.filter((b) => b.standards.some((s) => standards.includes(s.id))).flatMap((b) => b.stufe.split('-'))
    setze({ standards, klasse: moeglich.includes(e.klasse) ? e.klasse : (moeglich.at(-1) ?? '') })
  }
  const wechsleTeil = (u: Uebung, t: number) => {
    const alt = e.uebungen[u.id] ?? []
    setze({ uebungen: { ...e.uebungen, [u.id]: alt.includes(t) ? alt.filter((x) => x !== t) : [...alt, t].sort((a, b) => a - b) } })
  }
  const passende = uebungen.filter((u) => `${u.name} ${u.fach} ${u.themen.join(' ')} ${u.teile.map((t) => t.text).join(' ')}`.toLocaleLowerCase('de').includes(suche.trim().toLocaleLowerCase('de')))
  const hatSchluessel = status.schluessel[status.einstellungen.anbieter]
  const fehlt = !e.standards.length ? 'Wähle mindestens einen Standard.' : !e.niveaus.length ? 'Wähle mindestens ein Niveau.' : null

  const erzeugen = () => tue('erzeugen', async () => {
    const r = await api.erzeugen(auswahl!, neueVariante)
    setNeueVariante(false)
    fertig(r.blatt, [
      r.verbrauch.ausSpeicher ? 'Dieselbe Anfrage gab es schon. Das Ergebnis kam ohne Kosten aus dem Speicher.' : `Fertig für ${r.verbrauch.geschaetzt ? 'etwa ' : ''}${geld(r.verbrauch.kosten)} (${r.verbrauch.tokensEin} Token gesendet, ${r.verbrauch.tokensAus} erhalten).`,
      r.hinweis
    ].filter(Boolean).join(' '))
  })

  return (
    <>
      <header><h1>Neues Blatt</h1></header>
      <div className="zweispaltig">
        <div>
          <section className="karte">
            <h2>Standards</h2>
            <div className="feldreihe">
              <label className="feld">Fach
                <select value={plan.id} onChange={(x) => setze({ plan: x.target.value, standards: [], filter: LEERER_FILTER, klasse: '' })}>
                  {plaene.map((p) => <option key={p.id} value={p.id}>{p.fach} ({p.version})</option>)}
                </select>
              </label>
            </div>
            <StandardListe plan={plan} filter={e.filter} setFilter={(filter) => setze({ filter })} gewaehlt={e.standards} wechsle={wechsleStandard} beiUnsicher={() => gehe('plan')} />
          </section>

          <section className="karte">
            <h2>Eigene Übungen als Vorlage</h2>
            {!uebungen.length
              ? <p className="grau">Noch keine Übungen vorhanden. Es geht auch ohne. <button className="link" onClick={() => gehe('uebungen')}>Übungen hinzufügen</button></p>
              : <div className="filter"><input type="search" aria-label="Übungen durchsuchen" placeholder="Übungen durchsuchen" value={suche} onChange={(x) => setSuche(x.target.value)} /></div>}
            {passende.map((u) => u.rechte === 'verlag'
              ? <div key={u.id} className="gesperrt"><b>{u.name}</b><p>Verlagsmaterial: Der Text wird nicht an die KI gesendet. Beschreibe die Aufgabenart im Wunsch mit eigenen Worten.</p></div>
              : (
                <details key={u.id} className="uebung">
                  <summary><b>{u.name}</b> <small>{e.uebungen[u.id]?.length ? `${e.uebungen[u.id]!.length} von ${u.teile.length} gewählt` : `${u.teile.length} ${u.teile.length === 1 ? 'Teil' : 'Teile'}`}</small></summary>
                  {u.teile.map((t, i) => (
                    <label key={i} className="teil"><input type="checkbox" checked={e.uebungen[u.id]?.includes(i) ?? false} onChange={() => wechsleTeil(u, i)} /><span className="vortext">{t.text}</span></label>
                  ))}
                </details>
              ))}
          </section>
        </div>

        <aside>
          <section className="karte">
            <h2>Was soll entstehen?</h2>
            <label className="feld">Wunsch
              <textarea rows={6} maxLength={4000} value={e.wunsch} onChange={(x) => setze({ wunsch: x.target.value })} placeholder="z. B. Gleiche Aufgabenart mit neuen Zahlen, Thema Fußball, am Ende eine Knobelaufgabe" />
            </label>
            <p className="klein">Bitte keine Namen oder andere Angaben über Schülerinnen und Schüler eintragen.</p>
            <div className="feldreihe">
              <label className="feld">Klasse
                <select value={e.klasse} onChange={(x) => setze({ klasse: x.target.value })}>
                  {!e.klasse && <option value="">–</option>}
                  {klassen.map((k) => <option key={k}>{k}</option>)}
                </select>
              </label>
              <label className="feld">Aufgaben
                <input type="number" min={1} max={10} value={e.anzahl} onChange={(x) => setze({ anzahl: Math.min(10, Math.max(1, Math.round(Number(x.target.value)) || 1)) })} />
              </label>
            </div>
            <NiveauWahl wert={e.niveaus} setze={(niveaus) => setze({ niveaus })} />

            <hr />
            {fehlt && <p className="grau">{fehlt}</p>}
            {vorschauFehler && <Meldung>{vorschauFehler}</Meldung>}
            {vorschau && (
              <div className="kosten">
                {vorschau.imSpeicher
                  ? <p><b>Kostenlos</b>, denn dieses Ergebnis ist schon gespeichert.</p>
                  : <p><b>Etwa {geld(vorschau.kosten)}</b>, höchstens {geld(vorschau.kostenMax)}<br /><small>rund {vorschau.tokensEin.toLocaleString('de-DE')} Token senden, {vorschau.tokensAus.toLocaleString('de-DE')} erhalten</small></p>}
                {(vorschau.imSpeicher || neueVariante) && <label className="haken"><input type="checkbox" checked={neueVariante} onChange={(x) => setNeueVariante(x.target.checked)} /> Neue Variante erzeugen</label>}
              </div>
            )}
            {fehler && <Meldung zu={vergiss}>{fehler}</Meldung>}
            {!hatSchluessel && <p>Für {status.einstellungen.anbieter === 'eden' ? 'Eden AI' : 'OpenRouter'} fehlt noch der Schlüssel. <button className="link" onClick={() => gehe('einstellungen')}>Eintragen</button></p>}
            <button className="haupt breit" disabled={!auswahl || !vorschau || !!laeuft || (!hatSchluessel && !vorschau.imSpeicher)} onClick={erzeugen}>{laeuft ? 'Aufgaben entstehen …' : 'Arbeitsblatt erzeugen'}</button>
            {vorschau && <button className="link" aria-expanded={zeigeAnfrage} onClick={() => setZeigeAnfrage(!zeigeAnfrage)}>{zeigeAnfrage ? 'Anfrage ausblenden' : 'Was wird gesendet?'}</button>}
            {vorschau && zeigeAnfrage && (
              <div className="anfrage">
                <h3>Deine Auswahl</h3><pre>{vorschau.anfrage}</pre>
                <h3>Feste Regeln</h3><pre>{vorschau.regeln}</pre>
                <details><summary>Vollständige technische Anfrage</summary><pre>{vorschau.roh}</pre></details>
              </div>
            )}
          </section>
        </aside>
      </div>
    </>
  )
}
