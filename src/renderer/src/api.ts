import type { Api } from '../../shared/api'

type Antwort = { wert: unknown } | { fehler: string }
const roh = (window as unknown as { api: Record<string, (...a: unknown[]) => Promise<Antwort>> }).api

/** Ruft den Hauptprozess auf und macht aus gemeldeten Fehlern normale Ausnahmen. */
export const api = new Proxy({} as Api, {
  get: (_, name: string) => async (...args: unknown[]) => {
    const a = await roh[name]!(...args)
    if ('fehler' in a) throw new Error(a.fehler)
    return a.wert
  }
})

/** Kleine Beträge in US-Cent, damit nicht überall 0,00 steht. */
export function geld(dollar: number): string {
  if (dollar === 0) return '0 Cent'
  if (dollar >= 1) return `${dollar.toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} $`
  const cent = dollar * 100
  return cent < 0.01 ? 'unter 0,01 US-Cent' : `${cent.toLocaleString('de-DE', { maximumFractionDigits: cent < 1 ? 2 : 1 })} US-Cent`
}

export const stufenText = (s: string) => `${s.includes('-') ? 'Klassen' : 'Klasse'} ${s.replace(/-/g, '/')}`
