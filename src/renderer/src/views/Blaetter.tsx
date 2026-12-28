import type { Arbeitsblatt } from '../../../shared/types'
import type { Ort } from '../App'
import { Marke, Text } from '../ui/teile'

export function Blaetter({ blaetter, oeffne, gehe, bereit }: {
  blaetter: Arbeitsblatt[]
  oeffne: (id: string) => void
  gehe: (o: Ort) => void
  bereit: { plan: boolean; schluessel: boolean }
}) {
  return (
    <>
      <header><h1>Arbeitsblätter</h1>{blaetter.length > 0 && <button className="haupt" onClick={() => gehe('neu')}>Neues Blatt</button>}</header>
      {!blaetter.length && (
        <ol className="start">
          <li className={bereit.plan ? 'fertig' : ''}>
            <div><h2>Bildungsplan laden</h2><p>Fach auswählen. Die App liest die Standards von der Seite des Kultusministeriums.</p></div>
            <button onClick={() => gehe('plan')}>{bereit.plan ? 'Ansehen' : 'Fach laden'}</button>
          </li>
          <li className={bereit.schluessel ? 'fertig' : ''}>
            <div><h2>KI-Zugang eintragen</h2><p>Du brauchst ein Konto mit Guthaben bei Eden AI oder OpenRouter.</p></div>
            <button onClick={() => gehe('einstellungen')}>{bereit.schluessel ? 'Ansehen' : 'Schlüssel eintragen'}</button>
          </li>
          <li>
            <div><h2>Erstes Blatt erstellen</h2><p>Standards und eigene Übungen auswählen, Wunsch beschreiben, PDF erhalten.</p></div>
            <button className="haupt" onClick={() => gehe('neu')}>Neues Blatt</button>
          </li>
        </ol>
      )}
      <ul className="liste">
        {blaetter.map((b) => {
          const offen = b.aufgaben.filter((a) => !a.geprueft).length
          return (
            <li key={b.id}>
              <button onClick={() => oeffne(b.id)}>
                <b><Text>{b.titel}</Text></b>
                <span>{b.fach} · Klasse {b.klasse} · {b.aufgaben.length} {b.aufgaben.length === 1 ? 'Aufgabe' : 'Aufgaben'}</span>
                <span className="marken">{b.niveaus.map((n) => <Marke key={n} n={n} />)}</span>
                <span className={offen ? 'offen' : 'grau'}>{offen ? `${offen} ungeprüft` : 'geprüft'}</span>
                <time>{new Date(b.geaendert).toLocaleDateString('de-DE')}</time>
              </button>
            </li>
          )
        })}
      </ul>
    </>
  )
}
