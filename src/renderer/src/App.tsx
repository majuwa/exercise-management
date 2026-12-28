import { useCallback, useEffect, useState } from 'react'
import type { Arbeitsblatt, Bildungsplan, Status, Uebung } from '../../shared/types'
import { api, geld } from './api'
import { Meldung } from './ui/teile'
import { Blaetter } from './views/Blaetter'
import { Blatt } from './views/Blatt'
import { Einstellungen } from './views/Einstellungen'
import { type Entwurf, LEERER_ENTWURF, Neu } from './views/Neu'
import { Plan } from './views/Plan'
import { Uebungen } from './views/Uebungen'

export type Ort = 'blaetter' | 'neu' | 'plan' | 'uebungen' | 'einstellungen'
const ORTE: [Ort, string][] = [
  ['blaetter', 'Arbeitsblätter'], ['neu', 'Neues Blatt'], ['plan', 'Bildungsplan'], ['uebungen', 'Übungen'], ['einstellungen', 'Einstellungen']
]

export function App() {
  const [ort, setOrt] = useState<Ort>('blaetter')
  const [status, setStatus] = useState<Status>()
  const [plaene, setPlaene] = useState<Bildungsplan[]>([])
  const [uebungen, setUebungen] = useState<Uebung[]>([])
  const [blaetter, setBlaetter] = useState<Arbeitsblatt[]>([])
  const [offen, setOffen] = useState<string | null>(null)
  const [entwurf, setEntwurf] = useState<Entwurf>(LEERER_ENTWURF)
  const [meldung, setMeldung] = useState<string | null>(null)
  const [fehler, setFehler] = useState<string | null>(null)

  const laden = useCallback(async () => {
    try {
      const [s, p, u, b] = await Promise.all([api.status(), api.plaene(), api.uebungen(), api.blaetter()])
      setStatus(s); setPlaene(p); setUebungen(u); setBlaetter(b)
    } catch (e) {
      setFehler(e instanceof Error ? e.message : String(e))
    }
  }, [])
  useEffect(() => { void laden() }, [laden])

  if (!status) return fehler ? <main><Meldung>{fehler}</Meldung></main> : null
  const blatt = blaetter.find((b) => b.id === offen)
  const gehe = (o: Ort) => { setOrt(o); setOffen(null); setMeldung(null) }
  const zeige = (b: Arbeitsblatt, text: string | null) => {
    setBlaetter((alt) => [b, ...alt.filter((x) => x.id !== b.id)])
    setOffen(b.id); setOrt('blaetter'); setMeldung(text)
    void api.status().then(setStatus)
  }

  return (
    <div className="app">
      <nav aria-label="Bereiche">
        <div className="logo">Übungsblatt</div>
        {ORTE.map(([o, name]) => (
          <button key={o} aria-current={ort === o ? 'page' : undefined} onClick={() => gehe(o)}>{name}</button>
        ))}
        <div className="monat">
          <span>Diesen Monat</span>
          <b>{geld(status.verbrauchtMonat)}</b>
          <span>von höchstens {geld(status.einstellungen.limit)}</span>
        </div>
      </nav>
      <main>
        {fehler && <Meldung zu={() => setFehler(null)}>{fehler}</Meldung>}
        {ort === 'blaetter' && (blatt
          ? <Blatt key={blatt.id} blatt={blatt} meldung={meldung} zurueck={() => gehe('blaetter')}
              geaendert={(b) => { setBlaetter((alt) => alt.map((x) => (x.id === b.id ? b : x))); void api.status().then(setStatus) }} />
          : <Blaetter blaetter={blaetter} oeffne={(id) => { setOffen(id); setMeldung(null) }} gehe={gehe}
              bereit={{ plan: plaene.length > 0, schluessel: status.schluessel[status.einstellungen.anbieter] }} />)}
        {ort === 'neu' && <Neu entwurf={entwurf} setEntwurf={setEntwurf} plaene={plaene} uebungen={uebungen} status={status} gehe={gehe} fertig={zeige} />}
        {ort === 'plan' && <Plan plaene={plaene} neuGeladen={laden} />}
        {ort === 'uebungen' && <Uebungen uebungen={uebungen} neuGeladen={laden} />}
        {ort === 'einstellungen' && <Einstellungen status={status} setStatus={(s) => { setStatus(s); void laden() }} />}
      </main>
    </div>
  )
}
