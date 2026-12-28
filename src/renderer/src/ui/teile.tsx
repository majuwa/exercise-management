import { type ReactNode, useState } from 'react'
import { alsHtml } from '../../../shared/rendern'
import { type Niveau, NIVEAUS } from '../../../shared/types'

/** Aufgabentext mit Formeln. alsHtml maskiert alles außer dem, was KaTeX selbst erzeugt. */
export const Text = ({ children }: { children: string }) => <span dangerouslySetInnerHTML={{ __html: alsHtml(children) }} />

export function Meldung({ art = 'fehler', children, zu }: { art?: 'fehler' | 'hinweis' | 'gut'; children: ReactNode; zu?: () => void }) {
  return (
    <div className={`meldung ${art}`} role={art === 'fehler' ? 'alert' : 'status'}>
      <div>{children}</div>
      {zu && <button className="still" onClick={zu} aria-label="Meldung schließen">×</button>}
    </div>
  )
}

export function Leer({ titel, children }: { titel: string; children?: ReactNode }) {
  return <div className="leer"><h2>{titel}</h2>{children}</div>
}

export const Marke = ({ n }: { n: Niveau }) => <span className={`marke n${n}`}>{n}</span>

export function NiveauWahl({ wert, setze }: { wert: Niveau[]; setze: (n: Niveau[]) => void }) {
  const namen = { G: 'grundlegend', M: 'mittel', E: 'erweitert' }
  return (
    <div className="niveaus" role="group" aria-label="Niveaus">
      {NIVEAUS.map((n) => (
        <label key={n} className={wert.includes(n) ? 'an' : ''}>
          <input type="checkbox" checked={wert.includes(n)} onChange={(e) => setze(NIVEAUS.filter((x) => (x === n ? e.target.checked : wert.includes(x))))} />
          <Marke n={n} /> {namen[n]}
        </label>
      ))}
    </div>
  )
}

/** Führt eine Aktion aus und hält fest, ob sie läuft und woran sie gescheitert ist. */
export function useAktion() {
  const [laeuft, setLaeuft] = useState<string | null>(null)
  const [fehler, setFehler] = useState<string | null>(null)
  async function tue<T>(name: string, f: () => Promise<T>): Promise<T | undefined> {
    setLaeuft(name)
    setFehler(null)
    try {
      return await f()
    } catch (e) {
      setFehler(e instanceof Error ? e.message : String(e))
      return undefined
    } finally {
      setLaeuft(null)
    }
  }
  return { laeuft, fehler, tue, vergiss: () => setFehler(null) }
}
