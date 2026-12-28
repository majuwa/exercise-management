import type {
  AnbieterId, Arbeitsblatt, Auswahl, Bildungsplan, Einstellungen, FachEintrag, Modell, Niveau, Rechte, Status, Uebung, Verbrauch, Vorschau
} from './types'

export interface Erzeugt {
  blatt: Arbeitsblatt
  verbrauch: Verbrauch
  /** Gesetzt, wenn weniger Aufgaben brauchbar waren als gewünscht. */
  hinweis?: string
}

/** Alles, was die Oberfläche vom Hauptprozess verlangen kann. */
export interface Api {
  status(): Promise<Status>
  einstellungenSpeichern(e: Partial<Omit<Einstellungen, 'ordner'>>): Promise<Status>
  ordnerWaehlen(): Promise<Status>
  schluesselSpeichern(anbieter: AnbieterId, schluessel: string): Promise<Status>
  modelle(anbieter: AnbieterId): Promise<Modell[]>

  faecher(): Promise<FachEintrag[]>
  plaene(): Promise<Bildungsplan[]>
  planImportieren(fachId: string): Promise<Bildungsplan>
  standardBestaetigen(plan: string, standard: string, texte: Partial<Record<Niveau, string>>): Promise<Bildungsplan>
  quelleOeffnen(url: string): Promise<void>

  uebungen(): Promise<Uebung[]>
  /** Öffnet den Dateidialog; gibt je Datei ein Ergebnis zurück. */
  uebungenImportieren(): Promise<{ name: string; uebung?: Uebung; fehler?: string }[]>
  uebungAendern(id: string, felder: { name?: string; rechte?: Rechte; fach?: string; klasse?: string; themen?: string[] }): Promise<Uebung>
  uebungEntfernen(id: string): Promise<void>

  vorschau(a: Auswahl, neu: boolean): Promise<Vorschau>
  erzeugen(a: Auswahl, neu: boolean): Promise<Erzeugt>
  aufgabeVorschau(blatt: string, index: number, wunsch: string): Promise<Vorschau>
  aufgabeNeu(blatt: string, index: number, wunsch: string): Promise<Erzeugt>

  blaetter(): Promise<Arbeitsblatt[]>
  blattSpeichern(b: Arbeitsblatt): Promise<Arbeitsblatt>
  exportieren(id: string): Promise<string[]>
  dateiOeffnen(pfad: string, imFinder: boolean): Promise<void>
}

export const KANAELE = [
  'status', 'einstellungenSpeichern', 'ordnerWaehlen', 'schluesselSpeichern', 'modelle',
  'faecher', 'plaene', 'planImportieren', 'standardBestaetigen', 'quelleOeffnen',
  'uebungen', 'uebungenImportieren', 'uebungAendern', 'uebungEntfernen',
  'vorschau', 'erzeugen', 'aufgabeVorschau', 'aufgabeNeu',
  'blaetter', 'blattSpeichern', 'exportieren', 'dateiOeffnen'
] as const satisfies readonly (keyof Api)[]
