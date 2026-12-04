"""Section builders. Each returns a Block in world coordinates; the engine connects blocks."""

from dataclasses import dataclass, field


@dataclass
class Port:
    x: float
    y0: float
    y1: float


@dataclass
class Block:
    instances: list = field(default_factory=list)
    statics: list = field(default_factory=list)
    pipes: list = field(default_factory=list)
    width: float = 0.0
    gas_in: Port | None = None
    gas_out: Port | None = None
    hot_x: float | None = None      # hot-water riser x (heating_regulation)
    cold_x: float | None = None     # cold-water riser x
    ys: list = field(default_factory=list)   # line y positions used by this block


def build_section(sec, x0: float, ys: list[float], tags, shifts: dict | None = None, ctx: dict | None = None) -> Block:
    """sec: config.Section; x0: x of its gas-in header; ys: y of each line (len == sec.hat);
    shifts: final tag -> along-pipe offset (world units); ctx: station-wide values (y_mid, y_byp)."""
    from modules import main
    return main.BUILDERS[sec.tip](sec, x0, ys, tags, shifts or {}, ctx or {})
