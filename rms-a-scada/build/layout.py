"""Station data types, the overlap/frame check, and the Gölbaşı convenience wrapper.
The layout itself lives in engine.py and modules/."""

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
    tag: str = ""


@dataclass(frozen=True)
class Pipe:
    points: tuple
    width_px: float
    kind: str = "gas"


@dataclass
class Station:
    skids: list = field(default_factory=list)
    scale: float = 9.4
    pipes: list = field(default_factory=list)
    instances: list = field(default_factory=list)
    statics: list = field(default_factory=list)


W_MAX, H_MAX = 1740, 900
GOLBASI_TOML = __import__("pathlib").Path(__file__).resolve().parents[1] / "stations" / "golbasi.toml"


def station(n_filters=3, n_meter_lines=3, n_reg_lines=3, n_heaters=3) -> Station:
    """Gölbaşı station with optional line counts (kept for tests and quick experiments).
    The layout itself is done by engine.layout from the station definition."""
    import dataclasses

    import config
    import engine
    cfg = config.load_station(GOLBASI_TOML)
    counts = {"filter": n_filters, "metering": n_meter_lines, "heating_regulation": n_reg_lines}
    secs = [config.Section(s.tip, counts.get(s.tip, s.hat), s.opts) for s in cfg.bolumler]
    for s in secs:
        if not 1 <= s.hat <= 4:
            raise config.ConfigError(f"golbasi.toml: hat 1–4 arası olmalı, {s.hat} verildi")
    isitma = dict(cfg.isitma, kazan=n_heaters, pompa=min(3, n_heaters))
    tag = {"bolum:2/504A": "505A", "bolum:2/504B": "505B"} if n_meter_lines >= 4 else {}  # address list: USM = 505A/B
    return engine.layout(dataclasses.replace(cfg, bolumler=secs, isitma=isitma, tag=tag))


def check(st: Station) -> None:
    """Raise ValueError when sprites overlap or leave the 1740x900 mimic (e.g. too many lines)."""
    import sprites
    rows = sprites.placement_rows(st)
    problems = []
    for i, a in enumerate(rows):
        if a["x"] < 0 or a["y"] < 0 or a["x"] + a["w"] > W_MAX or a["y"] + a["h"] > H_MAX:
            problems.append(f"{a['tag']} mimik alanı dışında")
        for b in rows[i + 1:]:
            if {a["symbol"], b["symbol"]} == {"pump", "heater_y"}:
                continue     # pump row sits just behind the boilers by design; their drawings do not touch
            if a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]:
                problems.append(f"{a['tag']} ile {b['tag']} üst üste")
    problems += _covered_statics(st, rows)
    if problems:
        raise ValueError("Bu hat sayılarıyla yerleşim 1740x900 alana sığmıyor: " + "; ".join(problems[:8]))


COVERABLE = ("pt", "tt", "pdt", "filter", "exchanger")


def _covered_statics(st, rows) -> list[str]:
    """An instrument head or vessel whose anchor falls inside an equipment sprite's drawing box
    would be hidden by that PNG (e.g. a regulator shifted onto its own PT)."""
    import iso
    from scene import anchor
    k = iso.S / iso.DEFAULT[0]
    m, mb = round(4 * k), round(12 * k)       # margins measure_boxes.py adds around the drawing
    out = []
    for s in st.statics:
        if s.kind not in COVERABLE:
            continue
        X, Y = anchor(s.x, s.y, s.z)
        for r in rows:
            if r["x"] + m <= X <= r["x"] + r["w"] - mb and r["y"] + mb <= Y <= r["y"] + r["h"] - m:
                out.append(f"{r['tag']}, {s.tag or s.kind} ({s.x:g}, {s.y:g}) üstünü örtüyor")
    return out
