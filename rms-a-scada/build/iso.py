"""Isometric projection shared by the background and every symbol."""

W, H = 1740, 900          # mimic area in Reliance (px)
SCALES = (9.4, 8.5, 7.6)  # supported scales (px per world unit); each has its own symbol set
DEFAULT = (9.4, 740.0, 100.0)
S, OX, OY = DEFAULT       # current scale and screen position of the world origin

_C, _H = 0.866, 0.5


def P(x: float, y: float, z: float = 0.0) -> tuple[float, float]:
    """World (x right-down, y left-down, z up) -> screen pixels."""
    return (OX + (x - y) * _C * S, OY + (x + y) * _H * S - z * S)


def axis_dir(axis: str) -> tuple[float, float]:
    """Unit screen direction of a world axis lying on the floor."""
    return {"x": (_C, _H), "y": (-_C, _H)}[axis]


def set_scene(scale: float, ox: float, oy: float) -> None:
    global S, OX, OY
    S, OX, OY = scale, ox, oy


def reset() -> None:
    set_scene(*DEFAULT)
