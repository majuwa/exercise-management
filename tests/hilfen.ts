import type { Aufgabe } from '../src/shared/types'

export function aufgabe(titel: string): Aufgabe {
  const teil = { zusatz: '', items: [{ f: '$\\frac{1}{4}+\\frac{1}{4}=$', l: 'LOESUNG $\\frac{1}{2}$' }, { f: '3 + 4 =', l: '7' }] }
  return structuredClone({ titel, auftrag: 'Berechne.', zeilen: 0, niveaus: { G: teil, M: teil, E: teil } })
}

const eden = (id: string, regionen: string[], schema = true) => ({
  id, mode: 'chat', capabilities: { supports_response_schema: schema, supports_reasoning: true }, reasoning: { supported_efforts: ['low', 'high'] },
  regions: regionen.map((code) => ({ code })), pricing: { input_cost_per_token: 8.4e-8, output_cost_per_token: 2.4e-7 },
  endpoints: regionen.map((code) => ({ regions: [{ code }], pricing: { input_cost_per_token: code === 'eu' ? 9.24e-8 : 8.4e-8, output_cost_per_token: code === 'eu' ? 2.64e-7 : 2.4e-7 } }))
})
export const edenModelle = { data: [eden('mistral-5-flash', ['eu', 'global']), eden('nur-usa', ['us']), eden('ohne-schema', ['eu'], false)] }
export const openrouterModelle = {
  data: [{ id: 'mistralai/mistral-5-flash', name: 'Mistral 5 Flash', pricing: { prompt: '0.000000084', completion: '0.00000024' }, supported_parameters: ['structured_outputs', 'reasoning'] }]
}
