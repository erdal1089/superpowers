"""Main-skid sections plus inlet and exit. Offsets are relative to the section's gas-in header x."""

from layout import Instance, Pipe, Static
from modules import Block, Port

PZ = 3.0
WZ_HOT, WZ_COLD = 1.9, 1.3

# section widths (header to header) and equipment offsets — Gölbaşı values
FILTER = dict(width=20.0, a=3.0, flt=10.0, pdt=13.1, b=16.5)
USM = dict(width=27.0, a=3.0, usm=11.0, pt=16.3, tt=19.3, b=24.0, bypass=13.5)
METER = dict(width=26.0, a=3.5, ft=11.0, pt=16.0, tt=19.0, b=23.0)
REG = dict(width=27.5, a=3.5, ex=9.5, r=16.0, pt=20.6, b=24.5, cold=7.4, hot=12.2)
INLET = dict(start=-14.0, valve=-8.5, pt=-6.0, tt=-3.0, supports=(-11.5, -4.5))
EXIT = dict(sw=6.0, valve=11.5, pt=15.5, tt=18.5, end=21.0, supports=(4.3, 20.0))


def _inst(blk, tags, shifts, default, sym, x, y, axis="x", z=PZ, scope=None):
    tag = tags.get(default, scope or shifts.get("__scope__"))
    d = shifts.get(tag, 0.0)
    if axis == "x":
        x += d
    else:
        y += d
    blk.instances.append(Instance(tag, sym, x, y, z, axis))
    return tag


def _lines(blk, x0, width, ys):
    for y in ys:
        blk.pipes.append(Pipe(((x0, y, PZ), (x0 + width, y, PZ)), 10))


def _bypass(blk, sec, x0, width, tags, shifts, ctx, off):
    if "bypass" in sec.opts:
        yb = ctx["y_byp"]
        blk.pipes.append(Pipe(((x0, yb, PZ), (x0 + width, yb, PZ)), 11))
        _inst(blk, tags, shifts, sec.opts["bypass"]["vana"], "valve_manual", x0 + off, yb)


def _ports(blk, x0, width, ys, extra=()):
    lo, hi = min(list(ys) + list(extra)), max(list(ys) + list(extra))
    blk.gas_in, blk.gas_out, blk.width, blk.ys = Port(x0, lo, hi), Port(x0 + width, lo, hi), width, list(ys)


def filter_(sec, x0, ys, tags, shifts, ctx) -> Block:
    g, blk = FILTER, Block()
    _lines(blk, x0, g["width"], ys)
    for i, y in enumerate(ys, 1):
        if sec.opts["a_vanasi"]:
            _inst(blk, tags, shifts, f"30{i}A", "valve_manual", x0 + g["a"], y)
        blk.statics.append(Static("filter", x0 + g["flt"], y, 0.0))
        if sec.opts["pdt"]:
            blk.statics.append(Static("pdt", x0 + g["pdt"], y, PZ))
        _inst(blk, tags, shifts, f"30{i}B", "valve_manual", x0 + g["b"], y)
    _bypass(blk, sec, x0, g["width"], tags, shifts, ctx, g["width"] / 2)
    _ports(blk, x0, g["width"], ys)
    return blk


def usm_control(sec, x0, ys, tags, shifts, ctx) -> Block:
    g, blk, y = USM, Block(), ys[0]
    _lines(blk, x0, g["width"], [y])
    if sec.opts["vanalar"]:
        _inst(blk, tags, shifts, "504A", "valve_manual", x0 + g["a"], y)
    _inst(blk, tags, shifts, "USM", "usm", x0 + g["usm"], y)
    if sec.opts["pt"]:
        blk.statics.append(Static("pt", x0 + g["pt"], y, PZ, tag="PT-USM"))
    if sec.opts["tt"]:
        blk.statics.append(Static("tt", x0 + g["tt"], y, PZ, tag="TT-USM"))
    if sec.opts["vanalar"]:
        _inst(blk, tags, shifts, "504B", "valve_manual", x0 + g["b"], y)
    _bypass(blk, sec, x0, g["width"], tags, shifts, ctx, g["bypass"])
    _ports(blk, x0, g["width"], [y])
    return blk


def metering(sec, x0, ys, tags, shifts, ctx) -> Block:
    """A – [PAY PT/TT] – meter – PT/TT – [flow control valve] – B – [C]; options widen the section."""
    g, blk, o = METER, Block(), sec.opts
    sym = {"turbin": "turbine_meter", "usm": "usm", "rotary": "rotary_meter", "orifis": "orifice_meter"}[o["sayac"]]
    vsym = {"aktuatorlu": "valve_actuated", "manuel": "valve_manual"}
    pay = 6.0 if o["pay_check"] else 0.0
    fcv = 6.5 if o["akis_kontrol_vanasi"] else 0.0
    cv = 6.5 if o["c_vanasi"] else 0.0
    width = g["width"] + pay + fcv + cv
    _lines(blk, x0, width, ys)
    for i, y in enumerate(ys, 1):
        if o["a_vanasi"] != "yok":
            _inst(blk, tags, shifts, f"50{i}A", vsym[o["a_vanasi"]], x0 + g["a"], y)
        if pay:
            blk.statics.append(Static("pt", x0 + 8.0, y, PZ, tag=f"PT-HAT{i}-PAY"))
            blk.statics.append(Static("tt", x0 + 11.0, y, PZ, tag=f"TT-HAT{i}-PAY"))
        _inst(blk, tags, shifts, f"FT-{i}", sym, x0 + g["ft"] + pay, y)
        blk.statics.append(Static("pt", x0 + g["pt"] + pay, y, PZ, tag=f"PT-HAT{i}"))
        blk.statics.append(Static("tt", x0 + g["tt"] + pay, y, PZ, tag=f"TT-HAT{i}"))
        if fcv:
            _inst(blk, tags, shifts, f"FCV-50{i}", "flow_control_valve", x0 + g["b"] + pay, y)
        _inst(blk, tags, shifts, f"50{i}B", vsym[o["b_vanasi"]], x0 + g["b"] + pay + fcv, y)
        if cv:
            _inst(blk, tags, shifts, f"50{i}C", "valve_manual", x0 + g["b"] + pay + fcv + cv, y)
    _bypass(blk, sec, x0, width, tags, shifts, ctx, width / 2)
    _ports(blk, x0, width, ys)
    return blk


def _regulation(sec, x0, ys, tags, shifts, ctx, heating) -> Block:
    g, blk = REG, Block()
    psv = 6.0 if sec.opts["psv"] == "hat_basina" else 0.0
    width = g["width"] + psv
    _lines(blk, x0, width, ys)
    for i, y in enumerate(ys, 1):
        if sec.opts["a_vanasi"]:
            _inst(blk, tags, shifts, f"60{i}A", "valve_manual", x0 + g["a"], y)
        if heating:
            blk.statics.append(Static("exchanger", x0 + g["ex"], y, 0.0))
        rtag = _inst(blk, tags, shifts, f"60{i}R", "regulator", x0 + g["r"], y)
        blk.statics.append(Static("pt", x0 + g["pt"], y, PZ, tag=f"PT-{rtag}"))
        if heating:
            blk.statics.append(Static("tt", x0 + g["hot"], y + 3.0, WZ_HOT, tag=f"TT-Kazan-eşanjör{i}"))
        if psv:
            _inst(blk, tags, shifts, f"608{'ABCD'[i - 1]}", "psv", x0 + g["b"], y)
        _inst(blk, tags, shifts, f"60{i}B", "valve_manual", x0 + g["b"] + psv, y)
        if heating:
            blk.pipes.append(Pipe(((x0 + g["hot"], y + 1.2, WZ_HOT), (x0 + g["ex"] + 1.0, y + 1.2, WZ_HOT)), 6, "hot"))
            blk.pipes.append(Pipe(((x0 + g["cold"], y - 1.2, WZ_COLD), (x0 + g["ex"] - 1.0, y - 1.2, WZ_COLD)), 6, "cold"))
    if heating:
        blk.hot_x, blk.cold_x = x0 + g["hot"], x0 + g["cold"]
    _ports(blk, x0, width, ys)
    return blk


def heating_regulation(sec, x0, ys, tags, shifts, ctx) -> Block:
    return _regulation(sec, x0, ys, tags, shifts, ctx, True)


def regulation(sec, x0, ys, tags, shifts, ctx) -> Block:
    return _regulation(sec, x0, ys, tags, shifts, ctx, False)


BUILDERS = {"filter": filter_, "usm_control": usm_control, "metering": metering,
            "heating_regulation": heating_regulation, "regulation": regulation}


def inlet(cfg, x_hdr, tags, shifts, ctx) -> Block:
    g, blk, y = INLET, Block(), ctx["y_mid"]
    blk.pipes.append(Pipe(((x_hdr + g["start"], y, PZ), (x_hdr, y, PZ)), 12))
    _inst(blk, tags, shifts, cfg.giris["vana"], "valve_actuated", x_hdr + g["valve"], y)
    if cfg.giris["pt"]:
        blk.statics.append(Static("pt", x_hdr + g["pt"], y, PZ, tag="PT-giriş"))
    if cfg.giris["tt"]:
        blk.statics.append(Static("tt", x_hdr + g["tt"], y, PZ, tag="TT-giriş"))
    for dx in g["supports"]:
        blk.statics.append(Static("support", x_hdr + dx, y, PZ))
    return blk


def exit_(cfg, x_hdr, tags, shifts, ctx) -> Block:
    """Outlet run outside the shelter with the safety branch (PSV first, then pressure switches)."""
    g, blk, y = EXIT, Block(), ctx["y_mid"]
    blk.pipes.append(Pipe(((x_hdr, y, PZ), (x_hdr + g["end"], y, PZ)), 12))
    branch = ([(cfg.cikis["psv"], "psv")] if cfg.cikis["psv"] else []) + \
             [(t, "pressure_switch") for t in cfg.cikis["basinc_anahtari"]]
    if branch:
        blk.pipes.append(Pipe(((x_hdr + g["sw"], y, PZ), (x_hdr + g["sw"], y - 21.5, PZ)), 6))
    for k, (tag, sym) in enumerate(branch):
        off = 5.0 + (0 if k == 0 else 1.5 + 4.5 * k) if cfg.cikis["psv"] else 6.0 + 4.5 * k
        _inst(blk, tags, shifts, tag, sym, x_hdr + g["sw"], y - off, axis="y")
    _inst(blk, tags, shifts, cfg.cikis["vana"], "valve_actuated", x_hdr + g["valve"], y)
    if cfg.cikis["pt"]:
        blk.statics.append(Static("pt", x_hdr + g["pt"], y, PZ, tag="PT-çıkış"))
    if cfg.cikis["tt"]:
        blk.statics.append(Static("tt", x_hdr + g["tt"], y, PZ, tag="TT-çıkış"))
    for dx in g["supports"]:
        blk.statics.append(Static("support", x_hdr + dx, y, PZ))
    return blk


ARA_PSV_GAP = 6.0


def ara_psv(tag, x_a, ctx, tags, shifts) -> Block:
    """PSV on a short branch hanging from the link between two pushed-apart headers."""
    blk, y = Block(), ctx["y_mid"]
    xb = x_a + ARA_PSV_GAP / 2
    blk.pipes.append(Pipe(((xb, y, PZ), (xb, y + 9.5, PZ)), 6))
    _inst(blk, tags, shifts, tag, "psv", xb, y + 8.0, axis="y")
    return blk
