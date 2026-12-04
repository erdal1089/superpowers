"""Gray equipment baked into the background (no state, no text)."""

import iso
from iso import P
from prims import (R_MAJ, R_MIN, box, end_ellipse, f, flange, hcyl, pathd, poly, shadow, tube, vcyl, TONES)
from style import COLOR, ROSEMOUNT, STEEL as T

PIPE_Z = 3.0


def skid(x0, y0, x1, y1) -> str:
    s = box(x0, y0, x1, y1, 0, 0.8, T["skid_top"], T["skid_l"], T["skid_r"], T["skid_edge"])
    xx = x0 + 6
    while xx < x1 - 1:
        a, b = P(xx, y0, 0.8), P(xx, y1, 0.8)
        s += f'<line x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}" stroke="{T["beam"]}" stroke-width="1" opacity="0.45"/>'
        xx += 6
    return s


def filter_(x, y) -> str:
    """Vertical cartridge filter with quick-opening top closure."""
    s = shadow(x, y, 1.9)
    for dx, dy in ((-1.1, -1.1), (1.1, -1.1), (-1.1, 1.1), (1.1, 1.1)):
        s += box(x + dx - 0.15, y + dy - 0.15, x + dx + 0.15, y + dy + 0.15, 0.8, 1.6, T["s2"], T["s3"], T["s0"])
    s += vcyl(x, y, 1.5, 6.4, 1.8, dome=False)
    X, Yt = P(x, y, 7.9)
    s += end_ellipse(X, Yt, 2.05, "z", T["s2"], T["s3"], 1)
    _, Yt2 = P(x, y, 8.3)
    s += f'<rect x="{f(X - R_MAJ * 2.05 * iso.S)}" y="{f(Yt2)}" width="{f(2 * R_MAJ * 2.05 * iso.S)}" height="{f(Yt - Yt2)}" fill="url(#g-steel-v)"/>'
    s += end_ellipse(X, Yt2, 2.05, "z", T["s1"], T["s3"], 1)
    s += end_ellipse(X, Yt2, 0.6, "z", T["s2"], T["s3"], 1)
    hx, hy = P(x + 2.05, y, 8.1)
    s += f'<rect x="{f(hx - 2)}" y="{f(hy - 4)}" width="5" height="7" rx="1.5" fill="{T["s2"]}" stroke="{T["s3"]}" stroke-width="1"/>'
    _, yb = P(x, y, 1.5)
    s += f'<line x1="{f(X)}" y1="{f(yb)}" x2="{f(X)}" y2="{f(yb + 7)}" stroke="{T["s3"]}" stroke-width="2.5"/>'
    return s


def _head(x, y, z, state=None) -> str:
    """Transmitter electronics head: round housing, threaded front cover with dark glass,
    side cable entry. Bottom of head at height z."""
    X, Y = P(x, y, z + 0.55)
    r = 0.62
    rx = R_MAJ * r * iso.S
    s = ""
    # cable entry (side, along y)
    a, b = P(x, y - 0.55, z + 0.6), P(x, y - 1.15, z + 0.6)
    s += tube(a, b, 5, TONES["steel"])
    s += end_ellipse(b[0], b[1], 0.26, "y", T["s1"], T["s3"], 0.8)
    # housing body (vertical drum)
    fill = f"g-state-{state}-v" if state else "g-rosemount"
    cover = COLOR[state] if state else ROSEMOUNT
    s += vcyl(x, y, z, 1.1, r, fill_id=fill, dome=False)
    # front cover facing +x
    cx, cy = P(x + r * 0.9, y, z + 0.55)
    s += end_ellipse(cx, cy, 0.55, "x", cover, T["s3"], 1.2)
    s += end_ellipse(cx + 0.6, cy + 0.35, 0.4, "x", T["lcd"], "#5c6670", 0.8)
    s += f'<path d="{pathd([(cx - 1.6, cy - 1.8), (cx + 0.4, cy - 0.6)])}" stroke="#ffffff" stroke-opacity="0.18" stroke-width="1.2"/>'
    return s


def _neck(x, y, z0, z1, r=0.28) -> str:
    return vcyl(x, y, z0, z1 - z0, r, dome=False)


def _hexnut(x, y, z, r=0.42, h=0.35) -> str:
    X, Yb = P(x, y, z)
    _, Yt = P(x, y, z + h)
    rx, ry = R_MAJ * r * iso.S, R_MIN * r * iso.S
    top = [(X - rx, Yt), (X - rx / 2, Yt - ry), (X + rx / 2, Yt - ry), (X + rx, Yt), (X + rx / 2, Yt + ry), (X - rx / 2, Yt + ry)]
    s = poly([(X - rx, Yt), (X - rx / 2, Yt + ry), (X - rx / 2, Yb + ry), (X - rx, Yb)], T["s3"])
    s += poly([(X - rx / 2, Yt + ry), (X + rx / 2, Yt + ry), (X + rx / 2, Yb + ry), (X - rx / 2, Yb + ry)], T["s2"])
    s += poly([(X + rx / 2, Yt + ry), (X + rx, Yt), (X + rx, Yb), (X + rx / 2, Yb + ry)], T["s0"])
    s += poly(top, T["s1"], T["s3"], 0.6)
    return s


def pt(x, y, z, state=None) -> str:
    """Pressure transmitter on a pipe whose centreline is at height z."""
    zt = z + 0.5
    return (_neck(x, y, zt - 0.2, zt + 0.25, 0.18) + _hexnut(x, y, zt + 0.25)
            + _neck(x, y, zt + 0.6, zt + 1.3, 0.34) + _head(x, y, zt + 1.3, state))


def tt(x, y, z, state=None) -> str:
    """Temperature transmitter on a thermowell (longer stem than PT)."""
    zt = z + 0.5
    return (_neck(x, y, zt - 0.2, zt + 0.35, 0.22) + _hexnut(x, y, zt + 0.35, 0.36, 0.3)
            + _neck(x, y, zt + 0.65, zt + 2.0, 0.14) + _neck(x, y, zt + 2.0, zt + 2.3, 0.3)
            + _head(x, y, zt + 2.3, state))


def pdt(x, y, z) -> str:
    """Differential pressure transmitter on a manifold block with two impulse ports."""
    zt = z + 0.5
    s = ""
    for dx in (-0.8, 0.8):
        s += f'<g data-part="port">{_neck(x + dx, y, zt - 0.2, zt + 0.9, 0.14)}</g>'
    s += box(x - 1.0, y - 0.45, x + 1.0, y + 0.45, zt + 0.9, zt + 1.4, T["s1"], T["s3"], T["s2"])
    s += _neck(x, y, zt + 1.4, zt + 1.8, 0.3) + _head(x, y, zt + 1.8)
    return s


def exchanger(x, y) -> str:
    """Vertical shell heat exchanger with hot-water nozzles on the -y side."""
    s = shadow(x, y, 1.9)
    s += box(x - 1.3, y - 1.3, x + 1.3, y + 1.3, 0.8, 1.4, T["s3"], T["s3"], T["s0"])
    s += vcyl(x, y, 1.4, 7.6, 1.7)
    for zz in (2.2, 8.0):
        X, Yy = P(x, y, zz)
        rx, ry = R_MAJ * 1.7 * iso.S, R_MIN * 1.7 * iso.S
        s += f'<path d="M{f(X - rx)},{f(Yy)} A{f(rx)},{f(ry)} 0 0 0 {f(X + rx)},{f(Yy)}" fill="none" stroke="{T["s3"]}" stroke-width="1.4"/>'
    return s


def fan(x, y, axis="x") -> str:
    """Burner combustion-air blower: volute + motor."""
    s = shadow(x, y, 1.0)
    s += box(x - 0.9, y - 0.9, x + 0.9, y + 0.9, 0.8, 1.2, T["s3"], T["s3"], T["s0"])
    C = P(x, y, 2.3)
    s += end_ellipse(C[0], C[1], 1.1, axis, "url(#g-steel-h)", T["s3"], 1)
    s += end_ellipse(C[0], C[1], 0.45, axis, T["s3"])
    if axis == "x":
        s += hcyl(x - 1.8, x - 0.3, y, 2.3, 0.55, "x")
    else:
        s += hcyl(y - 1.8, y - 0.3, x, 2.3, 0.55, "y")
    return s


def fuel_meter(x, y, axis="x") -> str:
    """Small inline gas meter body with counter head."""
    if axis == "x":
        s = hcyl(x - 1.0, x + 1.0, y, PIPE_Z, 0.7, "x")
        s += flange(x - 1.0, y, PIPE_Z, "x", 0.85) + flange(x + 1.0, y, PIPE_Z, "x", 0.85)
    else:
        s = hcyl(y - 1.0, y + 1.0, x, PIPE_Z, 0.7, "y")
        s += flange(x, y - 1.0, PIPE_Z, "y", 0.85) + flange(x, y + 1.0, PIPE_Z, "y", 0.85)
    s += box(x - 0.6, y - 0.6, x + 0.6, y + 0.6, PIPE_Z + 0.6, PIPE_Z + 1.6, T["s1"], T["s3"], T["s2"])
    face = [P(x + 0.6, y - 0.4, PIPE_Z + 1.4), P(x + 0.6, y + 0.4, PIPE_Z + 1.4), P(x + 0.6, y + 0.4, PIPE_Z + 0.8), P(x + 0.6, y - 0.4, PIPE_Z + 0.8)]
    s += poly(face, T["lcd"])
    return s


def support(x, y, z) -> str:
    """Concrete pipe support on the ground for runs outside the shelter."""
    s = box(x - 0.9, y - 0.9, x + 0.9, y + 0.9, 0, 0.25, "#3a3f45", "#24282d", "#2e3338")
    s += box(x - 0.45, y - 0.45, x + 0.45, y + 0.45, 0.25, z - 0.45, "#6b7178", "#41464c", "#555b61")
    return s
