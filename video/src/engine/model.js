// A parsed OpenUI program as the layout's input: statement names become the pieces' identities.
const list = (v) => (Array.isArray(v) ? v : [])
const nodes = (v) => list(v).filter((n) => n && typeof n === 'object' && n.typeName)

export function toVideo(root) {
  // A beat that lists no pieces keeps the previous beat's (screens included), so a plan only writes
  // what changes; a scalar `hl` is one lit line.
  let shown = []
  return {
    title: String(root?.props?.title ?? ''),
    checks: list(root?.props?.checks).filter((c) => Array.isArray(c) && c.length >= 2).map((c) => [String(c[0]), String(c[1])]),
    screens: nodes(root?.props?.screens).map((s) => ({
      title: String(s.props.title ?? ''),
      code: s.props.code ? list(s.props.code.props?.lines).map(String) : null,
      beats: nodes(s.props.beats).map((b) => {
        if (Array.isArray(b.props.show) && b.props.show.length) {
          shown = nodes(b.props.show).map((p, i) => ({ name: p.statementId ?? `${p.typeName}${i}`, kind: p.typeName, props: p.props, named: Boolean(p.statementId) }))
        }
        const hl = Array.isArray(b.props.hl) ? b.props.hl : b.props.hl == null ? [] : [b.props.hl]
        return {
          say: String(b.props.say ?? ''),
          show: shown,
          hl: hl.filter((n) => Number.isInteger(n)),
          mark: b.props.mark && typeof b.props.mark === 'object' ? b.props.mark : {},
        }
      }),
    })),
  }
}
