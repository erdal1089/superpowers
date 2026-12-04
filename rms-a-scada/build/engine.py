"""Lay out a StationConfig: sections left to right, shared headers, inlet/exit, connections."""

from layout import Pipe, Station
from modules import build_section
from modules import main as M

LINE_Y0, LINE_DY = 6.0, 14.0
X_FIRST_HEADER = 6.0


def line_ys(cfg) -> list[float]:
    n = max(s.hat for s in cfg.bolumler)
    return [LINE_Y0 + LINE_DY * i for i in range(n)]


def y_mid(cfg) -> float:
    n = max(s.hat for s in cfg.bolumler)
    return LINE_Y0 + LINE_DY * (n - 1) / 2


def y_byp(cfg) -> float:
    return max(line_ys(cfg)) + 4.0


def _section_shifts(cfg) -> dict:
    return {k["hedef"]: k["dx"] or k["dy"] for k in cfg.kaydir if ":" not in k["hedef"]}


def layout_main(cfg, tags) -> tuple[Station, list]:
    """Main skid: inlet, sections, shared headers, bypasses, exit. Returns (station, section blocks)."""
    ctx = {"y_mid": y_mid(cfg), "y_byp": y_byp(cfg)}
    shifts = _section_shifts(cfg)
    st = Station()
    blocks = []
    inlet = M.inlet(cfg, X_FIRST_HEADER, tags, shifts, ctx)
    x = X_FIRST_HEADER
    ys_all = line_ys(cfg)
    for sec in cfg.bolumler:
        blk = build_section(sec, x, ys_all[:sec.hat], tags, shifts, ctx)
        blocks.append(blk)
        x += blk.width
    ex = M.exit_(cfg, x, tags, shifts, ctx)

    # headers: one vertical pipe per header x, spanning both neighbours' lines, y_mid and bypasses
    header_ys: dict[float, set] = {}
    for blk in blocks:
        for port in (blk.gas_in, blk.gas_out):
            header_ys.setdefault(port.x, set()).update({port.y0, port.y1, ctx["y_mid"]})
    for blk in blocks:
        for p in blk.pipes:
            (xa, ya, _), (xb, yb, _) = p.points[0], p.points[-1]
            if p.kind == "gas" and ya == yb == ctx["y_byp"]:
                header_ys[xa].add(ya)
                header_ys[xb].add(ya)
    hdr_pipes = [Pipe(((hx, min(v), M.PZ), (hx, max(v), M.PZ)), 11) for hx, v in sorted(header_ys.items())]

    for part in [inlet] + blocks + [ex]:
        st.instances += part.instances
        st.statics += part.statics
        st.pipes += part.pipes
    st.pipes += hdr_pipes
    st.skids = [(X_FIRST_HEADER - 1.5, 2.0, x + 2.5, ctx["y_byp"] + 2.0)]
    return st, blocks
