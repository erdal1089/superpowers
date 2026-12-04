"""Lay out a StationConfig: sections left to right, shared headers, inlet/exit, connections."""

from layout import Pipe, Station
from modules import build_section
from modules import front as F
from modules import main as M
from tags import TagMap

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


class Shifts:
    """kaydir entries, sorted by kind. eq: final tag -> along-axis offset."""

    def __init__(self):
        self.eq: dict[str, float] = {}
        self.line: dict[tuple[int, int], float] = {}
        self.section: dict[int, float] = {}
        self.front: dict[str, tuple[float, float]] = {}


def resolve_shifts(cfg, axes: dict[str, str]) -> Shifts:
    """axes: tag -> pipe axis of every instance (from an unshifted layout)."""
    import difflib

    from config import ConfigError
    name = cfg.dosya_adi + ".toml"
    sh = Shifts()
    targets = list(axes) + ["isitma", "yakit"] + [f"bolum:{n}" for n in range(1, len(cfg.bolumler) + 1)] + \
        [f"bolum:{n}/hat:{k}" for n, s in enumerate(cfg.bolumler, 1) for k in range(1, s.hat + 1)]
    for i, k in enumerate(cfg.kaydir, 1):
        h, dx, dy = k["hedef"], k["dx"], k["dy"]
        where = f"{name}: kaydir[{i}]"
        if h not in targets:
            near = difflib.get_close_matches(h, targets, n=3, cutoff=0.5)
            hint = f" Bunu mu demek istediniz: {', '.join(near)}?" if near else ""
            raise ConfigError(f"{where}.hedef: '{h}' diye bir ekipman/hat/bölüm yok.{hint}")
        if h in ("isitma", "yakit"):
            sh.front[h] = (dx, dy)
        elif h.startswith("bolum:") and "/hat:" in h:
            n, kk = h[6:].split("/hat:")
            if dx:
                raise ConfigError(f"{where}: hat yalnızca dy ile kayar; bölümü x'te kaydırmak için 'bolum:{n}' kullanın")
            sh.line[(int(n), int(kk))] = dy
        elif h.startswith("bolum:"):
            if dy:
                raise ConfigError(f"{where}: bölüm yalnızca dx ile kayar; hatları için 'bolum:N/hat:K' kullanın")
            sh.section[int(h[6:])] = dx
        else:
            along, across = (dx, dy) if axes[h] == "x" else (dy, dx)
            if across:
                raise ConfigError(f"{where}: {h} yalnızca üstünde durduğu hat boyunca kayabilir "
                                  f"({'dx' if axes[h] == 'x' else 'dy'}); hattı kaydırmak için 'bolum:N/hat:K' kullanın")
            sh.eq[h] = along
    return sh


def layout_main(cfg, tags, sh: Shifts | None = None) -> tuple[Station, list]:
    """Main skid: inlet, sections, shared headers, bypasses, exit. Returns (station, section blocks)."""
    sh = sh or Shifts()
    ctx = {"y_mid": y_mid(cfg), "y_byp": y_byp(cfg)}
    shifts = sh.eq
    st = Station()
    blocks = []
    inlet = M.inlet(cfg, X_FIRST_HEADER, tags, shifts, ctx)
    x = X_FIRST_HEADER
    ys_all = line_ys(cfg)
    links = []
    ara = {a["sonra"]: a["tag"] for a in cfg.ara_psv}
    extra = []
    for n, sec in enumerate(cfg.bolumler, 1):
        gap = sh.section.get(n, 0.0)
        if (n - 1) in ara:
            extra.append(M.ara_psv(ara[n - 1], x, ctx, tags, shifts))
            gap += M.ARA_PSV_GAP
        if gap:
            links.append((x, x + gap))
            x += gap
        ys = [ctx["y_mid"]] if sec.tip == "usm_control" else ys_all[:sec.hat]
        ys = [y + sh.line.get((n, k), 0.0) for k, y in enumerate(ys, 1)]
        blk = build_section(sec, x, ys, tags, dict(shifts, __scope__=f"bolum:{n}"), ctx)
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
    # a pushed section leaves two headers: join them on the middle row
    hdr_pipes += [Pipe(((a, ctx["y_mid"], M.PZ), (b, ctx["y_mid"], M.PZ)), 11) for a, b in links]

    for part in [inlet] + blocks + extra + [ex]:
        st.instances += part.instances
        st.statics += part.statics
        st.pipes += part.pipes
    st.pipes += hdr_pipes
    st.skids = [(X_FIRST_HEADER - 1.5, 2.0, x + 2.5, ctx["y_byp"] + 2.0)]
    return st, blocks


def layout(cfg) -> Station:
    """Whole station: main skid, front skid (boilers/pumps, fuel line) and their connections."""
    dry, _ = layout_main(cfg, TagMap(cfg.tag))
    dry_axes = {i.tag: i.axis for i in dry.instances}
    if cfg.isitma:
        dry_axes.update({f"Kazan-{i}": "y" for i in range(1, cfg.isitma["kazan"] + 1)})
        dry_axes.update({f"Pompa-{i}": "x" for i in range(1, cfg.isitma["pompa"] + 1)})
    if cfg.yakit:
        dry_axes.update({t: "x" for t in cfg.yakit["slam_shut"]})
        dry_axes.update({t: "x" for t in (cfg.yakit["vana"], cfg.yakit["bypass"], "Yakıt sayacı") if t})
    sh = resolve_shifts(cfg, dry_axes)
    tags = TagMap(cfg.tag)
    st, blocks = layout_main(cfg, tags, sh)
    shifts = sh.eq
    x_first, x_last = blocks[0].gas_in.x, blocks[-1].gas_out.x
    f0 = y_byp(cfg) + 4.0
    reg = next((b for b in blocks if b.hot_x is not None), None)
    parts = []
    if cfg.yakit:
        # fuel tap: extend the outlet header down to the fuel row
        fuel_dy = sh.front.get("yakit", (0.0, 0.0))[1]
        st.pipes.append(Pipe(((x_last, blocks[-1].gas_out.y0, M.PZ), (x_last, f0 + F.D_FUEL + fuel_dy, M.PZ)), 11))
        parts.append(F.fuel(cfg, x_last, x_first, f0, tags, shifts, *sh.front.get("yakit", (0.0, 0.0))))
    if reg is not None and cfg.isitma:
        ys_reg = reg.ys
        parts.append(F.heating(cfg, x_first, f0, reg.hot_x, reg.cold_x, ys_reg, tags, shifts, bool(cfg.yakit),
                               *sh.front.get("isitma", (0.0, 0.0)), fuel_dy=sh.front.get("yakit", (0.0, 0.0))[1]))
    for part in parts:
        st.instances += part.instances
        st.statics += part.statics
        st.pipes += part.pipes
    if parts:
        st.skids.append((x_first + F.FRONT_X0, f0, x_last + F.FRONT_X1, f0 + F.D_FRONT_DEPTH))
    tags.check(cfg.dosya_adi + ".toml")
    fit(st, cfg)
    from collections import Counter
    dup = [t for t, n in Counter(i.tag for i in st.instances).items() if n > 1]
    if dup:
        from config import ConfigError
        raise ConfigError(f"{cfg.dosya_adi}.toml: aynı tag birden fazla ekipmanda: {', '.join(sorted(set(dup)))}")
    return st


def _centered(st, scale) -> tuple[float, float]:
    """Origin that centres the station (skids, pipes and sprite boxes) in the mimic at this scale."""
    import iso
    import sprites
    iso.set_scene(scale, 0.0, 0.0)
    pts = [iso.P(x, y, 0) for x0, y0, x1, y1 in st.skids for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
    pts += [iso.P(*q) for p in st.pipes for q in p.points]
    for r in sprites.placement_rows(st):
        pts += [(r["x"], r["y"]), (r["x"] + r["w"], r["y"] + r["h"])]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return round((iso.W - (max(xs) + min(xs))) / 2), round((iso.H - (max(ys) + min(ys))) / 2)


def fit(st, cfg) -> float:
    """Pick the largest supported scale whose sprites fit without overlap; set the projection.
    9.4 is tried first at the default origin, so existing stations (Gölbaşı) keep their exact pixels."""
    import iso
    from config import ConfigError
    from layout import check
    if cfg.olcek is not None and cfg.olcek not in iso.SCALES:
        raise ConfigError(f"{cfg.dosya_adi}.toml: olcek: şunlardan biri olmalı: {', '.join(map(str, iso.SCALES))}")
    scales = [cfg.olcek] if cfg.olcek is not None else list(iso.SCALES)
    last = None
    for scale in scales:
        tries = [iso.DEFAULT[1:]] if scale == iso.DEFAULT[0] else []
        tries.append(_centered(st, scale))
        for ox, oy in tries:
            iso.set_scene(scale, ox, oy)
            try:
                check(st)
            except ValueError as e:
                last = e
                continue
            st.scale = scale
            return scale
    # nothing fits: keep the largest scale so the drawing can still be inspected; check() reports why
    first = scales[0]
    iso.set_scene(first, *(iso.DEFAULT[1:] if first == iso.DEFAULT[0] else _centered(st, first)))
    st.scale = first
    return first
