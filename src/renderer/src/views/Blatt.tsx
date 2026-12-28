import { useEffect, useRef, useState } from 'react'
import { nachrechnen } from '../../../shared/rechnen'
import type { Arbeitsblatt, Niveau, Vorschau } from '../../../shared/types'
import { api, geld } from '../api'
import { Marke, Meldung, Text, useAktion } from '../ui/teile'

type Aufgabe = Arbeitsblatt['aufgaben'][number]

export function Blatt({ blatt, meldung, zurueck, geaendert }: {
  blatt: Arbeitsblatt
  meldung: string | null
  zurueck: () => void
  geaendert: (b: Arbeitsblatt) => void
}) {
  const [niveau, setNiveau] = useState<Niveau>(blatt.niveaus[0]!)
  const [hinweis, setHinweis] = useState(meldung)
  const [dateien, setDateien] = useState<string[]>([])
  const [titel, setTitel] = useState(blatt.titel)
  const { laeuft, fehler, tue, vergiss } = useAktion()

  const sichern = useAktion()

  // Änderungen erscheinen sofort und werden der Reihe nach gespeichert. Jede baut auf der vorigen auf,
  // damit zwei schnelle Änderungen sich nicht gegenseitig überschreiben.
  const stand = useRef(blatt)
  const gespeichert = useRef(blatt)
  const warteschlange = useRef<Promise<unknown>>(Promise.resolve())
  const zeige = (b: Arbeitsblatt) => { stand.current = b; geaendert(b) }

  const speichere = (aendere: (b: Arbeitsblatt) => Arbeitsblatt) => {
    const neu = aendere(stand.current)
    zeige(neu)
    setDateien([])
    const lauf = warteschlange.current.then(async () => {
      try {
        gespeichert.current = await api.blattSpeichern(neu)
      } catch (e) {
        // Gibt es schon eine neuere Änderung, entscheidet deren Speichern über den Stand.
        if (stand.current === neu) { zeige(gespeichert.current); setTitel(gespeichert.current.titel) }
        throw e
      }
      if (stand.current === neu) zeige(gespeichert.current)
      return true
    })
    warteschlange.current = lauf.catch(() => {})
    return sichern.tue('speichern', () => lauf)
  }
  const setzeAufgabe = (i: number, a: Aufgabe) => speichere((b) => ({ ...b, aufgaben: b.aufgaben.map((x, k) => (k === i ? a : x)) }))
  const ungeprueft = blatt.aufgaben.filter((a) => !a.geprueft).length

  return (
    <>
      <button className="link" onClick={zurueck}>‹ Alle Arbeitsblätter</button>
      <header>
        <input className="titel" aria-label="Titel des Arbeitsblatts" value={titel} readOnly={!!laeuft} onChange={(e) => setTitel(e.target.value)}
          onBlur={() => { const t = titel.trim(); if (!t) setTitel(blatt.titel); else if (t !== blatt.titel) void speichere((b) => ({ ...b, titel: t })) }} />
      </header>
      {hinweis && <Meldung art="gut" zu={() => setHinweis(null)}>{hinweis}</Meldung>}
      {fehler && <Meldung zu={vergiss}>{fehler}</Meldung>}
      {sichern.fehler && <Meldung zu={sichern.vergiss}>{sichern.fehler}</Meldung>}

      <div className="zweispaltig">
        <div>
          <div className="reiter" role="tablist" aria-label="Niveau">
            {blatt.niveaus.map((n) => <button key={n} role="tab" aria-selected={n === niveau} onClick={() => setNiveau(n)}><Marke n={n} /> Niveau {n}</button>)}
          </div>
          {blatt.aufgaben.map((a, i) => (
            <AufgabeKarte key={i} nr={i + 1} aufgabe={a} niveau={niveau} blattId={blatt.id} gesperrt={!!laeuft}
              setze={(neu) => setzeAufgabe(i, neu)}
              loesche={blatt.aufgaben.length > 1 ? () => void speichere((b) => ({ ...b, aufgaben: b.aufgaben.filter((_, k) => k !== i) })) : undefined}
              neu={(wunsch) => tue('neu', async () => {
                await warteschlange.current
                const r = await api.aufgabeNeu(blatt.id, i, wunsch)
                gespeichert.current = r.blatt
                zeige(r.blatt)
                setDateien([])
                setHinweis(`Aufgabe ${i + 1} ist neu, für ${r.verbrauch.geschaetzt ? 'etwa ' : ''}${geld(r.verbrauch.kosten)}.`)
                return true
              })} />
          ))}
        </div>
        <aside>
          <section className="karte">
            <h2>Als PDF speichern</h2>
            <label className="feld">Schriftgröße
              <select value={blatt.optionen.schrift} disabled={!!laeuft} onChange={(e) => { const schrift = Number(e.target.value); void speichere((b) => ({ ...b, optionen: { ...b.optionen, schrift } })) }}>
                {[10, 11, 12, 13, 14, 16, 18].map((s) => <option key={s} value={s}>{s} pt</option>)}
              </select>
            </label>
            <label className="feld">Niveau auf dem Blatt
              <select value={blatt.optionen.niveauAnzeige} disabled={!!laeuft} onChange={(e) => { const niveauAnzeige = e.target.value as 'name'; void speichere((b) => ({ ...b, optionen: { ...b.optionen, niveauAnzeige } })) }}>
                <option value="name">als Buchstabe (G, M, E)</option>
                <option value="symbol">als neutrales Zeichen</option>
                <option value="keine">gar nicht</option>
              </select>
            </label>
            {ungeprueft > 0 && <Meldung art="hinweis">{ungeprueft === 1 ? 'Bei einer Aufgabe sind' : `Bei ${ungeprueft} Aufgaben sind`} die Lösungen noch nicht geprüft.</Meldung>}
            <button className="haupt breit" disabled={!!laeuft} onClick={() => tue('export', async () => { await warteschlange.current; setDateien(await api.exportieren(blatt.id)) })}>{laeuft === 'export' ? 'PDFs entstehen …' : 'PDFs speichern'}</button>
            {dateien.length > 0 && (
              <ul className="dateien">
                {dateien.map((d) => (
                  <li key={d}><button className="link" onClick={() => tue('datei', () => api.dateiOeffnen(d, false))}>{d.split(/[/\\]/).pop()}</button></li>
                ))}
                <li><button onClick={() => tue('datei', () => api.dateiOeffnen(dateien[0]!, true))}>Im Ordner zeigen</button></li>
              </ul>
            )}
          </section>
          <section className="karte">
            <h2>Grundlage</h2>
            <p className="klein">{blatt.fach}, Klasse {blatt.klasse}</p>
            {blatt.standards.map((s) => <p key={s.id} className="klein"><b>{s.bezug}</b> <Text>{s.texte[niveau] ?? 'Auf diesem Niveau gibt es dazu keinen Standard.'}</Text></p>)}
            {blatt.wunsch && <p className="klein"><b>Wunsch</b> {blatt.wunsch}</p>}
          </section>
        </aside>
      </div>
    </>
  )
}

function AufgabeKarte({ nr, aufgabe, niveau, blattId, gesperrt, setze, loesche, neu }: {
  nr: number
  aufgabe: Aufgabe
  niveau: Niveau
  blattId: string
  gesperrt: boolean
  setze: (a: Aufgabe) => Promise<boolean | undefined>
  loesche: (() => void) | undefined
  neu: (wunsch: string) => Promise<boolean | undefined>
}) {
  const [modus, setModus] = useState<'lesen' | 'bearbeiten' | 'neu' | 'loeschen'>('lesen')
  const teil = aufgabe.niveaus[niveau]!

  return (
    <section className={`karte aufgabe ${aufgabe.geprueft ? 'geprueft' : ''}`}>
      {modus === 'bearbeiten'
        ? <Bearbeiten nr={nr} aufgabe={aufgabe} gesperrt={gesperrt} abbrechen={() => setModus('lesen')} speichern={async (a) => { if (await setze(a)) setModus('lesen') }} niveau={niveau} />
        : (
          <>
            <h2>Aufgabe {nr}: <Text>{aufgabe.titel}</Text></h2>
            {aufgabe.auftrag && <p><Text>{aufgabe.auftrag}</Text></p>}
            {teil.zusatz && <p><Text>{teil.zusatz}</Text></p>}
            <ol className="items">
              {teil.items.map((it, i) => {
                const r = nachrechnen(it.f, it.l)
                return (
                  <li key={i}>
                    <Text>{it.f}</Text>
                    <div className="loesung"><Text>{it.l}</Text>
                      {r === 'richtig' && <span className="rechnung gut">nachgerechnet</span>}
                      {r === 'falsch' && <span className="rechnung falsch">Ergebnis stimmt nicht</span>}
                    </div>
                  </li>
                )
              })}
            </ol>
            {modus === 'neu' && <NeuErzeugen blattId={blattId} index={nr - 1} gesperrt={gesperrt} abbrechen={() => setModus('lesen')} los={async (w) => { if (await neu(w)) setModus('lesen') }} />}
            {modus === 'loeschen' && <div className="knoepfe"><span>Aufgabe {nr} für alle Niveaus löschen?</span><button className="gefahr" onClick={() => { setModus('lesen'); loesche?.() }}>Löschen</button><button onClick={() => setModus('lesen')}>Behalten</button></div>}
            {modus === 'lesen' && (
              <div className="knoepfe">
                <label className="haken"><input type="checkbox" checked={aufgabe.geprueft} disabled={gesperrt} onChange={(e) => void setze({ ...aufgabe, geprueft: e.target.checked })} /> Lösungen geprüft (alle Niveaus)</label>
                <button disabled={gesperrt} onClick={() => setModus('bearbeiten')}>Bearbeiten</button>
                <button disabled={gesperrt} onClick={() => setModus('neu')}>Neu erzeugen</button>
                {loesche && <button disabled={gesperrt} onClick={() => setModus('loeschen')}>Löschen</button>}
              </div>
            )}
          </>
        )}
    </section>
  )
}

function NeuErzeugen({ blattId, index, gesperrt, abbrechen, los }: { blattId: string; index: number; gesperrt: boolean; abbrechen: () => void; los: (wunsch: string) => void }) {
  const [wunsch, setWunsch] = useState('')
  const [vorschau, setVorschau] = useState<Vorschau>()
  const [fehler, setFehler] = useState<string | null>(null)
  useEffect(() => {
    let aktuell = true
    const uhr = setTimeout(() => {
      api.aufgabeVorschau(blattId, index, wunsch).then((v) => { if (aktuell) { setVorschau(v); setFehler(null) } }).catch((e: Error) => { if (aktuell) setFehler(e.message) })
    }, 250)
    return () => { aktuell = false; clearTimeout(uhr) }
  }, [blattId, index, wunsch])
  return (
    <div className="neuerzeugen">
      <label className="feld">Was soll anders werden?
        <textarea rows={2} autoFocus maxLength={4000} value={wunsch} onChange={(e) => setWunsch(e.target.value)} placeholder="z. B. leichter, mit Sachbezug" />
      </label>
      <p className="klein">Bitte keine Angaben über Schülerinnen und Schüler eintragen.</p>
      {fehler && <Meldung>{fehler}</Meldung>}
      {vorschau && <details><summary>Etwa {geld(vorschau.kosten)}, höchstens {geld(vorschau.kostenMax)}. Was wird gesendet?</summary><pre>{vorschau.anfrage}</pre></details>}
      <div className="knoepfe">
        <button className="haupt" disabled={gesperrt || !vorschau} onClick={() => los(wunsch)}>{gesperrt ? 'Aufgabe entsteht …' : 'Aufgabe ersetzen'}</button>
        <button disabled={gesperrt} onClick={abbrechen}>Abbrechen</button>
      </div>
    </div>
  )
}

function Bearbeiten({ nr, aufgabe, niveau, gesperrt, abbrechen, speichern }: { nr: number; aufgabe: Aufgabe; niveau: Niveau; gesperrt: boolean; abbrechen: () => void; speichern: (a: Aufgabe) => void }) {
  const [a, setA] = useState(aufgabe)
  const teil = a.niveaus[niveau]!
  const setzeTeil = (t: Partial<typeof teil>) => setA({ ...a, niveaus: { ...a.niveaus, [niveau]: { ...teil, ...t } } })
  const setzeItem = (i: number, feld: 'f' | 'l', wert: string) => setzeTeil({ items: teil.items.map((x, k) => (k === i ? { ...x, [feld]: wert } : x)) })
  return (
    <form onSubmit={(e) => { e.preventDefault(); speichern(a) }}>
      <h2>Aufgabe {nr} bearbeiten</h2>
      <p className="klein">Formeln stehen zwischen Dollarzeichen, zum Beispiel $\frac{'{1}{2}'}$. Drei Unterstriche ergeben ein Kästchen zum Ausfüllen.</p>
      <label className="feld">Titel<input required value={a.titel} onChange={(e) => setA({ ...a, titel: e.target.value })} /></label>
      <label className="feld">Arbeitsanweisung für alle Niveaus<textarea rows={2} value={a.auftrag} onChange={(e) => setA({ ...a, auftrag: e.target.value })} /></label>
      <label className="feld">Zusatz nur für Niveau {niveau}<textarea rows={2} value={teil.zusatz} onChange={(e) => setzeTeil({ zusatz: e.target.value })} /></label>
      <label className="feld schmal">Schreiblinien je Teilaufgabe<input type="number" min={0} max={20} value={a.zeilen} onChange={(e) => setA({ ...a, zeilen: Math.min(20, Math.max(0, Math.round(Number(e.target.value)) || 0)) })} /></label>
      <h3>Teilaufgaben für Niveau {niveau}</h3>
      {teil.items.map((it, i) => (
        <div key={i} className="itemfeld">
          <b>{String.fromCharCode(97 + i)})</b>
          <label className="feld">Frage<textarea required rows={2} value={it.f} onChange={(e) => setzeItem(i, 'f', e.target.value)} /></label>
          <label className="feld">Lösung<textarea required rows={2} value={it.l} onChange={(e) => setzeItem(i, 'l', e.target.value)} /></label>
          <button type="button" disabled={teil.items.length === 1} aria-label={`Teilaufgabe ${String.fromCharCode(97 + i)} entfernen`} onClick={() => setzeTeil({ items: teil.items.filter((_, k) => k !== i) })}>Entfernen</button>
        </div>
      ))}
      <button type="button" disabled={teil.items.length >= 26} onClick={() => setzeTeil({ items: [...teil.items, { f: '', l: '' }] })}>Teilaufgabe hinzufügen</button>
      <div className="knoepfe"><button className="haupt" disabled={gesperrt}>Speichern</button><button type="button" onClick={abbrechen}>Abbrechen</button></div>
    </form>
  )
}
