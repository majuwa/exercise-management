import katex from 'katex'

const maskieren = (s: string) =>
  s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`)

const LUECKE = /_{3,}/g

function text(s: string): string {
  return maskieren(s).replace(LUECKE, '<span class="luecke"></span>').replace(/\r?\n/g, '<br>')
}

/**
 * Macht aus Aufgabentext sicheres HTML. Alles gilt wörtlich als Text; nur Abschnitte zwischen
 * Dollarzeichen gehen an KaTeX, und auch die erscheinen als Text, wenn KaTeX sie nicht lesen kann.
 */
export function alsHtml(quelle: string): string {
  let html = ''
  let rest = 0
  for (const m of quelle.matchAll(/\$([^$\n]+)\$/g)) {
    html += text(quelle.slice(rest, m.index))
    try {
      // Brüche in voller Größe, damit sie auf dem Blatt gut lesbar sind.
      html += katex.renderToString('\\displaystyle ' + m[1]!.replace(LUECKE, '\\boxed{\\phantom{000}}'), {
        output: 'html', trust: false, throwOnError: true, strict: 'ignore', maxSize: 10, maxExpand: 200
      })
    } catch {
      html += text(m[0])
    }
    rest = m.index + m[0].length
  }
  return html + text(quelle.slice(rest))
}

export { maskieren }
