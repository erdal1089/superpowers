"""Isometric projection shared by the background and every symbol."""

W, H = 1740, 900          # mimic area in Reliance (px)
S = 9.4                   # pixels per world unit
OX, OY = 740.0, 130.0     # screen position of world origin

_C, _H = 0.866, 0.5


def P(x: float, y: float, z: float = 0.0) -> tuple[float, float]:
    """World (x right-down, y left-down, z up) -> screen pixels."""
    return (OX + (x - y) * _C * S, OY + (x + y) * _H * S - z * S)


def axis_dir(axis: str) -> tuple[float, float]:
    """Unit screen direction of a world axis lying on the floor."""
    return {"x": (_C, _H), "y": (-_C, _H)}[axis]
