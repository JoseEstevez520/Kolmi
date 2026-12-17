// A parsed OpenUI program as the layout's input: statement names become the pieces' identities.
const list = (v) => (Array.isArray(v) ? v : [])
const nodes = (v) => list(v).filter((n) => n && typeof n === 'object' && n.typeName)

export function toVideo(root) {
  return {
    title: String(root?.props?.title ?? ''),
    screens: nodes(root?.props?.screens).map((s) => ({
      title: String(s.props.title ?? ''),
      code: s.props.code ? list(s.props.code.props?.lines).map(String) : null,
      beats: nodes(s.props.beats).map((b) => ({
        say: String(b.props.say ?? ''),
        show: nodes(b.props.show).map((p, i) => ({ name: p.statementId ?? `${p.typeName}${i}`, kind: p.typeName, props: p.props, named: Boolean(p.statementId) })),
        hl: list(b.props.hl).filter((n) => Number.isInteger(n)),
        mark: b.props.mark && typeof b.props.mark === 'object' ? b.props.mark : {},
      })),
    })),
  }
}
