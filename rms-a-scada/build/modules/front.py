"""Front skid: boilers + circulation pumps (left) and the fuel-gas line (right).
Positions are relative to the first and last gas headers, rows relative to the front skid edge f0."""

from layout import Instance, Pipe, Static
from modules import Block
from modules.main import GAP, PZ, WZ_COLD, WZ_HOT, _inst, half, place, put_items
from symbols import HEATER_BURNER, HEATER_HALF, HEATER_R, HEATER_Z

# rows (offsets from f0 = bypass line + 4)
D_HOT_HDR, D_COLD_HDR, D_HEATER, D_PUMP, D_COLLECTOR = -1.0, 0.8, 14.0, 4.0, 7.0
PUMP_FX, SUCTION_DX, COLD_DX = -4.5, 3.0, 1.0   # pump row behind the boilers (shared headers), cold drop beside
D_FUEL, D_FUEL_A, D_FUEL_B, D_FUEL_BYP, D_FUEL_HDR, D_FRONT_DEPTH = 8.0, 5.0, 11.5, 14.5, 22.0, 24.0
HEATER_DX, HEATER_DX0, PID_DX = 15.0, 2.0, 14.0   # heater x0 relative to the first header
PID_DY, PID_HALF = 6.5, 3.5            # PID group: branch spacing (y) and half length (x)
D_SUCTION, D_PID_UP = -1.5, 2.5        # PID group stations: pump suction header behind the pumps; top branch above the collector
HEATING_RIGHT, FUEL_CLEAR = 6.5, 2.0   # boiler block's right reach past the last boiler; gap to the fuel line
# fuel line x offsets relative to the last (outlet) header; fuel flows -x
FUEL = dict(split=-6.5, ss=-10.5, join=-15.0, fm=-19.5, pt=-23.2, tt=-26.2, valve=-30.5,
            byp1=-16.0, byp_valve=-25.5, byp0=-34.5, down=-48.5)
FRONT_X0, FRONT_X1 = -12.0, -5.5     # front skid: first header + X0 .. last header + X1
D_FUEL_ROUTE, ENTRY_PAST_SPLIT = 2.0, 2.5   # tap route row (behind the fuel rows) and entry point past the split
VALVE2_PITCH = 6.5


def fuel_offsets(cfg) -> dict:
    """Fuel-line x offsets relative to the tap header; an `ekipman` list re-spaces the row after the join."""
    g = dict(FUEL)
    items = cfg.yakit.get("ekipman") if cfg.yakit else None
    if items:
        xs = place(items, g["join"] - 1.5, -1.0)
        g["items"] = xs
        g["byp0"] = xs[-1] - half(items[-1]) - 1.0
        g["byp_valve"] = (g["byp1"] + g["byp0"]) / 2
        g["down"] = g["byp0"] - 14.0
    elif cfg.yakit and cfg.yakit["vana2"]:
        for k in ("fm", "pt", "tt", "valve", "byp_valve", "byp0", "down"):
            g[k] -= VALVE2_PITCH
    return g


def heater_xs(x_first, n):
    return [x_first + HEATER_DX0 + HEATER_DX * i for i in range(n)]


def heating(cfg, x_first, f0, hot_x, cold_x, ys_reg, tags, shifts, with_fuel, dx=0.0, dy=0.0, fuel_dy=0.0) -> Block:
    """dx/dy (kaydir "isitma") move boilers and pumps; the corridor headers stay on their rows."""
    blk = Block()
    y_hot, y_cold, hy = f0 + D_HOT_HDR, f0 + D_COLD_HDR, f0 + D_HEATER + dy
    xs = heater_xs(x_first + dx, cfg.isitma["kazan"])
    P = blk.pipes.append
    P(Pipe(((hot_x, min(ys_reg) + 1.2, WZ_HOT), (hot_x, y_hot, WZ_HOT)), 7, "hot"))
    P(Pipe(((cold_x, min(ys_reg) - 1.2, WZ_COLD), (cold_x, y_cold, WZ_COLD)), 7, "cold"))
    n_pumps = cfg.isitma["pompa"]
    pumps_x = [xh + PUMP_FX for xh in xs[len(xs) - n_pumps:]]
    pid_x = max(xs) + PID_DX if cfg.isitma["pid_grubu"] else None
    # corridor headers span the riser and every consumer, wherever the regulation section sits
    hot_span = [hot_x] + pumps_x
    cold_span = [cold_x] + [xh + COLD_DX for xh in xs]
    P(Pipe(((min(hot_span), y_hot, WZ_HOT), (max(hot_span), y_hot, WZ_HOT)), 7, "hot"))
    P(Pipe(((min(cold_span), y_cold, WZ_COLD), (max(cold_span), y_cold, WZ_COLD)), 7, "cold"))
    z_top = HEATER_Z + HEATER_R
    yp, y_col = f0 + D_PUMP + dy, f0 + D_COLLECTOR + dy
    y_suc = yp + D_SUCTION      # pump suction header when the PID group sits between collector and pumps
    if pid_x is not None:
        # PID group between the boilers and the pumps (EÜAŞ-1): collector -> inlet manifold xa ->
        # OV-1 / PID-KV (manual bypass) / OV-2 in parallel -> outlet manifold xb -> pump suction header
        rows = [y_col - D_PID_UP + k * PID_DY for k in range(3)]
        xa, xb = pid_x - PID_HALF, pid_x + PID_HALF
        P(Pipe(((xa, rows[0], WZ_HOT), (xa, rows[-1], WZ_HOT)), 6, "hot"))
        P(Pipe(((xb, y_suc, WZ_HOT), (xb, rows[-1], WZ_HOT)), 6, "hot"))
        for yr in rows:
            P(Pipe(((xa, yr, WZ_HOT), (xb, yr, WZ_HOT)), 6, "hot"))
        for (default, sym), yr in zip((("OV-1", "proportional_valve"), ("PID-KV", "valve_manual"),
                                       ("OV-2", "proportional_valve")), rows):
            _inst(blk, tags, shifts, default, sym, pid_x, yr, axis="x", z=WZ_HOT)
    # fewer pumps than boilers: keep the slots nearest the hot header (right end), drop the far end
    pumps = [(i, xh + PUMP_FX) for i, xh in enumerate(xs[len(xs) - n_pumps:], 1)]
    # pumps first, so a boiler in front draws over the pump behind it
    for i, xp in pumps:
        _inst(blk, tags, shifts, f"Pompa-{i}", "pump", xp, yp, axis="x", z=WZ_HOT)
    for i, xh in enumerate(xs, 1):
        _inst(blk, tags, shifts, f"Kazan-{i}", "heater", xh, hy, axis="y", z=0.8)
        # cold return (shared header) -> boiler inlet at the back end
        P(Pipe(((xh + COLD_DX, y_cold, WZ_COLD), (xh + COLD_DX, hy - HEATER_HALF, WZ_COLD),
                (xh + COLD_DX, hy - HEATER_HALF, HEATER_Z)), 6, "cold"))
        # boiler outlet (top, back half) -> shared collector
        P(Pipe(((xh, hy - 1.2, z_top), (xh, hy - HEATER_HALF - 1.0, z_top), (xh, hy - HEATER_HALF - 1.0, WZ_HOT),
                (xh, y_col, WZ_HOT)), 6, "hot"))
        if with_fuel:
            y_hdr = f0 + D_FUEL_HDR + fuel_dy
            P(Pipe(((xh, y_hdr, PZ), (xh, y_hdr, 2.0), (xh, hy + HEATER_BURNER, 2.0)), 5, "fuel"))
    y_from = y_suc if pid_x is not None else y_col
    for i, xp in pumps:
        xc = xp + SUCTION_DX
        # suction (shared collector, or the suction header after the PID group) -> axial suction ;
        # discharge -> shared hot header
        P(Pipe(((xc, y_from, WZ_HOT), (xc, yp, WZ_HOT), (xp + 1.2, yp, WZ_HOT)), 6, "hot"))
        P(Pipe(((xp, yp - 0.55, WZ_HOT + 1.4), (xp, y_hot, WZ_HOT + 1.4), (xp, y_hot, WZ_HOT)), 6, "hot"))
    suctions = [xp + SUCTION_DX for _, xp in pumps]
    if pid_x is not None:
        P(Pipe(((min(xs), y_col, WZ_HOT), (pid_x - PID_HALF, y_col, WZ_HOT)), 7, "hot"))       # collector -> group
        P(Pipe(((min(suctions), y_suc, WZ_HOT), (pid_x + PID_HALF, y_suc, WZ_HOT)), 7, "hot"))  # group -> pumps
    else:
        xs_col = list(xs) + suctions
        P(Pipe(((min(xs_col), y_col, WZ_HOT), (max(xs_col), y_col, WZ_HOT)), 7, "hot"))
    return blk


def fuel(cfg, x_last, x_first, f0, tags, shifts, dx=0.0, dy=0.0, entry_x=None) -> Block:
    """dx/dy (kaydir "yakit") move the fuel equipment; the tap stays on the outlet header."""
    g, blk, y = fuel_offsets(cfg), Block(), f0 + D_FUEL + dy
    f0 = f0 + dy
    y_hdr = f0 + D_FUEL_HDR
    X = lambda k: x_last + dx + g[k]
    P = blk.pipes.append
    slams = cfg.yakit["slam_shut"]
    P(Pipe((((entry_x if entry_x is not None else x_last), y, PZ), (X("split"), y, PZ)), 7, "fuel"))
    rows = [f0 + D_FUEL_A, f0 + D_FUEL_B][:len(slams)] if len(slams) == 2 else ([y] if slams else [])
    for yb, tag in zip(rows, slams):
        if yb != y:
            P(Pipe(((X("split"), y, PZ), (X("split"), yb, PZ), (X("join"), yb, PZ), (X("join"), y, PZ)), 7, "fuel"))
        _inst(blk, tags, shifts, tag, "slam_shut", X("ss"), yb)
    if len(slams) != 2:
        P(Pipe(((X("split"), y, PZ), (X("join"), y, PZ)), 7, "fuel"))
    x_end = x_first + HEATER_DX0 - 3.0
    P(Pipe(((X("join"), y, PZ), (X("down"), y, PZ), (X("down"), y_hdr, PZ), (x_end, y_hdr, PZ)), 7, "fuel"))
    if cfg.yakit.get("ekipman"):
        put_items(blk, cfg.yakit["ekipman"], [x_last + dx + v for v in g["items"]], y, tags, shifts)
    else:
        if cfg.yakit["vana2"]:      # valve upstream of the meter (some stations have one on each side)
            _inst(blk, tags, shifts, cfg.yakit["vana2"], "valve_manual", X("join") - 4.5, y)
        if cfg.yakit["sayac"]:
            _inst(blk, tags, shifts, "Yakıt sayacı", "fuel_meter", X("fm"), y)
        if cfg.yakit["vana"]:
            _inst(blk, tags, shifts, cfg.yakit["vana"], "valve_manual", X("valve"), y)
        if cfg.yakit["pt"]:
            blk.statics.append(Static("pt", X("pt"), y, PZ, tag="PT-yakıt"))
        if cfg.yakit["tt"]:
            blk.statics.append(Static("tt", X("tt"), y, PZ, tag="TT-yakıt"))
    if cfg.yakit["bypass"]:
        yb = f0 + D_FUEL_BYP
        P(Pipe(((X("byp1"), y, PZ), (X("byp1"), yb, PZ), (X("byp0"), yb, PZ), (X("byp0"), y, PZ)), 7, "fuel"))
        _inst(blk, tags, shifts, cfg.yakit["bypass"], "valve_manual", X("byp_valve"), yb)
    return blk
