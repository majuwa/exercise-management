import type { AnbieterId, Modell } from '../../shared/types'

export interface Zugang { basis: string; schluessel: string; laden: typeof fetch }

export const VORGABEN: Record<AnbieterId, { name: string; basis: string; modell: string }> = {
  eden: { name: 'Eden AI', basis: 'https://api.eu.edenai.run/v3', modell: 'mistral-5-flash' },
  openrouter: { name: 'OpenRouter', basis: 'https://openrouter.ai/api/v1', modell: 'mistralai/mistral-5-flash' }
}

const STUFEN = ['none', 'minimal', 'low', 'medium', 'high']
const kleinste = (stufen: unknown) => STUFEN.find((s) => Array.isArray(stufen) && stufen.includes(s))

/* eslint-disable @typescript-eslint/no-explicit-any */
export async function ladeModelle(anbieter: AnbieterId, basis: string, laden: typeof fetch): Promise<Modell[]> {
  const antwort = await laden(`${basis}/models`, { signal: AbortSignal.timeout(30_000) })
  if (!antwort.ok) throw new Error(`${VORGABEN[anbieter].name} liefert keine Modellliste (Fehler ${antwort.status}).`)
  const { data } = (await antwort.json()) as { data: any[] }
  const modelle = anbieter === 'eden' ? data.map(ausEden) : data.map(ausOpenRouter)
  return modelle.filter((m): m is Modell => !!m && m.preisEin >= 0 && m.preisAus > 0).sort((a, b) => a.preisAus - b.preisAus)
}

function ausEden(m: any): Modell | null {
  if (m.mode !== 'chat' || !m.capabilities?.supports_response_schema || !m.regions?.some((r: any) => r.code === 'eu')) return null
  // Der Preis kann je Region abweichen. Der höchste EU-Preis hält Schätzung und Monatsgrenze auf der sicheren Seite.
  const eu = (m.endpoints ?? []).filter((e: any) => e.regions?.some((r: any) => r.code === 'eu')).map((e: any) => e.pricing).filter(Boolean)
  const preise = eu.length ? eu : [m.pricing ?? {}]
  const max = (feld: string) => Math.max(...preise.map((p: any) => Number(p[feld] ?? 0)))
  const denken = m.capabilities.supports_reasoning ? kleinste(m.reasoning?.supported_efforts) : undefined
  return { id: m.id, name: m.id, preisEin: max('input_cost_per_token'), preisAus: max('output_cost_per_token'), ...(denken ? { denken } : {}) }
}

function ausOpenRouter(m: any): Modell | null {
  if (!m.supported_parameters?.includes('structured_outputs')) return null
  const denken = m.supported_parameters.includes('reasoning') ? (kleinste(m.reasoning?.supported_efforts) ?? 'low') : undefined
  return { id: m.id, name: m.name ?? m.id, preisEin: Number(m.pricing?.prompt), preisAus: Number(m.pricing?.completion), ...(denken ? { denken } : {}) }
}

export interface Nachricht { regeln: string; anfrage: string; schema: unknown; maxTokens: number }

export function baueKoerper(anbieter: AnbieterId, modell: Modell, n: Nachricht) {
  return {
    model: modell.id,
    messages: [{ role: 'system', content: n.regeln }, { role: 'user', content: n.anfrage }],
    response_format: { type: 'json_schema', json_schema: { name: 'arbeitsblatt', strict: true, schema: n.schema } },
    max_tokens: n.maxTokens,
    ...(anbieter === 'openrouter'
      ? {
          provider: { data_collection: 'deny', require_parameters: true },
          usage: { include: true },
          ...(modell.denken ? { reasoning: { effort: modell.denken } } : {})
        }
      : modell.denken ? { reasoning_effort: modell.denken } : {})
  }
}

export interface Antwort { text: string; tokensEin: number; tokensAus: number; kosten: number; geschaetzt: boolean; abgeschnitten: boolean }

export async function frage(anbieter: AnbieterId, modell: Modell, koerper: unknown, z: Zugang): Promise<Antwort> {
  let antwort: Response
  try {
    antwort = await z.laden(`${z.basis}/chat/completions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${z.schluessel}` },
      body: JSON.stringify(koerper),
      signal: AbortSignal.timeout(180_000)
    })
  } catch {
    throw new Error(`${VORGABEN[anbieter].name} ist nicht erreichbar. Bitte die Internetverbindung prüfen.`)
  }
  if (!antwort.ok) throw new Error(fehlertext(anbieter, modell, antwort.status))
  const d = (await antwort.json()) as any
  const wahl = d.choices?.[0]
  const text = wahl?.message?.content
  const tokensEin = Number(d.usage?.prompt_tokens ?? 0)
  const tokensAus = Number(d.usage?.completion_tokens ?? 0)
  const genannt = d.usage?.cost ?? d.cost
  const berechnet = tokensEin * modell.preisEin + tokensAus * modell.preisAus
  return {
    text: typeof text === 'string' ? text : '',
    tokensEin, tokensAus,
    kosten: typeof genannt === 'number' ? genannt : berechnet,
    geschaetzt: typeof genannt !== 'number',
    abgeschnitten: wahl?.finish_reason === 'length'
  }
}

function fehlertext(anbieter: AnbieterId, modell: Modell, status: number): string {
  const name = VORGABEN[anbieter].name
  if (status === 401 || status === 403) return `${name} hat den Schlüssel nicht angenommen. Bitte in den Einstellungen prüfen.`
  if (status === 402) return `Das Guthaben bei ${name} reicht nicht aus.`
  if (status === 451) return `Das Modell „${modell.id}“ ist in der EU nicht verfügbar. Es wurde nichts gesendet. Bitte ein anderes Modell wählen.`
  if (status === 404) return `${name} kann „${modell.id}“ mit den Datenschutzvorgaben der App nicht anbieten. Bitte ein anderes Modell wählen.`
  if (status === 429) return `${name} ist gerade überlastet. Bitte in einer Minute noch einmal versuchen.`
  return `${name} meldet einen Fehler (${status}). Bitte später noch einmal versuchen.`
}
