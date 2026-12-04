"""Shared isometric SVG drawing parts. All return SVG fragments in screen px."""

import iso
from iso import P, axis_dir
from style import COLOR, STEEL as T

R_MAJ, R_MIN = 1.225, 0.707   # circle on the floor / end face -> ellipse axes (per unit radius)


def f(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def pts(ps) -> str:
    return " ".join(f"{f(a)},{f(b)}" for a, b in ps)


def pathd(ps) -> str:
    return "M" + " L".join(f"{f(a)},{f(b)}" for a, b in ps)


def poly(ps, fill, stroke=None, sw=1.0, extra="") -> str:
    st = f' stroke="{stroke}" stroke-width="{f(sw)}" stroke-linejoin="round"' if stroke else ""
    return f'<polygon points="{pts(ps)}" fill="{fill}"{st}{extra}/>'


def box(x0, y0, x1, y1, z0, z1, top, left, right, edge=None) -> str:
    """Axis-aligned block. Visible faces: top, y=y1 (left-front), x=x1 (right-front)."""
    T_ = [P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)]
    L_ = [P(x0, y1, z1), P(x1, y1, z1), P(x1, y1, z0), P(x0, y1, z0)]
    R_ = [P(x1, y0, z1), P(x1, y1, z1), P(x1, y1, z0), P(x1, y0, z0)]
    s = poly(L_, left) + poly(R_, right) + poly(T_, top)
    if edge:
        s += f'<polyline points="{pts([P(x0, y1, z1), P(x1, y1, z1), P(x1, y0, z1)])}" fill="none" stroke="{edge}" stroke-width="1"/>'
    return s


TONES = {
    "gas": (T["pipe_d"], T["pipe"], T["pipe_h"]),
    "hot": (T["hot_d"], T["hot"], T["hot_h"]),
    "cold": (T["cold_d"], T["cold"], T["cold_h"]),
    "fuel": (T["fuel_d"], T["fuel"], T["fuel_h"]),
    "steel": (T["s3"], T["s2"], T["s1"]),
}


def tube(a, b, width_px, tone, cap="butt") -> str:
    """Straight tube between two screen points, shaded with three strokes."""
    D, M, H = tone
    d = pathd([a, b])
    return (f'<path d="{d}" stroke="{D}" stroke-width="{f(width_px)}" stroke-linecap="{cap}" fill="none"/>'
            f'<path d="{d}" stroke="{M}" stroke-width="{f(width_px * 0.7)}" stroke-linecap="{cap}" fill="none" transform="translate(0,{f(-width_px * 0.07)})"/>'
            f'<path d="{d}" stroke="{H}" stroke-width="{f(max(1.0, width_px * 0.2))}" stroke-linecap="{cap}" fill="none" opacity="0.85" transform="translate(0,{f(-width_px * 0.24)})"/>')


def pipe_strokes(points, width_px: float, kind: str = "gas") -> list[str]:
    """The three shading strokes of a pipe, so a scene can draw each layer for all pipes at once
    and junctions read as one continuous pipe."""
    D, M, H = TONES[kind]
    d = pathd([P(*q) for q in points])
    w = width_px
    return [f'<path d="{d}" fill="none" stroke="{D}" stroke-width="{f(w)}" stroke-linejoin="round" stroke-linecap="round"/>',
            f'<path d="{d}" fill="none" stroke="{M}" stroke-width="{f(w * 0.68)}" stroke-linejoin="round" stroke-linecap="round" transform="translate(0,{f(-w * 0.07)})"/>',
            f'<path d="{d}" fill="none" stroke="{H}" stroke-width="{f(max(1.0, w * 0.18))}" stroke-linejoin="round" stroke-linecap="round" opacity="0.85" transform="translate(0,{f(-w * 0.25)})"/>']


def pipe(points, width_px: float, kind: str = "gas") -> str:
    D, M, H = TONES[kind]
    d = pathd([P(*q) for q in points])
    w = width_px
    return (f'<path d="{d}" fill="none" stroke="{D}" stroke-width="{f(w)}" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<path d="{d}" fill="none" stroke="{M}" stroke-width="{f(w * 0.68)}" stroke-linejoin="round" stroke-linecap="round" transform="translate(0,{f(-w * 0.07)})"/>'
            f'<path d="{d}" fill="none" stroke="{H}" stroke-width="{f(max(1.0, w * 0.18))}" stroke-linejoin="round" stroke-linecap="round" opacity="0.85" transform="translate(0,{f(-w * 0.25)})"/>')


def end_ellipse(cx, cy, r_units, axis, fill, stroke=None, sw=1.0, extra="") -> str:
    """Ellipse of a circle whose normal is the given floor axis ('x' or 'y') or 'z'."""
    if axis == "z":
        st = f' stroke="{stroke}" stroke-width="{f(sw)}"' if stroke else ""
        return f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(R_MAJ * r_units * iso.S)}" ry="{f(R_MIN * r_units * iso.S)}" fill="{fill}"{st}{extra}/>'
    rot = 120 if axis == "x" else 60
    st = f' stroke="{stroke}" stroke-width="{f(sw)}"' if stroke else ""
    return (f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(R_MAJ * r_units * iso.S)}" ry="{f(R_MIN * r_units * iso.S)}" '
            f'transform="rotate({rot} {f(cx)} {f(cy)})" fill="{fill}"{st}{extra}/>')


def vcyl(x, y, z0, h, r, fill_id: str = "g-steel-v", dome: bool = True, seam: str | None = None) -> str:
    X, Yb = P(x, y, z0)
    _, Yt = P(x, y, z0 + h)
    rx, ry = R_MAJ * r * iso.S, R_MIN * r * iso.S
    seam = seam or T["s3"]
    s = (f'<path d="M{f(X - rx)},{f(Yt)} L{f(X - rx)},{f(Yb)} A{f(rx)},{f(ry)} 0 0 0 {f(X + rx)},{f(Yb)} '
         f'L{f(X + rx)},{f(Yt)} Z" fill="url(#{fill_id})"/>')
    if dome:
        s += f'<path d="M{f(X - rx)},{f(Yt)} A{f(rx)},{f(rx * 0.55)} 0 0 1 {f(X + rx)},{f(Yt)} Z" fill="url(#{fill_id})"/>'
        s += f'<path d="M{f(X - rx)},{f(Yt)} A{f(rx)},{f(ry)} 0 0 0 {f(X + rx)},{f(Yt)}" fill="none" stroke="{seam}" stroke-width="1"/>'
    else:
        s += end_ellipse(X, Yt, r, "z", f"url(#{fill_id})", seam, 1)
    return s


def hcyl(a: float, b: float, fixed: float, z: float, r: float, axis: str, fill_id: str = "steel") -> str:
    """Horizontal cylinder along `axis` from a to b; `fixed` is the other floor coordinate.
    fill_id: 'steel' or a state name (open/closed/...) for state-coloured bodies."""
    from style import COLOR as C, mix
    if fill_id == "steel":
        tone = TONES["steel"]
    else:
        c = C[fill_id]
        tone = (mix(c, "#000000", 0.4), c, mix(c, "#ffffff", 0.5))
    A = P(a, fixed, z) if axis == "x" else P(fixed, a, z)
    B = P(b, fixed, z) if axis == "x" else P(fixed, b, z)
    w = 2 * R_MAJ * r * iso.S
    s = end_ellipse(A[0], A[1], r, axis, tone[0])
    s += tube(A, B, w, tone)
    cap = tone[1] if fill_id == "steel" else f"url(#g-state-{fill_id})"
    s += end_ellipse(B[0], B[1], r, axis, cap, tone[0], 1)
    return s


def flange(x, y, z, axis, r=0.75) -> str:
    X, Y = P(x, y, z)
    return end_ellipse(X, Y, r, axis, T["s2"], T["s3"], 1)


def shadow(x, y, r, z=0.8) -> str:
    X, Y = P(x, y, z)
    return f'<ellipse cx="{f(X + 4)}" cy="{f(Y + 2)}" rx="{f(R_MAJ * r * iso.S * 1.25)}" ry="{f(R_MIN * r * iso.S * 1.25)}" fill="rgba(0,0,0,0.35)"/>'


def badge(cx: float, cy: float) -> str:
    """Fault badge: purple disc with a white '!' drawn as shapes (no text); size follows the scale."""
    k = iso.S / iso.DEFAULT[0]
    return (f'<g data-part="badge"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(6.5 * k)}" fill="{COLOR["fault"]}" stroke="#ffffff" stroke-width="{f(1.3 * k)}"/>'
            f'<rect x="{f(cx - 1.1 * k)}" y="{f(cy - 4 * k)}" width="{f(2.2 * k)}" height="{f(5 * k)}" rx="{f(k)}" fill="#ffffff"/>'
            f'<circle cx="{f(cx)}" cy="{f(cy + 2.9 * k)}" r="{f(1.15 * k)}" fill="#ffffff"/></g>')
