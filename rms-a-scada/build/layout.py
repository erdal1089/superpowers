"""RMS-A station topology (from the old screen's P&ID). World units; flow along +x.

Main skid: gas train with parallel lines spread along y.
Front skid: circulation pumps, boilers, fuel-gas line."""

from dataclasses import dataclass, field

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
X_IN0, X_201, X_PT_IN, X_TT_IN, X_H1 = -6.0, -1.5, 1.5, 3.0, 6.0
X_30A, X_FLT, X_PDT, X_30B, X_H2 = 9.0, 16.0, 19.1, 23.0, 26.0
X_504A, X_USM, X_PT_USM, X_TT_USM, X_504B, X_511, X_H3 = 29.0, 37.0, 42.2, 43.6, 48.0, 38.5, 51.0
X_50A, X_FT, X_PT_FT, X_TT_FT, X_50B, X_H4 = 54.0, 61.0, 65.6, 67.0, 71.0, 74.0
X_60A, X_EX, X_60R, X_PT_R, X_60B, X_H5 = 77.0, 83.0, 89.5, 93.4, 97.0, 100.0
X_PSV, X_SW, X_211, X_PT_OUT, X_TT_OUT, X_OUT1 = 103.5, 106.0, 110.0, 113.5, 115.0, 118.0
X_COLD_RISER, X_HOT_RISER = 80.9, 85.3

LINE_Y0, LINE_DY = 6.0, 12.0
HEATER_DX, HEATER_X0, HEATER_Y = 15.0, 8.0, 52.0
Y_HOT_HDR, Y_COLD_HDR = 37.0, 38.6
Y_FUEL, Y_FUEL_A, Y_FUEL_B, Y_FUEL_BYP, Y_FUEL_HDR = 46.0, 43.0, 49.5, 52.5, 60.0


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

    st.skids = [(-4.0, 2.0, 108.0, y_byp + 2.0), (-6.0, 38.0, 100.0, 62.0)]

    # ---- inlet ----
    Pp(Pipe(((X_IN0, y_mid, PZ), (X_H1, y_mid, PZ)), 12))
    I(Instance("201A", "valve_actuated", X_201, y_mid, PZ, "x"))
    Sx(Static("pt", X_PT_IN, y_mid, PZ))
    Sx(Static("tt", X_TT_IN, y_mid, PZ))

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
    Sx(Static("pt", X_PT_USM, y_mid, PZ))
    Sx(Static("tt", X_TT_USM, y_mid, PZ))
    I(Instance("504B", "valve_manual", X_504B, y_mid, PZ, "x"))
    I(Instance("511", "valve_manual", X_511, y_byp, PZ, "x"))

    # ---- metering lines ----
    Pp(Pipe(((X_H3, min(ys_m), PZ), (X_H3, y_byp, PZ)), 11))
    for i, y in enumerate(ys_m, 1):
        Pp(Pipe(((X_H3, y, PZ), (X_H4, y, PZ)), 10))
        I(Instance(f"50{i}A", "valve_actuated", X_50A, y, PZ, "x"))
        I(Instance(f"FT-{i}", "turbine_meter", X_FT, y, PZ, "x"))
        Sx(Static("pt", X_PT_FT, y, PZ))
        Sx(Static("tt", X_TT_FT, y, PZ))
        I(Instance(f"50{i}B", "valve_actuated", X_50B, y, PZ, "x"))
    Pp(Pipe(((X_H4, min(ys_m + ys_r), PZ), (X_H4, max(ys_m + ys_r), PZ)), 11))

    # ---- heating + regulation lines ----
    for i, y in enumerate(ys_r, 1):
        Pp(Pipe(((X_H4, y, PZ), (X_H5, y, PZ)), 10))
        I(Instance(f"60{i}A", "valve_manual", X_60A, y, PZ, "x"))
        Sx(Static("exchanger", X_EX, y, 0.0))
        I(Instance(f"60{i}R", "regulator", X_60R, y, PZ, "x"))
        Sx(Static("pt", X_PT_R, y, PZ))
        I(Instance(f"60{i}B", "valve_manual", X_60B, y, PZ, "x"))
        # hot water in (with heater-temperature TT), cold water out
        Pp(Pipe(((X_HOT_RISER, y + 1.2, WZ_HOT), (X_EX + 1.0, y + 1.2, WZ_HOT)), 6, "hot"))
        Sx(Static("tt", X_HOT_RISER, y + 3.0, WZ_HOT))
        Pp(Pipe(((X_COLD_RISER, y - 1.2, WZ_COLD), (X_EX - 1.0, y - 1.2, WZ_COLD)), 6, "cold"))
    Pp(Pipe(((X_HOT_RISER, min(ys_r) + 1.2, WZ_HOT), (X_HOT_RISER, Y_HOT_HDR, WZ_HOT)), 7, "hot"))
    Pp(Pipe(((X_COLD_RISER, min(ys_r) - 1.2, WZ_COLD), (X_COLD_RISER, Y_COLD_HDR, WZ_COLD)), 7, "cold"))

    # ---- outlet ----
    Pp(Pipe(((X_H5, min(ys_r), PZ), (X_H5, Y_FUEL, PZ)), 11))
    Pp(Pipe(((X_H5, y_mid, PZ), (X_OUT1, y_mid, PZ)), 12))
    I(Instance("608A", "psv", X_PSV, y_mid, PZ, "x"))
    Pp(Pipe(((X_SW, y_mid, PZ), (X_SW, y_mid - 15.5, PZ)), 6))
    for k, tag in enumerate(("PAH 608", "PAHH 211A", "PAHH 211B")):
        I(Instance(tag, "pressure_switch", X_SW, y_mid - 6.0 - 4.5 * k, PZ, "y"))
    I(Instance("211A", "valve_actuated", X_211, y_mid, PZ, "x"))
    Sx(Static("pt", X_PT_OUT, y_mid, PZ))
    Sx(Static("tt", X_TT_OUT, y_mid, PZ))

    # ---- fuel gas line (taken from the outlet header, flows -x) ----
    Pp(Pipe(((X_H5, Y_FUEL, PZ), (97.0, Y_FUEL, PZ)), 7, "fuel"))
    for yb, tag in ((Y_FUEL_A, "761B-SS"), (Y_FUEL_B, "762B-SS")):
        Pp(Pipe(((97.0, Y_FUEL, PZ), (97.0, yb, PZ), (87.0, yb, PZ), (87.0, Y_FUEL, PZ)), 7, "fuel"))
        I(Instance(tag, "slam_shut", 92.0, yb, PZ, "x"))
    Pp(Pipe(((87.0, Y_FUEL, PZ), (58.0, Y_FUEL, PZ), (58.0, Y_FUEL_HDR, PZ),
             (HEATER_X0 - 3.0, Y_FUEL_HDR, PZ)), 7, "fuel"))
    I(Instance("710", "valve_manual", 82.5, Y_FUEL, PZ, "x"))
    Sx(Static("fuel_meter", 77.0, Y_FUEL, PZ))
    Sx(Static("pt", 72.5, Y_FUEL, PZ))
    Sx(Static("tt", 71.0, Y_FUEL, PZ))
    Pp(Pipe(((85.0, Y_FUEL, PZ), (85.0, Y_FUEL_BYP, PZ), (68.5, Y_FUEL_BYP, PZ), (68.5, Y_FUEL, PZ)), 7, "fuel"))
    I(Instance("700", "valve_manual", 77.0, Y_FUEL_BYP, PZ, "x"))

    # ---- boilers, pumps, water headers ----
    x_hs = [HEATER_X0 + HEATER_DX * i for i in range(n_heaters)]
    Pp(Pipe(((X_HOT_RISER, Y_HOT_HDR, WZ_HOT), (min(x_hs), Y_HOT_HDR, WZ_HOT)), 7, "hot"))
    Pp(Pipe(((X_COLD_RISER, Y_COLD_HDR, WZ_COLD), (min(x_hs) - 10.5, Y_COLD_HDR, WZ_COLD)), 7, "cold"))
    for i, xh in enumerate(x_hs, 1):
        xp = xh - 10.5
        I(Instance(f"Kazan-{i}", "heater", xh, HEATER_Y, 0.8, "y"))
        I(Instance(f"Pompa-{i}", "pump", xp, 40.6, WZ_COLD, "y"))
        Sx(Static("fan", xh + 2.6, HEATER_Y + 5.6, 0.0, "y"))
        Pp(Pipe(((xp, Y_COLD_HDR, WZ_COLD), (xp, 42.5, WZ_COLD), (xh - 1.5, 42.5, WZ_COLD),
                 (xh - 1.5, HEATER_Y - 3.6, WZ_COLD), (xh - 1.5, HEATER_Y - 3.6, 2.6)), 6, "cold"))
        Pp(Pipe(((xh, HEATER_Y - 1.5, 4.4), (xh, HEATER_Y - 4.6, 4.4), (xh, HEATER_Y - 4.6, WZ_HOT),
                 (xh, Y_HOT_HDR, WZ_HOT)), 6, "hot"))
        Pp(Pipe(((xh, Y_FUEL_HDR, PZ), (xh, HEATER_Y + 4.9, PZ)), 5, "fuel"))
    return st
