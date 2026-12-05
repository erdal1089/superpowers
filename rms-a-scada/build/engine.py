"""Lay out a StationConfig: sections left to right, shared headers, inlet/exit, connections."""

from layout import Pipe, Station
from modules import build_section
from modules import front as F
from modules import main as M
from tags import TagMap

LINE_Y0, LINE_DY = 6.0, 14.0
X_FIRST_HEADER = 6.0
MIN_JOIN = 6.5    # min x distance between the last valve of a section and the first valve of the next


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


FRONT_FIXED = ("heater", "pump")   # their pipes are built around them: move "isitma" instead


def resolve_shifts(cfg, axes: dict[str, str], syms: dict[str, str] | None = None) -> Shifts:
    """axes: tag -> pipe axis of every instance (from an unshifted layout); syms: tag -> symbol."""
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
            if syms and syms.get(h) in FRONT_FIXED:
                raise ConfigError(f"{where}: {h} tek başına kaydırılamaz (boruları ona göre çizilir); "
                                  f"kazan ve pompaları birlikte taşımak için hedef = \"isitma\" kullanın")
            along, across = (dx, dy) if axes[h] == "x" else (dy, dx)
            if across:
                raise ConfigError(f"{where}: {h} yalnızca üstünde durduğu hat boyunca kayabilir "
                                  f"({'dx' if axes[h] == 'x' else 'dy'}); hattı kaydırmak için 'bolum:N/hat:K' kullanın")
            sh.eq[h] = along
    return sh


def _on_lines(blk):
    return [i for i in blk.instances if i.axis == "x" and any(abs(i.y - y) < 1e-6 for y in blk.ys)]


def _lead(blk) -> float:
    xs = [i.x for i in _on_lines(blk)]
    return min(xs) - blk.gas_in.x if xs else MIN_JOIN


def _tail(blk) -> float:
    xs = [i.x for i in _on_lines(blk)]
    return blk.gas_out.x - max(xs) if xs else MIN_JOIN


def layout_main(cfg, tags, sh: Shifts | None = None) -> tuple[Station, list]:
    """Main skid: inlet, sections, shared headers, bypasses, exit. Returns (station, section blocks)."""
    sh = sh or Shifts()
    ctx = {"y_mid": y_mid(cfg), "y_byp": y_byp(cfg), "y_byp_pipe": max(line_ys(cfg))}
    shifts = dict(sh.eq, __tip__=cfg.tip)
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
        sc = dict(shifts, __scope__=f"bolum:{n}")
        blk = build_section(sec, x, ys, tags, sc, ctx)
        if blocks and not gap:
            clear = _tail(blocks[-1]) + _lead(blk)
            if clear < MIN_JOIN:      # last valve of the previous section too close to our first one
                links.append((x, x + MIN_JOIN - clear))
                x += MIN_JOIN - clear
                blk = build_section(sec, x, ys, tags, sc, ctx)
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
            if p.kind == "gas" and ya == yb == ctx["y_byp_pipe"]:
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
    if cfg.kaydir:
        import dataclasses
        dry = layout(dataclasses.replace(cfg, kaydir=[]))   # final tags and axes of every instance
        dry_axes = {i.tag: i.axis for i in dry.instances}
        dry_syms = {i.tag: i.sym for i in dry.instances}
    else:
        dry_axes, dry_syms = {}, {}
    sh = resolve_shifts(cfg, dry_axes, dry_syms)
    tags = TagMap(cfg.tag)
    st, blocks = layout_main(cfg, tags, sh)
    shifts = dict(sh.eq, __tip__=cfg.tip)
    x_first, x_last = blocks[0].gas_in.x, blocks[-1].gas_out.x
    f0 = y_byp(cfg) + 4.0
    reg = next((b for b in blocks if b.hot_x is not None), None)
    parts = []
    heat_dx = sh.front.get("isitma", (0.0, 0.0))[0]
    # fuel is taken from the outlet header, or from the header after section `sonra`
    tap_blk = blocks[cfg.yakit["sonra"] - 1] if cfg.yakit and cfg.yakit.get("sonra") else blocks[-1]
    x_tap = tap_blk.gas_out.x
    fuel_dx, fuel_dy = sh.front.get("yakit", (0.0, 0.0))
    if cfg.yakit and cfg.isitma and reg is not None:
        # keep the fuel line right of the boiler block (short stations): push it out, the front skid widens
        xs = F.heater_xs(x_first + heat_dx, cfg.isitma["kazan"])
        reach = max(xs) + (F.PID_DX + F.PID_HALF + F.HEATING_RIGHT if cfg.isitma["pid_grubu"] else F.HEATING_RIGHT)
        down = F.fuel_offsets(cfg)["down"]
        need = reach + F.FUEL_CLEAR - (x_tap + fuel_dx + down)
        if need > 0:
            fuel_dx += need
    if cfg.yakit:
        # fuel tap: extend the outlet header down to the fuel row
        y_row = f0 + F.D_FUEL + fuel_dy
        split_x = x_tap + fuel_dx + F.fuel_offsets(cfg)["split"]
        if split_x > x_tap:
            # the fuel block sits right of the tap: run behind it and enter past the slam-shut split,
            # so gas passes the slam-shuts first
            entry_x, y_route = split_x + F.ENTRY_PAST_SPLIT, f0 + F.D_FUEL_ROUTE + fuel_dy
            st.pipes.append(Pipe(((x_tap, tap_blk.gas_out.y0, M.PZ), (x_tap, y_route, M.PZ)), 11))
            st.pipes.append(Pipe(((x_tap, y_route, M.PZ), (entry_x, y_route, M.PZ), (entry_x, y_row, M.PZ)), 7, "fuel"))
        else:
            entry_x = None
            st.pipes.append(Pipe(((x_tap, tap_blk.gas_out.y0, M.PZ), (x_tap, y_row, M.PZ)), 11))
        parts.append(F.fuel(cfg, x_tap, x_first, f0, tags, shifts, fuel_dx, fuel_dy, entry_x))
    if reg is not None and cfg.isitma:
        ys_reg = reg.ys
        parts.append(F.heating(cfg, x_first, f0, reg.hot_x, reg.cold_x, ys_reg, tags, shifts, bool(cfg.yakit),
                               *sh.front.get("isitma", (0.0, 0.0)), fuel_dy=sh.front.get("yakit", (0.0, 0.0))[1]))
    for part in parts:
        st.instances += part.instances
        st.statics += part.statics
        st.pipes += part.pipes
    if parts:
        right = max(x_last + F.FRONT_X1, x_tap + fuel_dx + F.FRONT_X1, x_tap + fuel_dx + F.FUEL["split"] + F.ENTRY_PAST_SPLIT + 1.5)
        st.skids.append((x_first + F.FRONT_X0, f0, right, f0 + F.D_FRONT_DEPTH))
    _check_on_host(cfg, st, sh)
    tags.check(cfg.dosya_adi + ".toml")
    fit(st, cfg)
    missing = [t for t in cfg.tip if t not in {i.tag for i in st.instances}]
    if missing:
        from config import ConfigError
        raise ConfigError(f"{cfg.dosya_adi}.toml: tip: bu tag'ler istasyonda yok: {', '.join(missing)}")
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
    The station is centred unless the TOML pins `orijin` (Gölbaşı does, to keep its placed screen)."""
    import iso
    from config import ConfigError
    from layout import check
    if cfg.olcek is not None and cfg.olcek not in iso.SCALES:
        raise ConfigError(f"{cfg.dosya_adi}.toml: olcek: şunlardan biri olmalı: {', '.join(map(str, iso.SCALES))}")
    scales = [cfg.olcek] if cfg.olcek is not None else list(iso.SCALES)
    last = None
    for scale in scales:
        tries = [tuple(cfg.orijin)] if cfg.orijin else [_centered(st, scale)]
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
    iso.set_scene(first, *(tuple(cfg.orijin) if cfg.orijin else _centered(st, first)))
    st.scale = first
    return first


def _check_on_host(cfg, st, sh) -> None:
    """A shifted piece of equipment must still sit on a straight run of its own pipe (spec §5.3)."""
    from config import ConfigError
    runs = [(a, b) for p in st.pipes for a, b in zip(p.points, p.points[1:])]
    for tag in sh.eq:
        i = next(i for i in st.instances if i.tag == tag)
        ok = False
        for a, b in runs:
            if i.axis == "x" and abs(a[1] - i.y) < 1e-6 and abs(b[1] - i.y) < 1e-6:
                ok = ok or min(a[0], b[0]) + 1.0 <= i.x <= max(a[0], b[0]) - 1.0
            if i.axis == "y" and abs(a[0] - i.x) < 1e-6 and abs(b[0] - i.x) < 1e-6:
                ok = ok or min(a[1], b[1]) + 1.0 <= i.y <= max(a[1], b[1]) - 1.0
        if not ok:
            raise ConfigError(f"{cfg.dosya_adi}.toml: kaydir: {tag} bu kadar kaydırılınca borusunun dışına çıkıyor")
