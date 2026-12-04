"""RMS-A station topology (from the old screen's P&ID). World units; flow along +x.

Main skid: gas train with parallel lines spread along y.
Front skid: circulation pumps, boilers, fuel-gas line."""

from dataclasses import dataclass, field

from symbols import HEATER_BURNER, HEATER_HALF, HEATER_R, HEATER_Z

PZ = 3.0        # gas pipe centreline height
WZ_HOT = 1.9    # hot water header height (runs under the gas pipes)
WZ_COLD = 1.3   # cold water header height


@dataclass(frozen=True)
class Instance:
    tag: str
    sym: str
    x: float
    y: float
    z: float
    axis: str


@dataclass(frozen=True)
class Static:
    kind: str
    x: float
    y: float
    z: float
    axis: str = "x"
    tag: str = ""


@dataclass(frozen=True)
class Pipe:
    points: tuple
    width_px: float
    kind: str = "gas"


@dataclass
class Station:
    skids: list = field(default_factory=list)
    pipes: list = field(default_factory=list)
    instances: list = field(default_factory=list)
    statics: list = field(default_factory=list)


# x positions along the gas train
X_IN0, X_201, X_PT_IN, X_TT_IN, X_H1 = -8.0, -2.5, 0.0, 3.0, 6.0
X_30A, X_FLT, X_PDT, X_30B, X_H2 = 9.0, 16.0, 19.1, 22.5, 26.0
X_504A, X_USM, X_PT_USM, X_TT_USM, X_504B, X_511, X_H3 = 29.0, 37.0, 42.3, 45.3, 50.0, 39.5, 53.0
X_50A, X_FT, X_PT_FT, X_TT_FT, X_50B, X_H4 = 56.5, 64.0, 69.0, 72.0, 76.0, 79.0
X_60A, X_EX, X_60R, X_PT_R, X_60B, X_H5 = 82.5, 88.5, 95.0, 99.6, 103.5, 106.5
X_SW, X_211, X_PT_OUT, X_TT_OUT, X_OUT1 = 112.5, 118.0, 122.0, 125.0, 127.5
X_COLD_RISER, X_HOT_RISER = 86.4, 91.2
MAIN_SKID_X0, MAIN_SKID_X1, FRONT_SKID_X1 = 4.5, 109.0, 101.0   # inlet/outlet stay outside the shelter
X_FUEL_SPLIT, X_SS, X_FJOIN, X_FM, X_PT_F, X_TT_F, X_710 = 100.0, 96.0, 91.5, 87.0, 83.3, 80.3, 76.0
X_BYP1, X_700, X_BYP0, X_FUEL_DOWN = 90.5, 81.0, 72.0, 58.0
SUPPORTS_X = (-5.5, 1.5, 110.8, 126.5)
W_MAX, H_MAX = 1740, 900

LINE_Y0, LINE_DY = 6.0, 14.0   # wide spacing leaves room for the user's value boxes
HEATER_DX, HEATER_X0 = 15.0, 8.0
# front-skid rows, as offsets from the front skid's back edge (FRONT0 = bypass line + 4)
D_HOT_HDR, D_COLD_HDR, D_PUMP, D_HEATER, PUMP_DX = -1.0, 0.8, 3.0, 14.0, 13.0
D_FUEL, D_FUEL_A, D_FUEL_B, D_FUEL_BYP, D_FUEL_HDR, D_FRONT_DEPTH = 8.0, 5.0, 11.5, 14.5, 22.0, 24.0


def _lines(n):
    return [LINE_Y0 + LINE_DY * i for i in range(n)]


def station(n_filters=3, n_meter_lines=3, n_reg_lines=3, n_heaters=3) -> Station:
    st = Station()
    I, Sx, Pp = st.instances.append, st.statics.append, st.pipes.append

    ys_f, ys_m, ys_r = _lines(n_filters), _lines(n_meter_lines), _lines(n_reg_lines)
    y_all = ys_f + ys_m + ys_r
    y_lo, y_hi = min(y_all), max(y_all)
    y_mid = LINE_Y0 + LINE_DY * (max(n_filters, n_meter_lines, n_reg_lines) - 1) / 2
    y_byp = y_hi + 4.0

    f0 = y_byp + 4.0
    Y_HOT_HDR, Y_COLD_HDR, HEATER_Y = f0 + D_HOT_HDR, f0 + D_COLD_HDR, f0 + D_HEATER
    Y_FUEL, Y_FUEL_A, Y_FUEL_B = f0 + D_FUEL, f0 + D_FUEL_A, f0 + D_FUEL_B
    Y_FUEL_BYP, Y_FUEL_HDR = f0 + D_FUEL_BYP, f0 + D_FUEL_HDR
    st.skids = [(MAIN_SKID_X0, 2.0, MAIN_SKID_X1, y_byp + 2.0), (-6.0, f0, FRONT_SKID_X1, f0 + D_FRONT_DEPTH)]

    # ---- inlet ----
    Pp(Pipe(((X_IN0, y_mid, PZ), (X_H1, y_mid, PZ)), 12))
    I(Instance("201A", "valve_actuated", X_201, y_mid, PZ, "x"))
    Sx(Static("pt", X_PT_IN, y_mid, PZ, tag="PT-giriş"))
    Sx(Static("tt", X_TT_IN, y_mid, PZ, tag="TT-giriş"))
    for xs in SUPPORTS_X:
        Sx(Static("support", xs, y_mid, PZ))

    # ---- filters ----
    Pp(Pipe(((X_H1, min(ys_f), PZ), (X_H1, max(ys_f), PZ)), 11))
    for i, y in enumerate(ys_f, 1):
        Pp(Pipe(((X_H1, y, PZ), (X_H2, y, PZ)), 10))
        I(Instance(f"30{i}A", "valve_manual", X_30A, y, PZ, "x"))
        Sx(Static("filter", X_FLT, y, 0.0))
        Sx(Static("pdt", X_PDT, y, PZ))
        I(Instance(f"30{i}B", "valve_manual", X_30B, y, PZ, "x"))
    Pp(Pipe(((X_H2, min(ys_f), PZ), (X_H2, y_byp, PZ), (X_H3, y_byp, PZ)), 11))

    # ---- check metering (USM) + bypass 511 ----
    Pp(Pipe(((X_H2, y_mid, PZ), (X_H3, y_mid, PZ)), 11))
    I(Instance("504A", "valve_manual", X_504A, y_mid, PZ, "x"))
    I(Instance("USM", "usm", X_USM, y_mid, PZ, "x"))
    Sx(Static("pt", X_PT_USM, y_mid, PZ, tag="PT-USM"))
    Sx(Static("tt", X_TT_USM, y_mid, PZ, tag="TT-USM"))
    I(Instance("504B", "valve_manual", X_504B, y_mid, PZ, "x"))
    I(Instance("511", "valve_manual", X_511, y_byp, PZ, "x"))

    # ---- metering lines ----
    Pp(Pipe(((X_H3, min(ys_m), PZ), (X_H3, y_byp, PZ)), 11))
    for i, y in enumerate(ys_m, 1):
        Pp(Pipe(((X_H3, y, PZ), (X_H4, y, PZ)), 10))
        I(Instance(f"50{i}A", "valve_actuated", X_50A, y, PZ, "x"))
        I(Instance(f"FT-{i}", "turbine_meter", X_FT, y, PZ, "x"))
        Sx(Static("pt", X_PT_FT, y, PZ, tag=f"PT-HAT{i}"))
        Sx(Static("tt", X_TT_FT, y, PZ, tag=f"TT-HAT{i}"))
        I(Instance(f"50{i}B", "valve_actuated", X_50B, y, PZ, "x"))
    Pp(Pipe(((X_H4, min(ys_m + ys_r), PZ), (X_H4, max(ys_m + ys_r), PZ)), 11))

    # ---- heating + regulation lines ----
    for i, y in enumerate(ys_r, 1):
        Pp(Pipe(((X_H4, y, PZ), (X_H5, y, PZ)), 10))
        I(Instance(f"60{i}A", "valve_manual", X_60A, y, PZ, "x"))
        Sx(Static("exchanger", X_EX, y, 0.0))
        I(Instance(f"60{i}R", "regulator", X_60R, y, PZ, "x"))
        Sx(Static("pt", X_PT_R, y, PZ, tag=f"PT-60{i}R"))
        I(Instance(f"60{i}B", "valve_manual", X_60B, y, PZ, "x"))
        # hot water in (with heater-temperature TT), cold water out
        Pp(Pipe(((X_HOT_RISER, y + 1.2, WZ_HOT), (X_EX + 1.0, y + 1.2, WZ_HOT)), 6, "hot"))
        Sx(Static("tt", X_HOT_RISER, y + 3.0, WZ_HOT, tag=f"TT-Kazan-eşanjör{i}"))
        Pp(Pipe(((X_COLD_RISER, y - 1.2, WZ_COLD), (X_EX - 1.0, y - 1.2, WZ_COLD)), 6, "cold"))
    Pp(Pipe(((X_HOT_RISER, min(ys_r) + 1.2, WZ_HOT), (X_HOT_RISER, Y_HOT_HDR, WZ_HOT)), 7, "hot"))
    Pp(Pipe(((X_COLD_RISER, min(ys_r) - 1.2, WZ_COLD), (X_COLD_RISER, Y_COLD_HDR, WZ_COLD)), 7, "cold"))

    # ---- outlet ----
    Pp(Pipe(((X_H5, min(ys_r), PZ), (X_H5, Y_FUEL, PZ)), 11))
    Pp(Pipe(((X_H5, y_mid, PZ), (X_OUT1, y_mid, PZ)), 12))
    # safety branch: PSV first, then the pressure switches
    Pp(Pipe(((X_SW, y_mid, PZ), (X_SW, y_mid - 21.5, PZ)), 6))
    for k, (tag, sym) in enumerate((("608A", "psv"), ("PAH 608", "pressure_switch"),
                                    ("PAHH 211A", "pressure_switch"), ("PAHH 211B", "pressure_switch"))):
        I(Instance(tag, sym, X_SW, y_mid - 5.0 - (0 if k == 0 else 1.5 + 4.5 * k), PZ, "y"))
    I(Instance("211A", "valve_actuated", X_211, y_mid, PZ, "x"))
    Sx(Static("pt", X_PT_OUT, y_mid, PZ, tag="PT-çıkış"))
    Sx(Static("tt", X_TT_OUT, y_mid, PZ, tag="TT-çıkış"))

    # ---- fuel gas line (taken from the outlet header, flows -x) ----
    Pp(Pipe(((X_H5, Y_FUEL, PZ), (X_FUEL_SPLIT, Y_FUEL, PZ)), 7, "fuel"))
    for yb, tag in ((Y_FUEL_A, "761B-SS"), (Y_FUEL_B, "762B-SS")):
        Pp(Pipe(((X_FUEL_SPLIT, Y_FUEL, PZ), (X_FUEL_SPLIT, yb, PZ), (X_FJOIN, yb, PZ), (X_FJOIN, Y_FUEL, PZ)), 7, "fuel"))
        I(Instance(tag, "slam_shut", X_SS, yb, PZ, "x"))
    Pp(Pipe(((X_FJOIN, Y_FUEL, PZ), (X_FUEL_DOWN, Y_FUEL, PZ), (X_FUEL_DOWN, Y_FUEL_HDR, PZ),
             (HEATER_X0 - 3.0, Y_FUEL_HDR, PZ)), 7, "fuel"))
    I(Instance("Yakıt sayacı", "fuel_meter", X_FM, Y_FUEL, PZ, "x"))
    I(Instance("710", "valve_manual", X_710, Y_FUEL, PZ, "x"))
    Sx(Static("pt", X_PT_F, Y_FUEL, PZ, tag="PT-yakıt"))
    Sx(Static("tt", X_TT_F, Y_FUEL, PZ, tag="TT-yakıt"))
    Pp(Pipe(((X_BYP1, Y_FUEL, PZ), (X_BYP1, Y_FUEL_BYP, PZ), (X_BYP0, Y_FUEL_BYP, PZ), (X_BYP0, Y_FUEL, PZ)), 7, "fuel"))
    I(Instance("700", "valve_manual", X_700, Y_FUEL_BYP, PZ, "x"))

    # ---- boilers, pumps (on the hot line), water headers ----
    x_hs = [HEATER_X0 + HEATER_DX * i for i in range(n_heaters)]
    yp = f0 + D_PUMP
    Pp(Pipe(((X_HOT_RISER, Y_HOT_HDR, WZ_HOT), (min(x_hs) - PUMP_DX, Y_HOT_HDR, WZ_HOT)), 7, "hot"))
    Pp(Pipe(((X_COLD_RISER, Y_COLD_HDR, WZ_COLD), (min(x_hs) - 1.0, Y_COLD_HDR, WZ_COLD)), 7, "cold"))
    for i, xh in enumerate(x_hs, 1):
        xp = xh - PUMP_DX
        I(Instance(f"Kazan-{i}", "heater", xh, HEATER_Y, 0.8, "y"))
        I(Instance(f"Pompa-{i}", "pump", xp, yp, WZ_HOT, "x"))
        # cold return -> boiler inlet
        Pp(Pipe(((xh - 1.0, Y_COLD_HDR, WZ_COLD), (xh - 1.0, HEATER_Y - HEATER_HALF, WZ_COLD),
                 (xh - 1.0, HEATER_Y - HEATER_HALF, HEATER_Z)), 6, "cold"))
        # boiler outlet -> pump suction (front) ; pump discharge (top) -> hot header
        z_top = HEATER_Z + HEATER_R
        Pp(Pipe(((xh, HEATER_Y - 1.2, z_top), (xh, HEATER_Y - HEATER_HALF - 1.0, z_top), (xh, HEATER_Y - HEATER_HALF - 1.0, WZ_HOT),
                 (xh, yp, WZ_HOT), (xp + 1.2, yp, WZ_HOT)), 6, "hot"))
        Pp(Pipe(((xp, yp - 0.55, WZ_HOT + 1.4), (xp, Y_HOT_HDR, WZ_HOT + 1.4),
                 (xp, Y_HOT_HDR, WZ_HOT)), 6, "hot"))
        Pp(Pipe(((xh, Y_FUEL_HDR, 2.0), (xh, HEATER_Y + HEATER_BURNER, 2.0)), 5, "fuel"))
    return st


def check(st: Station) -> None:
    """Raise ValueError when sprites overlap or leave the 1740x900 mimic (e.g. too many lines)."""
    import sprites
    rows = sprites.placement_rows(st)
    problems = []
    for i, a in enumerate(rows):
        if a["x"] < 0 or a["y"] < 0 or a["x"] + a["w"] > W_MAX or a["y"] + a["h"] > H_MAX:
            problems.append(f"{a['tag']} mimik alanı dışında")
        for b in rows[i + 1:]:
            if a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]:
                problems.append(f"{a['tag']} ile {b['tag']} üst üste")
    if problems:
        raise ValueError("Bu hat sayılarıyla yerleşim 1740x900 alana sığmıyor: " + "; ".join(problems[:8]))
