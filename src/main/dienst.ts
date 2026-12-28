import { createHash, randomUUID } from 'node:crypto'
import { readFile, rm } from 'node:fs/promises'
import { basename, extname, join, relative } from 'node:path'
import { z } from 'zod'
import type { Erzeugt } from '../shared/api'
import {
  type AnbieterId, type Arbeitsblatt, type Aufgabe, type Auswahl, type Bildungsplan, type Einstellungen, type FachEintrag,
  type Modell, type Niveau, NIVEAUS, type Rechte, type Status, type Uebung, type Verbrauch, type Vorschau,
  aufgabeSchema, auswahlSchema, blattSchema, einstellungenSchema, planSchema, RECHTE, uebungSchema
} from '../shared/types'
import { antwortSchema, type Inhalt, lesAntwort, REGELN, schaetzeAusgabe, schaetzeTokens, schreibeAnfrage } from './ai/anfrage'
import { baueKoerper, frage, ladeModelle, VORGABEN } from './ai/anbieter'
import { importiere, ladeFaecher } from './curriculum/import'
import { leseMarkdown } from './curriculum/lesen'
import { dateiname, kopiereNeu, leseJson, liste, schreibeJson, schreibeNeu } from './dateien'
import { leseText, teile } from './exercises/text'
import { dokument, loesungsblatt, schuelerblatt } from './pdf/vorlage'

export interface Umgebung {
  /** Eigener Datenordner der App: Einstellungen, Schlüssel, Kosten, Zwischenspeicher. */
  appDaten: string
  standardOrdner: string
  laden: typeof fetch
  tresor: { sicher: () => boolean; verschluesseln: (s: string) => Buffer; entschluesseln: (b: Buffer) => string }
  drucken: (html: string) => Promise<Uint8Array>
  katexCss: () => Promise<string>
  /** Nur für Tests: andere Adressen statt der echten. */
  adressen?: Partial<Record<AnbieterId | 'bildungsplan', string>>
  pause?: number
}

const kostenSchema = z.array(z.object({ zeit: z.string(), anbieter: z.string(), modell: z.string(), tokensEin: z.number(), tokensAus: z.number(), kosten: z.number(), geschaetzt: z.boolean() }))
const speicherSchema = z.object({ titel: z.string(), aufgaben: z.array(aufgabeSchema) })
const uebungFelder = z.object({
  name: z.string().trim().min(1).max(200), rechte: z.enum(RECHTE), fach: z.string().max(100), klasse: z.string().max(20), themen: z.array(z.string().max(60)).max(20)
}).partial().strict()

interface Vorbereitet { inhalt: Inhalt; modell: Modell; anbieter: AnbieterId; koerper: ReturnType<typeof baueKoerper>; vorschau: Vorschau; hash: string }

export class Dienst {
  private fluechtig = new Map<AnbieterId, string>()
  private modellListe = new Map<AnbieterId, Modell[]>()
  private faecherListe: FachEintrag[] = []
  private laeuft = false

  constructor(private u: Umgebung) {}

  // --- Einstellungen und Schlüssel ---

  private pfad = (...p: string[]) => join(this.u.appDaten, ...p)

  async einstellungen(): Promise<Einstellungen> {
    return (await leseJson(this.pfad('einstellungen.json'), einstellungenSchema)) ?? {
      ordner: this.u.standardOrdner, anbieter: 'eden',
      modelle: { eden: VORGABEN.eden.modell, openrouter: VORGABEN.openrouter.modell }, limit: 5
    }
  }

  async status(): Promise<Status> {
    const gespeichert = await this.schluesselDatei()
    const hat = (a: AnbieterId) => this.fluechtig.has(a) || !!gespeichert[a]
    return {
      einstellungen: await this.einstellungen(),
      schluessel: { eden: hat('eden'), openrouter: hat('openrouter') },
      schluesselDauerhaft: this.u.tresor.sicher(),
      verbrauchtMonat: await this.verbrauchtMonat()
    }
  }

  async einstellungenSpeichern(neu: Partial<Einstellungen>): Promise<Status> {
    await schreibeJson(this.pfad('einstellungen.json'), einstellungenSchema.parse({ ...(await this.einstellungen()), ...neu }))
    return this.status()
  }

  private async schluesselDatei(): Promise<Partial<Record<AnbieterId, string>>> {
    return (await leseJson(this.pfad('schluessel.json'), z.object({ eden: z.string(), openrouter: z.string() }).partial())) ?? {}
  }

  async schluesselSpeichern(anbieter: AnbieterId, schluessel: string): Promise<Status> {
    const s = schluessel.trim()
    const datei = await this.schluesselDatei()
    delete datei[anbieter]
    this.fluechtig.delete(anbieter)
    if (s && this.u.tresor.sicher()) datei[anbieter] = this.u.tresor.verschluesseln(s).toString('base64')
    else if (s) this.fluechtig.set(anbieter, s)
    await schreibeJson(this.pfad('schluessel.json'), datei)
    return this.status()
  }

  private async schluessel(a: AnbieterId): Promise<string> {
    const fluechtig = this.fluechtig.get(a)
    if (fluechtig) return fluechtig
    const s = (await this.schluesselDatei())[a]
    if (!s) throw new Error(`Für ${VORGABEN[a].name} ist noch kein Schlüssel hinterlegt. Das geht in den Einstellungen.`)
    try {
      return this.u.tresor.entschluesseln(Buffer.from(s, 'base64'))
    } catch {
      throw new Error(`Der gespeicherte Schlüssel für ${VORGABEN[a].name} ist nicht mehr lesbar. Bitte in den Einstellungen neu eingeben.`)
    }
  }

  private basis = (a: AnbieterId) => this.u.adressen?.[a] ?? VORGABEN[a].basis

  async modelle(anbieter: AnbieterId): Promise<Modell[]> {
    let liste = this.modellListe.get(anbieter)
    if (!liste) {
      liste = await ladeModelle(anbieter, this.basis(anbieter), this.u.laden)
      this.modellListe.set(anbieter, liste)
    }
    return liste
  }

  // --- Bildungsplan ---

  private quelle() {
    return {
      pause: this.u.pause ?? 400,
      ...(this.u.adressen?.bildungsplan ? { basis: this.u.adressen.bildungsplan } : {}),
      laden: async (url: string) => {
        const a = await this.u.laden(url, { signal: AbortSignal.timeout(60_000) }).catch(() => {
          throw new Error('bildungsplaene-bw.de ist nicht erreichbar. Bitte die Internetverbindung prüfen. Bereits geladene Pläne bleiben nutzbar.')
        })
        if (!a.ok) throw new Error(`bildungsplaene-bw.de meldet einen Fehler (${a.status}). Bitte später noch einmal versuchen.`)
        return a.text()
      }
    }
  }

  async faecher(): Promise<FachEintrag[]> {
    if (!this.faecherListe.length) this.faecherListe = await ladeFaecher(this.quelle())
    return this.faecherListe
  }

  private async planOrdner() { return join((await this.einstellungen()).ordner, 'bildungsplan') }

  async planImportieren(fachId: string): Promise<Bildungsplan> {
    const fach = (await this.faecher()).find((f) => f.id === fachId)
    if (!fach) throw new Error('Dieses Fach ist nicht bekannt.')
    const plan = await importiere(fach, this.quelle())
    await schreibeJson(join(await this.planOrdner(), 'importiert', `${plan.id}.json`), plan)
    return plan
  }

  async plaene(): Promise<Bildungsplan[]> {
    const ordner = await this.planOrdner()
    const plaene: Bildungsplan[] = []
    for (const d of (await liste(join(ordner, 'importiert'))).filter((d) => d.endsWith('.json'))) {
      const p = await leseJson(join(ordner, 'importiert', d), planSchema)
      if (p) plaene.push(p)
    }
    // Fachpläne, die der Planungs-Workflow schon als Markdown abgelegt hat.
    for (const fach of await liste(join(ordner, 'SEK1'))) {
      const stufen = (await liste(join(ordner, 'SEK1', fach))).filter((d) => /^\d[\d-]*\.md$/.test(d))
      if (!stufen.length || !/^\w+$/.test(fach)) continue
      const bereiche = (await Promise.all(stufen.map(async (d) =>
        leseMarkdown(await readFile(join(ordner, 'SEK1', fach, d), 'utf8'), d.slice(0, -3))))).flat().filter((b) => b.standards.length)
      if (bereiche.length) plaene.push({ id: `md-SEK1-${fach}`, code: fach, fach, version: 'aus dem Ordner', quelle: '', importiert: '', bereiche, meldungen: [] })
    }
    return plaene.sort((a, b) => a.fach.localeCompare(b.fach, 'de') || a.version.localeCompare(b.version))
  }

  async standardBestaetigen(planId: string, standardId: string, texte: Partial<Record<Niveau, string>>): Promise<Bildungsplan> {
    const plan = (await this.plaene()).find((p) => p.id === planId)
    const standard = plan?.bereiche.flatMap((b) => b.standards).find((s) => s.id === standardId)
    if (!plan || !standard) throw new Error('Dieser Standard wurde nicht gefunden.')
    if (plan.id.startsWith('md-')) throw new Error('Dieser Plan kommt aus einer Datei im Ordner. Bitte den Wortlaut dort berichtigen.')
    standard.texte = Object.fromEntries(NIVEAUS.map((n) => [n, texte[n]?.trim()]).filter(([, t]) => t))
    if (!Object.keys(standard.texte).length) throw new Error('Bitte den Wortlaut für mindestens ein Niveau eintragen.')
    delete standard.unsicher
    await schreibeJson(join(await this.planOrdner(), 'importiert', `${plan.id}.json`), plan)
    return plan
  }

  // --- Übungen ---

  private async vorlagen() { return join((await this.einstellungen()).ordner, 'vorlagen') }

  async uebungen(): Promise<Uebung[]> {
    const ordner = join(await this.vorlagen(), 'bibliothek')
    const alle = await Promise.all((await liste(ordner)).filter((d) => d.endsWith('.json')).map((d) => leseJson(join(ordner, d), uebungSchema)))
    return alle.filter((x) => x !== null).sort((a, b) => b.importiert.localeCompare(a.importiert))
  }

  async uebungImportieren(quelle: string): Promise<Uebung> {
    const ordner = await this.vorlagen()
    const text = await leseText(quelle)
    // Liegt die Datei schon im Vorlagenordner, wird sie nicht noch einmal kopiert.
    const rel = relative(ordner, quelle)
    const datei = rel && !rel.startsWith('..') && !/^([/\\]|[A-Za-z]:)/.test(rel) ? quelle : await kopiereNeu(quelle, ordner, basename(quelle))
    const uebung: Uebung = {
      id: randomUUID(), name: basename(quelle, extname(quelle)), datei: relative(ordner, datei), rechte: 'verlag',
      fach: '', klasse: '', themen: [], importiert: new Date().toISOString(), teile: teile(text)
    }
    await schreibeJson(join(ordner, 'bibliothek', `${uebung.id}.json`), uebung)
    return uebung
  }

  /** Nacheinander, damit zwei schnelle Änderungen an einer Übung sich nicht überschreiben. */
  uebungAendern(id: string, felder: { name?: string; rechte?: Rechte; fach?: string; klasse?: string; themen?: string[] }): Promise<Uebung> {
    const lauf = this.uebungsAenderung.then(() => this.aendereUebung(id, felder))
    this.uebungsAenderung = lauf.catch(() => {})
    return lauf
  }

  /** Entfernt nur den Eintrag der Sammlung. Die Datei im Vorlagenordner bleibt liegen. */
  uebungEntfernen(id: string): Promise<void> {
    const lauf = this.uebungsAenderung.then(async () => {
      const u = (await this.uebungen()).find((x) => x.id === id)
      if (u) await rm(join(await this.vorlagen(), 'bibliothek', `${u.id}.json`), { force: true })
    })
    this.uebungsAenderung = lauf.catch(() => {})
    return lauf
  }

  private uebungsAenderung: Promise<unknown> = Promise.resolve()

  private async aendereUebung(id: string, felder: object): Promise<Uebung> {
    const alt = (await this.uebungen()).find((x) => x.id === id)
    if (!alt) throw new Error('Diese Übung wurde nicht gefunden.')
    const neu = uebungSchema.parse({ ...alt, ...uebungFelder.parse(felder) })
    await schreibeJson(join(await this.vorlagen(), 'bibliothek', `${alt.id}.json`), neu)
    return neu
  }

  // --- Anfragen an das Modell ---

  private async verbrauchtMonat(): Promise<number> {
    const jetzt = new Date()
    return ((await leseJson(this.pfad('kosten.json'), kostenSchema)) ?? [])
      .filter((k) => { const d = new Date(k.zeit); return d.getFullYear() === jetzt.getFullYear() && d.getMonth() === jetzt.getMonth() })
      .reduce((s, k) => s + k.kosten, 0)
  }

  private async inhaltAus(roh: Auswahl): Promise<Inhalt> {
    const a = auswahlSchema.parse(roh)
    const plaene = await this.plaene()
    const standards = a.standards.map(({ plan, standard }) => {
      const p = plaene.find((x) => x.id === plan)
      const b = p?.bereiche.find((x) => x.standards.some((s) => s.id === standard))
      const s = b?.standards.find((x) => x.id === standard)
      if (!p || !b || !s) throw new Error('Ein gewählter Standard wurde nicht gefunden.')
      const bezug = `${b.nr} (${s.nr})`
      if (s.unsicher) throw new Error(`Standard ${bezug} ist noch nicht bestätigt. Bitte zuerst im Bildungsplan den Wortlaut prüfen.`)
      if (!a.niveaus.some((n) => s.texte[n])) throw new Error(`Standard ${bezug} gibt es auf den gewählten Niveaus nicht.`)
      return { id: s.id, bezug, texte: Object.fromEntries(a.niveaus.filter((n) => s.texte[n]).map((n) => [n, s.texte[n]!])) }
    })
    const uebungen = await this.uebungen()
    const vorlagen = a.uebungen.flatMap(({ id, teile }) => {
      const x = uebungen.find((y) => y.id === id)
      if (!x) throw new Error('Eine gewählte Übung wurde nicht gefunden.')
      if (x.rechte === 'verlag') throw new Error(`„${x.name}“ ist als Verlagsmaterial markiert. Der Text bleibt auf diesem Computer und wird nicht an die KI gesendet.`)
      return teile.map((t) => x.teile[t]?.text).filter((t) => t !== undefined)
    })
    return { fach: a.fach, klasse: a.klasse, niveaus: NIVEAUS.filter((n) => a.niveaus.includes(n)), anzahl: a.anzahl, wunsch: a.wunsch, standards, vorlagen }
  }

  private async bereite(inhalt: Inhalt): Promise<Vorbereitet> {
    const e = await this.einstellungen()
    const anbieter = e.anbieter
    const modell = (await this.modelle(anbieter)).find((m) => m.id === e.modelle[anbieter])
    if (!modell) throw new Error(`Das Modell „${e.modelle[anbieter]}“ bietet ${VORGABEN[anbieter].name} nicht (mehr) an. Bitte in den Einstellungen ein anderes wählen.`)
    const aus = schaetzeAusgabe(inhalt.anzahl, inhalt.niveaus.length, !!modell.denken && modell.denken !== 'none')
    const anfrage = schreibeAnfrage(inhalt)
    const schema = antwortSchema(inhalt.niveaus)
    const koerper = baueKoerper(anbieter, modell, { regeln: REGELN, anfrage, schema, maxTokens: aus.grenze })
    const tokensEin = schaetzeTokens(REGELN + anfrage + JSON.stringify(schema))
    const hash = createHash('sha256').update(anbieter + JSON.stringify(koerper)).digest('hex')
    return {
      inhalt, modell, anbieter, koerper, hash,
      vorschau: {
        regeln: REGELN, anfrage, roh: JSON.stringify(koerper, null, 2), tokensEin, tokensAus: aus.erwartet,
        kosten: tokensEin * modell.preisEin + aus.erwartet * modell.preisAus,
        kostenMax: tokensEin * modell.preisEin + aus.grenze * modell.preisAus,
        restMonat: Math.max(0, e.limit - (await this.verbrauchtMonat())),
        imSpeicher: (await leseJson(this.pfad('speicher', `${hash}.json`), speicherSchema)) !== null
      }
    }
  }

  private async sende(v: Vorbereitet, verbrauch: Verbrauch) {
    if (v.vorschau.kostenMax > v.vorschau.restMonat) {
      const dollar = (x: number) => x.toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 4 })
      throw new Error(`Diese Anfrage könnte bis zu ${dollar(v.vorschau.kostenMax)} $ kosten. In diesem Monat sind noch ${dollar(v.vorschau.restMonat)} $ frei. Es wurde nichts gesendet.`)
    }
    const a = await frage(v.anbieter, v.modell, v.koerper, { basis: this.basis(v.anbieter), schluessel: await this.schluessel(v.anbieter), laden: this.u.laden })
    // Ohne Angaben zum Verbrauch zählt die Schätzung, damit die Monatsgrenze trotzdem greift.
    if (!a.tokensEin && !a.kosten) Object.assign(a, { kosten: v.vorschau.kosten, geschaetzt: true })
    const bisher = (await leseJson(this.pfad('kosten.json'), kostenSchema)) ?? []
    await schreibeJson(this.pfad('kosten.json'), [...bisher, {
      zeit: new Date().toISOString(), anbieter: v.anbieter, modell: v.modell.id, tokensEin: a.tokensEin, tokensAus: a.tokensAus, kosten: a.kosten, geschaetzt: a.geschaetzt
    }])
    verbrauch.tokensEin += a.tokensEin
    verbrauch.tokensAus += a.tokensAus
    verbrauch.kosten += a.kosten
    verbrauch.geschaetzt ||= a.geschaetzt
    return lesAntwort(a.text, v.inhalt.niveaus, v.inhalt.anzahl)
  }

  /** Fragt das Modell und wiederholt höchstens einmal, und zwar nur für fehlende oder fehlerhafte Aufgaben. */
  private async hole(inhalt: Inhalt, neu: boolean): Promise<{ titel: string; aufgaben: Aufgabe[]; verbrauch: Verbrauch; hinweis?: string }> {
    if (this.laeuft) throw new Error('Es läuft schon eine Anfrage. Bitte kurz warten.')
    this.laeuft = true
    try {
      const v = await this.bereite(inhalt)
      const verbrauch: Verbrauch = { tokensEin: 0, tokensAus: 0, kosten: 0, geschaetzt: false, ausSpeicher: false }
      const datei = this.pfad('speicher', `${v.hash}.json`)
      const gespeichert = neu ? null : await leseJson(datei, speicherSchema)
      if (gespeichert) return { ...gespeichert, verbrauch: { ...verbrauch, ausSpeicher: true } }

      const erg = await this.sende(v, verbrauch)
      if (erg.mangelhaft) {
        const schon = erg.aufgaben.map((a) => a.titel).join('; ')
        const rest = await this.bereite({ ...inhalt, anzahl: erg.mangelhaft, wunsch: inhalt.wunsch + (schon ? `\nSchon vorhanden, nicht wiederholen: ${schon}` : '') })
        try {
          const zweites = await this.sende(rest, verbrauch)
          erg.aufgaben.push(...zweites.aufgaben)
          erg.titel ||= zweites.titel
          erg.mangelhaft = zweites.mangelhaft
        } catch (e) {
          if (!erg.aufgaben.length) throw e
        }
      }
      if (!erg.aufgaben.length) throw new Error('Das Modell hat zweimal keine brauchbaren Aufgaben geliefert. Ein anderes Modell oder ein klarerer Wunsch hilft meist.')
      const titel = erg.titel.trim() || erg.aufgaben[0]!.titel
      if (erg.mangelhaft) {
        return { titel, aufgaben: erg.aufgaben, verbrauch, hinweis: `Von ${inhalt.anzahl} gewünschten Aufgaben waren ${erg.aufgaben.length} brauchbar. Bei den anderen fehlten Angaben, zum Beispiel eine Lösung.` }
      }
      await schreibeJson(datei, { titel, aufgaben: erg.aufgaben })
      return { titel, aufgaben: erg.aufgaben, verbrauch }
    } finally {
      this.laeuft = false
    }
  }

  async vorschau(a: Auswahl, neu: boolean): Promise<Vorschau> {
    const { vorschau } = await this.bereite(await this.inhaltAus(a))
    return neu ? { ...vorschau, imSpeicher: false } : vorschau
  }

  async erzeugen(a: Auswahl, neu: boolean): Promise<Erzeugt> {
    const inhalt = await this.inhaltAus(a)
    const { titel, aufgaben, verbrauch, hinweis } = await this.hole(inhalt, neu)
    const jetzt = new Date().toISOString()
    const blatt: Arbeitsblatt = {
      id: randomUUID(), titel, fach: a.fach, klasse: a.klasse, niveaus: inhalt.niveaus, wunsch: a.wunsch,
      standards: inhalt.standards as Arbeitsblatt['standards'], aufgaben: aufgaben.map((x) => ({ ...x, geprueft: false })),
      optionen: { schrift: 12, niveauAnzeige: 'name' }, erstellt: jetzt, geaendert: jetzt
    }
    await this.schreibeBlatt(blatt)
    return { blatt, verbrauch, ...(hinweis ? { hinweis } : {}) }
  }

  private async inhaltFuerAufgabe(id: string, index: number, wunsch: string): Promise<{ blatt: Arbeitsblatt; inhalt: Inhalt }> {
    const blatt = await this.blatt(id)
    const alt = blatt.aufgaben[index]
    if (!alt) throw new Error('Diese Aufgabe gibt es nicht mehr.')
    const { geprueft: _, ...bisher } = alt
    return { blatt, inhalt: { fach: blatt.fach, klasse: blatt.klasse, niveaus: blatt.niveaus, anzahl: 1, wunsch: z.string().max(4000).parse(wunsch), standards: blatt.standards, vorlagen: [], bisher } }
  }

  async aufgabeVorschau(id: string, index: number, wunsch: string): Promise<Vorschau> {
    return { ...(await this.bereite((await this.inhaltFuerAufgabe(id, index, wunsch)).inhalt)).vorschau, imSpeicher: false }
  }

  async aufgabeNeu(id: string, index: number, wunsch: string): Promise<Erzeugt> {
    const { inhalt } = await this.inhaltFuerAufgabe(id, index, wunsch)
    const { aufgaben, verbrauch } = await this.hole(inhalt, true)
    // Neu lesen: Während der Anfrage können andere Aufgaben von Hand geändert worden sein.
    const blatt = await this.blatt(id)
    blatt.aufgaben[index] = { ...aufgaben[0]!, geprueft: false }
    return { blatt: await this.schreibeBlatt(blatt), verbrauch }
  }

  // --- Arbeitsblätter ---

  private async material() { return join((await this.einstellungen()).ordner, 'material') }

  private async schreibeBlatt(b: Arbeitsblatt): Promise<Arbeitsblatt> {
    const neu = blattSchema.parse({ ...b, geaendert: new Date().toISOString() })
    await schreibeJson(join(await this.material(), 'arbeitsblaetter', `${neu.id}.json`), neu)
    return neu
  }

  private async blatt(id: string): Promise<Arbeitsblatt> {
    const b = (await this.blaetter()).find((x) => x.id === id)
    if (!b) throw new Error('Dieses Arbeitsblatt wurde nicht gefunden.')
    return b
  }

  async blaetter(): Promise<Arbeitsblatt[]> {
    const ordner = join(await this.material(), 'arbeitsblaetter')
    const alle = await Promise.all((await liste(ordner)).filter((d) => d.endsWith('.json')).map((d) => leseJson(join(ordner, d), blattSchema)))
    return alle.filter((x) => x !== null).sort((a, b) => b.geaendert.localeCompare(a.geaendert))
  }

  async blattSpeichern(b: Arbeitsblatt): Promise<Arbeitsblatt> {
    const alt = await this.blatt(b.id)
    const p = blattSchema.safeParse({ ...b, erstellt: alt.erstellt })
    if (!p.success) throw new Error('Jede Teilaufgabe braucht eine Frage und eine Lösung, und jede Aufgabe einen Titel.')
    return this.schreibeBlatt(p.data)
  }

  async exportieren(id: string): Promise<string[]> {
    const b = await this.blatt(id)
    const css = await this.u.katexCss()
    const titel = dateiname(b.titel.replace(/\$/g, ''))
    const ordner = join(await this.material(), titel)
    const pfade: string[] = []
    for (const n of b.niveaus) {
      const pdf = await this.u.drucken(dokument(b.titel, schuelerblatt(b, n), b.optionen.schrift, css))
      pfade.push(await schreibeNeu(ordner, `${titel} – ${n}.pdf`, pdf))
    }
    const loesungen = await this.u.drucken(dokument(`${b.titel} – Lösungen`, loesungsblatt(b), b.optionen.schrift, css))
    pfade.push(await schreibeNeu(ordner, `${titel} – Lösungen.pdf`, loesungen))
    return pfade
  }
}
