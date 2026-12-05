"""Front skid: boilers + circulation pumps (left) and the fuel-gas line (right).
Positions are relative to the first and last gas headers, rows relative to the front skid edge f0."""

from layout import Instance, Pipe, Static
from modules import Block
from modules.main import GAP, PZ, WZ_COLD, WZ_HOT, _inst, half, place, put_items
from symbols import HEATER_BURNER, HEATER_HALF, HEATER_R, HEATER_Z

# rows (offsets from f0 = bypass line + 4)
D_HOT_HDR, D_COLD_HDR, D_HEATER = -1.0, 0.8, 8.0
PUMP_FX, PUMP_FY, SUCTION_DX, OUTLET_DY = 4.0, 12.6, 3.0, 1.5   # pump in front of its boiler; outlet row
D_FUEL, D_FUEL_A, D_FUEL_B, D_FUEL_BYP, D_FUEL_HDR, D_FRONT_DEPTH = 8.0, 5.0, 11.5, 14.5, 22.0, 24.0
HEATER_DX, HEATER_DX0, PID_DX = 15.0, 2.0, 14.0   # heater x0 relative to the first header
PID_DY, PID_HALF = 6.5, 3.5            # PID group: branch spacing (y) and half length (x)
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
    yp = hy + PUMP_FY                      # pumps stand in front of their boilers
    xs = heater_xs(x_first + dx, cfg.isitma["kazan"])
    P = blk.pipes.append
    P(Pipe(((hot_x, min(ys_reg) + 1.2, WZ_HOT), (hot_x, y_hot, WZ_HOT)), 7, "hot"))
    P(Pipe(((cold_x, min(ys_reg) - 1.2, WZ_COLD), (cold_x, y_cold, WZ_COLD)), 7, "cold"))
    n_pumps = cfg.isitma["pompa"]
    pumps_x = [xh + PUMP_FX for xh in xs[:n_pumps]]
    pid_x = max(xs) + PID_DX if cfg.isitma["pid_grubu"] else None
    collector = n_pumps < len(xs)     # fewer pumps than boilers: one outlet row joins every boiler
    # corridor headers span the riser and every consumer, wherever the regulation section sits
    hot_span = [hot_x] + pumps_x + ([pid_x] if pid_x is not None else [])
    cold_span = [cold_x] + [xh - 1.0 for xh in xs]
    P(Pipe(((min(hot_span), y_hot, WZ_HOT), (max(hot_span), y_hot, WZ_HOT)), 7, "hot"))
    P(Pipe(((min(cold_span), y_cold, WZ_COLD), (max(cold_span), y_cold, WZ_COLD)), 7, "cold"))
    if pid_x is not None:
        # PID group on the hot line: proportional valve / ball valve / proportional valve in parallel
        rows = [y_hot + k * PID_DY for k in range(3)]
        xa, xb = pid_x - PID_HALF, pid_x + PID_HALF
        for x_ in (xa, xb):
            P(Pipe(((x_, rows[0], WZ_HOT), (x_, rows[-1], WZ_HOT)), 6, "hot"))
        for yr in rows[1:]:
            P(Pipe(((xa, yr, WZ_HOT), (xb, yr, WZ_HOT)), 6, "hot"))
        for (default, sym), yr in zip((("OV-1", "proportional_valve"), ("PID-KV", "valve_manual"),
                                       ("OV-2", "proportional_valve")), rows):
            _inst(blk, tags, shifts, default, sym, pid_x, yr, axis="x", z=WZ_HOT)
    z_top = HEATER_Z + HEATER_R
    y_out, z_out = hy + OUTLET_DY, z_top + 0.6     # elevated outlet row over the boilers' front halves
    for i, xh in enumerate(xs, 1):
        _inst(blk, tags, shifts, f"Kazan-{i}", "heater", xh, hy, axis="y", z=0.8)
        # cold return -> boiler inlet (back end)
        P(Pipe(((xh - 1.0, y_cold, WZ_COLD), (xh - 1.0, hy - HEATER_HALF, WZ_COLD),
                (xh - 1.0, hy - HEATER_HALF, HEATER_Z)), 6, "cold"))
        # boiler outlet up to the outlet row
        P(Pipe(((xh, y_out, z_top), (xh, y_out, z_out)), 6, "hot"))
        if i <= n_pumps:
            xp = xh + PUMP_FX
            xc = xp + SUCTION_DX                   # suction column, beside the pump
            _inst(blk, tags, shifts, f"Pompa-{i}", "pump", xp, yp, axis="x", z=WZ_HOT)
            if not collector:
                P(Pipe(((xh, y_out, z_out), (xc, y_out, z_out)), 6, "hot"))
            # outlet row -> down -> forward -> axial suction
            P(Pipe(((xc, y_out, z_out), (xc, y_out, WZ_HOT), (xc, yp, WZ_HOT), (xp + 1.2, yp, WZ_HOT)), 6, "hot"))
            # discharge (top nozzle) back to the hot corridor header
            P(Pipe(((xp, yp - 0.55, WZ_HOT + 1.4), (xp, y_hot, WZ_HOT + 1.4), (xp, y_hot, WZ_HOT)), 6, "hot"))
        if with_fuel:
            y_hdr = f0 + D_FUEL_HDR + fuel_dy
            P(Pipe(((xh, y_hdr, PZ), (xh, y_hdr, 2.0), (xh, hy + HEATER_BURNER, 2.0)), 5, "fuel"))
    if collector:
        x_end = max(pumps_x) + SUCTION_DX if pumps_x else max(xs)
        P(Pipe(((min(xs), y_out, z_out), (max(max(xs), x_end), y_out, z_out)), 7, "hot"))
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
