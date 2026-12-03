"""Background SVG: skids, pipes, gray equipment and neutral (steel) symbols. No text."""

import statics
import symbols
from iso import H, P, W
from prims import pipe
from style import BG, defs

_STATIC = {
    "filter": lambda s: statics.filter_(s.x, s.y),
    "pt": lambda s: statics.pt(s.x, s.y, s.z),
    "tt": lambda s: statics.tt(s.x, s.y, s.z),
    "pdt": lambda s: statics.pdt(s.x, s.y, s.z),
    "exchanger": lambda s: statics.exchanger(s.x, s.y),
    "fan": lambda s: statics.fan(s.x, s.y, s.axis),
    "fuel_meter": lambda s: statics.fuel_meter(s.x, s.y, s.axis),
    "regulator": lambda s: _neutral_symbol("regulator", s),
}
_PIPE_ORDER = {"cold": 0, "hot": 1, "fuel": 2, "gas": 2}


def _neutral_symbol(sym, s) -> str:
    X, Y = anchor(s.x, s.y, s.z)
    return f'<g transform="translate({X},{Y})">{symbols.draw(sym, None, s.axis)}</g>'


def anchor(x, y, z) -> tuple[int, int]:
    X, Y = P(x, y, z)
    return round(X), round(Y)


def instance_svg(inst, state=None) -> str:
    X, Y = anchor(inst.x, inst.y, inst.z)
    return f'<g transform="translate({X},{Y})">{symbols.draw(inst.sym, state, inst.axis)}</g>'


def background_svg(st, states: dict | None = None) -> str:
    """states: optional tag -> state, to draw a 'truth' image for tests; default all neutral."""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           defs(), f'<rect width="{W}" height="{H}" fill="{BG}"/>']
    out += [statics.skid(*s) for s in st.skids]
    for p in sorted(st.pipes, key=lambda p: _PIPE_ORDER[p.kind]):
        out.append(pipe(list(p.points), p.width_px, p.kind))
    items = [(s.x + s.y, _STATIC[s.kind](s)) for s in st.statics]
    items += [(i.x + i.y, instance_svg(i, (states or {}).get(i.tag))) for i in st.instances]
    out += [svg for _, svg in sorted(items, key=lambda t: t[0])]
    out.append("</svg>")
    return "\n".join(out)
