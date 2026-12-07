"""Colours and shared gradients (user's state standard from scada-assets)."""

STATES = ("open", "transit", "closed", "fault", "unknown")
COLOR = {
    "open": "#2F9E44",
    "transit": "#FAB005",
    "closed": "#E03131",
    "fault": "#7048E8",
    "unknown": "#ADB5BD",
}
ACTUATOR = "#3B5BDB"
ROSEMOUNT = "#3F82C4"   # transmitter head colour in the background (no signal state)
BG = "#1b2129"
STEEL = {
    "s0": "#4f5962", "s1": "#d3dae0", "s2": "#98a2ab", "s3": "#454e57", "edge": "#2a3038",
    "skid_top": "#38414b", "skid_l": "#262d35", "skid_r": "#2f3740", "skid_edge": "#4d5864", "beam": "#424c57",
    "pipe_d": "#3b434c", "pipe": "#7b858f", "pipe_h": "#c8d0d8",
    "hot_d": "#4a2f31", "hot": "#8a4f52", "hot_h": "#d49a9c",
    "cold_d": "#2b3a48", "cold": "#4f6f8c", "cold_h": "#9fbad2",
    "fuel_d": "#3f4038", "fuel": "#8a8a74", "fuel_h": "#d2d2bc",
    "lcd": "#0d1217",
}


def mix(a: str, b: str, t: float) -> str:
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def _lin(id_, stops, horizontal):
    x2, y2 = ("1", "0") if horizontal else ("0", "1")
    s = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{id_}" x1="0" y1="0" x2="{x2}" y2="{y2}">{s}</linearGradient>'


def state_stops(c: str):
    return [(0, mix(c, "#ffffff", 0.45)), (0.45, c), (1, mix(c, "#000000", 0.35))]


def defs() -> str:
    st = STEEL
    steel = [(0, st["s0"]), (0.32, st["s1"]), (0.7, st["s2"]), (1, st["s3"])]
    parts = [_lin("g-steel-v", steel, True), _lin("g-steel-h", steel, False),
             _lin("g-act", state_stops(ACTUATOR), False),
             _lin("g-rosemount", [(0, "#2c5f93"), (0.32, "#7fb2e3"), (0.7, "#3f82c4"), (1, "#28507c")], True)]
    for s in STATES:
        parts.append(_lin(f"g-state-{s}", state_stops(COLOR[s]), False))
        parts.append(_lin(f"g-state-{s}-v", state_stops(COLOR[s]), True))
    # running boiler: lit burner window and its glow
    parts.append('<radialGradient id="g-flame" cx="50%" cy="60%" r="60%"><stop offset="0" stop-color="#fff3bf"/>'
                 '<stop offset="0.45" stop-color="#ffb000"/><stop offset="1" stop-color="#e8590c"/></radialGradient>')
    parts.append('<radialGradient id="g-flame-glow" r="50%"><stop offset="0" stop-color="#ffa94d" stop-opacity="0.8"/>'
                 '<stop offset="1" stop-color="#ff922b" stop-opacity="0"/></radialGradient>')
    return "<defs>" + "".join(parts) + "</defs>"
