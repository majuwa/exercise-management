import { useEffect, useState } from 'react'
import type { AnbieterId, Modell, Status } from '../../../shared/types'
import { api, geld } from '../api'
import { Meldung, useAktion } from '../ui/teile'

const NAMEN: Record<AnbieterId, string> = { eden: 'Eden AI', openrouter: 'OpenRouter' }
const beispiel = (m: Modell) => geld(2000 * m.preisEin + (1300 + (m.denken && m.denken !== 'none' ? 800 : 0)) * m.preisAus)

export function Einstellungen({ status, setStatus }: { status: Status; setStatus: (s: Status) => void }) {
  const e = status.einstellungen
  const [schluessel, setSchluessel] = useState('')
  const [modelle, setModelle] = useState<Modell[]>([])
  const [limit, setLimit] = useState(String(e.limit).replace('.', ','))
  const { laeuft, fehler, tue, vergiss } = useAktion()
  const speichere = (f: () => Promise<Status>) => tue('speichern', async () => setStatus(await f()))
  const modell = e.modelle[e.anbieter]

  useEffect(() => {
    setModelle([])
    void tue('modelle', async () => setModelle(await api.modelle(e.anbieter)))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [e.anbieter])

  return (
    <>
      <header><h1>Einstellungen</h1></header>
      {fehler && <Meldung zu={vergiss}>{fehler}</Meldung>}
      <section className="karte">
        <h2>KI-Zugang</h2>
        <div className="anbieter" role="radiogroup" aria-label="Anbieter">
          {(['eden', 'openrouter'] as const).map((a) => (
            <label key={a} className={e.anbieter === a ? 'an' : ''}>
              <input type="radio" name="anbieter" checked={e.anbieter === a} onChange={() => { setSchluessel(''); void speichere(() => api.einstellungenSpeichern({ anbieter: a })) }} />
              <span><b>{NAMEN[a]}</b><small>{a === 'eden' ? 'Verarbeitung in der EU laut Anbieter' : 'Verarbeitung in der EU ist nicht garantiert'}</small></span>
            </label>
          ))}
        </div>
        {e.anbieter === 'openrouter' && <Meldung art="hinweis">Anfragen können außerhalb der EU verarbeitet werden. Die App lässt nur Anbieter zu, die die gesendeten Daten nicht sammeln.</Meldung>}
        <form onSubmit={(x) => { x.preventDefault(); void speichere(() => api.schluesselSpeichern(e.anbieter, schluessel)).then(() => setSchluessel('')) }}>
          <label className="feld">Schlüssel (API-Key) für {NAMEN[e.anbieter]}
            <input type="password" autoComplete="off" value={schluessel} onChange={(x) => setSchluessel(x.target.value)} placeholder={status.schluessel[e.anbieter] ? 'Ein Schlüssel ist hinterlegt' : 'Hier einfügen'} />
          </label>
          <p className="klein">{status.schluesselDauerhaft ? 'Der Schlüssel wird verschlüsselt gespeichert, geschützt durch den Schlüsselbund des Computers.' : 'Dieser Computer bietet keinen sicheren Speicher. Der Schlüssel gilt nur, bis du die App beendest.'}</p>
          <div className="knoepfe">
            <button className="haupt" disabled={!schluessel.trim() || !!laeuft}>Schlüssel speichern</button>
            {status.schluessel[e.anbieter] && <button type="button" onClick={() => speichere(() => api.schluesselSpeichern(e.anbieter, ''))}>Schlüssel entfernen</button>}
          </div>
        </form>
        <label className="feld">Modell
          <select value={modell} disabled={!modelle.length} onChange={(x) => speichere(() => api.einstellungenSpeichern({ modelle: { ...e.modelle, [e.anbieter]: x.target.value } }))}>
            {!modelle.some((m) => m.id === modell) && <option value={modell}>{modell}</option>}
            {modelle.map((m) => <option key={m.id} value={m.id}>{m.name}{m.id.endsWith('mistral-5-flash') ? ', Voreinstellung' : ''} (etwa {beispiel(m)} je Blatt)</option>)}
          </select>
        </label>
        <p className="klein">Sortiert vom günstigsten zum teuersten. Günstige Modelle verrechnen sich eher.</p>
      </section>
      <section className="karte">
        <h2>Monatsgrenze</h2>
        <form className="feldreihe" onSubmit={(x) => { x.preventDefault(); const n = Number(limit.replace(',', '.')); if (Number.isFinite(n) && n >= 0 && n <= 1000) void speichere(() => api.einstellungenSpeichern({ limit: n })) }}>
          <label className="feld schmal">Höchstens in US-Dollar<input inputMode="decimal" pattern="\d{1,4}([.,]\d{1,2})?" title="Ein Betrag von 0 bis 1000, zum Beispiel 5 oder 2,50" value={limit} onChange={(x) => setLimit(x.target.value)} /></label>
          <button>Grenze speichern</button>
        </form>
        <p className="klein">In diesem Monat verbraucht: {geld(status.verbrauchtMonat)}. Könnte eine Anfrage die Grenze überschreiten, wird sie nicht gesendet.</p>
      </section>
      <section className="karte">
        <h2>Ordner</h2>
        <p>Bildungspläne, Übungen und Arbeitsblätter liegen in <code>{e.ordner}</code>.</p>
        <button onClick={() => speichere(() => api.ordnerWaehlen())}>Anderen Ordner wählen</button>
      </section>
    </>
  )
}
