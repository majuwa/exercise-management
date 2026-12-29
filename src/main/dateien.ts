import { constants } from 'node:fs'
import { copyFile, mkdir, readdir, readFile, rename, writeFile } from 'node:fs/promises'
import { randomUUID } from 'node:crypto'
import { dirname, extname, join } from 'node:path'
import type { z } from 'zod'

/** Schreibt JSON so, dass bei einem Abbruch nie eine halbe Datei zurückbleibt. */
export async function schreibeJson(pfad: string, daten: unknown): Promise<void> {
  await mkdir(dirname(pfad), { recursive: true })
  const tmp = `${pfad}.${randomUUID()}.tmp`
  await writeFile(tmp, JSON.stringify(daten, null, 2), { encoding: 'utf8', mode: 0o600 })
  await rename(tmp, pfad)
}

export async function leseJson<T>(pfad: string, schema: z.ZodType<T>): Promise<T | null> {
  try {
    return schema.parse(JSON.parse(await readFile(pfad, 'utf8')))
  } catch {
    return null
  }
}

export async function liste(ordner: string): Promise<string[]> {
  try {
    return (await readdir(ordner)).sort()
  } catch {
    return []
  }
}

/** Entfernt alles, was in Dateinamen auf Mac oder Windows stört. */
export function dateiname(s: string): string {
  // eslint-disable-next-line no-control-regex
  return s.replace(/[\\/:*?"<>|\u0000-\u001f]/g, ' ').replace(/\s+/g, ' ').replace(/^[. ]+|[. ]+$/g, '').slice(0, 80) || 'Ohne Titel'
}

async function mitFreiemNamen(ordner: string, name: string, tun: (pfad: string) => Promise<unknown>): Promise<string> {
  await mkdir(ordner, { recursive: true })
  const ext = extname(name)
  const stamm = name.slice(0, name.length - ext.length)
  for (let n = 1; n < 1000; n++) {
    const pfad = join(ordner, n === 1 ? name : `${stamm} (${n})${ext}`)
    try {
      await tun(pfad)
      return pfad
    } catch (e) {
      if ((e as NodeJS.ErrnoException).code !== 'EEXIST') throw e
    }
  }
  throw new Error(`Kein freier Dateiname für „${name}“ in ${ordner}.`)
}

/** Legt eine neue Datei an und weicht auf „Name (2)“ aus, statt etwas zu überschreiben. */
export const schreibeNeu = (ordner: string, name: string, daten: Uint8Array) =>
  mitFreiemNamen(ordner, name, (p) => writeFile(p, daten, { flag: 'wx' }))

export const kopiereNeu = (quelle: string, ordner: string, name: string) =>
  mitFreiemNamen(ordner, name, (p) => copyFile(quelle, p, constants.COPYFILE_EXCL))
