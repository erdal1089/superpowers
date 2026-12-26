"""Stateful isometric symbols. draw() returns SVG in LOCAL px coordinates:
(0, 0) is the screen position of the instance anchor (pipe centreline / floor centre)."""

import math

import iso
from iso import P
from prims import (R_MAJ, R_MIN, badge, box, end_ellipse, f, flange, hcyl, poly, shadow, tube, vcyl, TONES)
import statics
from style import COLOR, STATES, STEEL as T, mix

SYMBOLS = {
    "valve_actuated": STATES,
    "valve_manual": STATES,
    "regulator": STATES,
    "slam_shut": ("open", "closed", "unknown"),
    "psv": ("open", "closed", "unknown"),
    "pressure_switch": ("open", "closed", "unknown"),
    "heater": ("open", "running_1", "running_2", "running_3", "closed", "fault", "unknown"),   # running_n: animation frames
    "pump": ("open", "running_1", "running_2", "running_3", "closed", "fault", "unknown"),     # running_n: animation frames
    "turbine_meter": ("open", "fault", "unknown"),
    "usm": ("open", "fault", "unknown"),
    "fuel_meter": ("open", "fault", "unknown"),
    "pressure_tx": STATES,
    "temperature_tx": STATES,
    "flow_control_valve": STATES,
    "three_way_valve": STATES,
    "rotary_meter": ("open", "fault", "unknown"),
    "proportional_valve": STATES,
    "orifice_meter": ("open", "fault", "unknown"),
    "regulator_monitor": STATES,
}

# (left, top, width, height) in local px per scale; covers every state and the fault badge.
# Measured in Chromium by measure_boxes.py (re-run it after changing a drawing).
import json as _json
from pathlib import Path as _Path

_BOX = {tuple(k.rsplit("|", 2)[:2]) + (float(k.rsplit("|", 1)[1]),): tuple(v)
        for k, v in _json.loads((_Path(__file__).with_name("boxes.json")).read_text()).items()}


def W(u, v, z, axis):
    """Along-axis u, cross-axis v -> world (x, y, z)."""
    return (u, v, z) if axis == "x" else (v, u, z)


def _fill(state):
    return f"g-state-{state}" if state else "g-steel-h"


def _tone(state):
    if not state:
        return TONES["steel"]
    c = COLOR[state]
    return (mix(c, "#000000", 0.4), c, mix(c, "#ffffff", 0.5))


def _body_cyl(state, a, b, r, axis, z=0.0):
    return hcyl(a, b, 0.0, z, r, axis, state or "steel")


def _ball(state, r_units, z=0.0, axis="x"):
    X, Y = P(*W(0, 0, z, axis))
    return f'<circle cx="{f(X)}" cy="{f(Y)}" r="{f(r_units * iso.S * 1.15)}" fill="url(#{_fill(state)})" stroke="{T["edge"]}" stroke-width="1"/>'


def _flanges(axis, u=1.0, r=0.72):
    return flange(*W(-u, 0, 0, axis), axis, r) + flange(*W(u, 0, 0, axis), axis, r)


def _stubs(axis, u=1.25):
    a, b = P(*W(-u, 0, 0, axis)), P(*W(u, 0, 0, axis))
    return tube(a, b, 9, TONES["gas"])


# ---------------- symbol drawings (world origin = anchor) ----------------

def _valve_body(state, axis):
    s = _stubs(axis) + _flanges(axis)
    s += _body_cyl(state, -0.75, 0.75, 0.48, axis)
    s += _ball(state, 0.68, 0.05, axis)
    return s


def _valve_manual(state, axis):
    s = _valve_body(state, axis)
    s += vcyl(0, 0, 0.6, 0.55, 0.14, dome=False)
    if state is None:
        # neutral background copy has no lever, so every state's lever covers it
        return s
    ang = {"open": 0.0, "transit": 0.5, "closed": 1.0}.get(state, 0.0)
    # lever: along axis when open, across when closed
    du, dv = 1.6 * (1 - ang), 1.6 * ang
    a = P(*W(0, 0, 1.2, axis))
    b = P(*W(du, dv, 1.2, axis))
    s += f'<path d="M{f(a[0])},{f(a[1])} L{f(b[0])},{f(b[1])}" stroke="{T["s3"]}" stroke-width="4" stroke-linecap="round"/>'
    s += f'<path d="M{f(a[0])},{f(a[1])} L{f(b[0])},{f(b[1])}" stroke="{T["s2"]}" stroke-width="2" stroke-linecap="round" transform="translate(0,-1)"/>'
    return s


def _valve_actuated(state, axis):
    s = _valve_body(state, axis)
    s += vcyl(0, 0, 0.6, 0.6, 0.22, dome=False)
    # rack-and-pinion actuator housing, lying across the pipe, in state colour
    c = COLOR[state] if state else None
    top = mix(c, "#ffffff", 0.35) if c else T["s1"]
    left = mix(c, "#000000", 0.3) if c else T["s3"]
    right = c if c else T["s2"]
    x0, y0, _ = W(-0.55, -1.15, 0, axis)
    x1, y1, _ = W(0.55, 1.15, 0, axis)
    s += box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), 1.2, 2.1, top, left, right, T["edge"])
    # position indicator dome
    X, Y = P(0, 0, 2.1)
    s += f'<ellipse cx="{f(X)}" cy="{f(Y)}" rx="{f(0.42 * R_MAJ * iso.S)}" ry="{f(0.42 * R_MIN * iso.S)}" fill="{T["s3"]}"/>'
    s += f'<path d="M{f(X - 0.42 * R_MAJ * iso.S)},{f(Y)} A{f(0.42 * R_MAJ * iso.S)},{f(0.3 * iso.S)} 0 0 1 {f(X + 0.42 * R_MAJ * iso.S)},{f(Y)} Z" fill="{T["s1"]}"/>'
    return s


def _regulator(state, axis):
    s = _stubs(axis, 1.35) + _flanges(axis, 1.1)
    s += _body_cyl(state, -0.85, 0.85, 0.5, axis)
    s += _ball(state, 0.8, 0.1, axis)
    s += vcyl(0, 0, 0.8, 0.7, 0.2, dome=False)
    # diaphragm case (blue, fixed)
    X, Y1 = P(0, 0, 1.5)
    _, Y2 = P(0, 0, 1.95)
    rx, ry = 1.25 * R_MAJ * iso.S, 1.25 * R_MIN * iso.S
    s += f'<path d="M{f(X - rx)},{f(Y2)} L{f(X - rx)},{f(Y1)} A{f(rx)},{f(ry)} 0 0 0 {f(X + rx)},{f(Y1)} L{f(X + rx)},{f(Y2)} Z" fill="url(#g-act)"/>'
    s += end_ellipse(X, Y2, 1.25, "z", "url(#g-act)", "#253888", 1)
    s += f'<path d="M{f(X - rx * 0.8)},{f(Y2)} A{f(rx * 0.8)},{f(rx * 0.4)} 0 0 1 {f(X + rx * 0.8)},{f(Y2)} Z" fill="url(#g-act)" stroke="#253888" stroke-width="0.8"/>'
    # pilot on the side with sensing line
    px, py, _ = W(0.9, -1.0, 0, axis)
    s += box(px - 0.3, py - 0.3, px + 0.3, py + 0.3, 1.0, 1.8, "#7f95ec", "#2a409e", "#3b5bdb")
    a, b = P(px, py, 1.4), P(*W(1.2, 0, 0.3, axis))
    s += f'<path d="M{f(a[0])},{f(a[1])} L{f(b[0])},{f(b[1])}" stroke="{T["s1"]}" stroke-width="1.4" fill="none"/>'
    return s


def _slam_shut(state, axis):
    s = _stubs(axis, 1.25) + _flanges(axis, 1.0)
    s += _body_cyl(state, -0.8, 0.8, 0.5, axis)
    s += _ball(state, 0.72, 0.05, axis)
    s += vcyl(0, 0, 0.7, 0.5, 0.18, dome=False)
    s += box(-0.55, -0.55, 0.55, 0.55, 1.2, 2.2, "#7f95ec", "#2a409e", "#3b5bdb", "#253888")
    a, b = P(*W(0.55, 0, 2.0, axis)), P(*W(1.3, 0, 2.5, axis))
    s += f'<path d="M{f(a[0])},{f(a[1])} L{f(b[0])},{f(b[1])}" stroke="{T["s2"]}" stroke-width="3" stroke-linecap="round"/>'
    return s


def _psv(state, axis):
    """Spring safety valve standing on the pipe, outlet stub across the pipe."""
    s = vcyl(0, 0, 0.35, 0.5, 0.3, dome=False)
    s += end_ellipse(*P(0, 0, 0.85), 0.5, "z", T["s2"], T["s3"], 1)
    # outlet stub
    a, b = P(*W(0, 0.2, 1.3, axis)), P(*W(0, 1.5, 1.3, axis))
    s += tube(a, b, 8, TONES["gas"])
    s += end_ellipse(b[0], b[1], 0.45, "y" if axis == "x" else "x", T["s2"], T["s3"], 1)
    # body in state colour
    s += vcyl(0, 0, 0.85, 0.95, 0.5, fill_id=f"g-state-{state}-v" if state else "g-steel-v", dome=False)
    # spring bonnet + cap
    s += vcyl(0, 0, 1.8, 1.1, 0.3, dome=False)
    s += vcyl(0, 0, 2.9, 0.3, 0.2, dome=True)
    return s


def _pressure_switch(state, axis):
    s = vcyl(0, 0, 0.35, 0.8, 0.14, dome=False)
    s += box(-0.5, -0.5, 0.5, 0.5, 1.15, 2.05, T["s1"], T["s3"], T["s2"], T["edge"])
    a, b = P(*W(0, 0.5, 1.5, axis)), P(*W(0, 1.05, 1.5, axis))
    s += tube(a, b, 4.5, TONES["steel"])
    # signal lamp dome on top, state colour
    X, Y = P(0, 0, 2.05)
    rx = 0.4 * R_MAJ * iso.S
    s += f'<ellipse cx="{f(X)}" cy="{f(Y)}" rx="{f(rx)}" ry="{f(0.4 * R_MIN * iso.S)}" fill="{T["s3"]}"/>'
    s += f'<path d="M{f(X - rx)},{f(Y)} A{f(rx)},{f(rx * 1.05)} 0 0 1 {f(X + rx)},{f(Y)} Z" fill="url(#{_fill(state) if state else "g-steel-h"})" stroke="{T["edge"]}" stroke-width="0.8"/>'
    return s


# boiler geometry (world units, local u along the boiler); layout.py connects pipes to these
HEATER_Z, HEATER_R, HEATER_HALF, HEATER_BURNER = 2.1, 1.4, 2.8, 3.8


def _heater(state, axis):
    """Fire-tube boiler on saddles: coloured shell, steel burner box at +u, stack at -u.
    running_1..3: animation frames of a firing boiler (open shell + lit flame window + rising heat waves)."""
    frame = int(state.rsplit("_", 1)[1]) if state and state.startswith("running") else 0
    state = "open" if frame else state
    z, r, hl, bu = HEATER_Z, HEATER_R, HEATER_HALF, HEATER_BURNER
    s = shadow(0, 0, 1.7, 0)
    for u in (-hl + 0.8, hl - 0.8):
        x0, y0, _ = W(u - 0.32, -1.05, 0, axis)
        x1, y1, _ = W(u + 0.32, 1.05, 0, axis)
        s += box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), 0, z - r * 0.6, T["s2"], T["s3"], T["s0"])
    s += _body_cyl(state, -hl, hl, r, axis, z)
    # burner housing at +u end (steel) with flame window
    x0, y0, _ = W(hl, -0.85, 0, axis)
    x1, y1, _ = W(bu, 0.85, 0, axis)
    s += box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), 1.0, 3.0, T["s1"], T["s3"], T["s2"], T["edge"])
    wx, wy = P(*W(bu, 0, 2.0, axis)) if axis == "x" else P(*W(bu, 0.85, 2.0, axis))
    s += f'<circle cx="{f(wx)}" cy="{f(wy)}" r="2.6" fill="{T["lcd"]}" stroke="{T["s3"]}" stroke-width="1"/>'
    if frame:
        s += _flame(wx, wy, frame)
    # stack
    s += vcyl(*W(-hl + 0.8, 0, 0, axis)[:2], z + r - 0.2, 2.5, 0.34, dome=False)
    # combustion-air fan beside the burner (always steel; part of this sprite so nothing hides it)
    fx, fy, _ = W(bu - 0.6, 1.8, 0, axis)
    s += statics.fan(fx, fy, "y" if axis == "x" else "x")
    if frame:
        s += _heat_waves(axis, frame)
    return s


def _flame(cx, cy, frame):
    """Lit burner window: soft glow, orange window, flickering flame tongue (height per frame)."""
    k = iso.S / iso.DEFAULT[0]
    h = (4.2, 5.2, 3.6)[frame - 1] * k
    return (f'<g data-part="flame"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(6 * k)}" fill="url(#g-flame-glow)"/>'
            f'<circle cx="{f(cx)}" cy="{f(cy)}" r="2.6" fill="url(#g-flame)" stroke="#5c3d0a" stroke-width="1"/>'
            f'<path d="M{f(cx - 1.3 * k)},{f(cy + 1.6 * k)} Q{f(cx - 1.6 * k)},{f(cy - 0.4 * k)} {f(cx)},{f(cy + 1.6 * k - h)} '
            f'Q{f(cx + 1.6 * k)},{f(cy - 0.4 * k)} {f(cx + 1.3 * k)},{f(cy + 1.6 * k)} Z" fill="#fff9db" opacity="0.9"/></g>')


def _heat_waves(axis, frame):
    """Three wavy heat lines rising from the shell top; they climb a little each frame.
    They stay below the stack top, so the sprite box does not grow."""
    k = iso.S / iso.DEFAULT[0]
    s = '<g data-part="heat">'
    for u in (-0.9, 0.3, 1.5):
        x, y = P(*W(u, 0, HEATER_Z + HEATER_R + 0.35, axis))
        y -= (frame - 1) * 2.0 * k
        d = f"M{f(x)},{f(y)} " + " ".join(f"q{f((2.2 if (i + frame) % 2 else -2.2) * k)},{f(-3 * k)} 0,{f(-6 * k)}" for i in range(2))
        s += f'<path d="{d}" fill="none" stroke="#ff922b" stroke-width="{f(1.6 * k)}" stroke-linecap="round" opacity="0.9"/>'
    return s + "</g>"


def _pump(state, axis):
    """End-suction circulation pump on a base frame: coloured volute, axial suction on +u,
    discharge nozzle on top (offset -0.55 across), steel bearing frame and horizontal motor on -u.
    running_1..3: animation frames of a running pump (impeller vanes on the volute face turn 30 deg per frame)."""
    frame = int(state.rsplit("_", 1)[1]) if state and state.startswith("running") else 0
    state = "open" if frame else state
    s = shadow(*W(-1.0, 0, 0, axis)[:2], 1.3, -1.1)
    x0, y0, _ = W(-3.1, -0.85, 0, axis)
    x1, y1, _ = W(0.9, 0.85, 0, axis)
    s += box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), -1.1, -0.75, T["s2"], T["s3"], T["s0"], T["edge"])
    for u0, u1 in ((-2.6, -1.4), (-0.5, 0.5)):
        x0, y0, _ = W(u0, -0.45, 0, axis)
        x1, y1, _ = W(u1, 0.45, 0, axis)
        s += box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), -0.75, -0.45, T["s3"], T["s3"], T["s0"])
    # motor with fan cowl
    s += hcyl(-3.0, -1.15, 0.0, 0.05, 0.62, axis, "steel")
    X, Y = P(*W(-3.0, 0, 0.05, axis))
    s += end_ellipse(X, Y, 0.5, axis, T["s3"])
    # bearing frame / coupling
    s += hcyl(-1.15, -0.45, 0.0, 0.0, 0.32, axis, "steel")
    # volute (state colour)
    s += hcyl(-0.45, 0.35, 0.0, 0.0, 0.92, axis, state or "steel")
    # discharge nozzle on top, slightly off-centre like a real volute
    dx, dy, _ = W(0, -0.55, 0, axis)
    s += vcyl(dx, dy, 0.35, 1.05, 0.28, fill_id=f"g-state-{state}-v" if state else "g-steel-v", dome=False)
    s += end_ellipse(*P(dx, dy, 1.4), 0.42, "z", T["s2"], T["s3"], 1)
    if frame:
        s += _impeller(axis, frame)
    # axial suction nozzle + flange (drawn after the vanes so they turn behind it)
    s += hcyl(0.35, 1.2, 0.0, 0.0, 0.3, axis, "steel")
    s += flange(*W(1.2, 0, 0, axis), axis, 0.45)
    return s


def _impeller(axis, frame):
    """Four curved light vanes on the volute's +u face; 4-fold symmetry, so 3 x 30 deg loops seamlessly."""
    k = iso.S / iso.DEFAULT[0]
    s = '<g data-part="impeller">'
    for n in range(4):
        a = math.radians((frame - 1) * 30 + n * 90)
        p = [P(*W(0.37, (0.35 + t * 0.5) * math.cos(a + t * 0.9), (0.35 + t * 0.5) * math.sin(a + t * 0.9), axis)) for t in (0, 0.5, 1)]
        s += (f'<path d="M{f(p[0][0])},{f(p[0][1])} Q{f(p[1][0])},{f(p[1][1])} {f(p[2][0])},{f(p[2][1])}" fill="none" '
              f'stroke="#d3f9d8" stroke-width="{f(1.6 * k)}" stroke-linecap="round"/>')
    return s + "</g>"


def _fuel_meter(state, axis):
    """Small inline fuel-gas meter: coloured body, steel counter head with dark display."""
    s = _stubs(axis, 1.5) + _flanges(axis, 1.1, 0.7)
    s += _body_cyl(state, -1.0, 1.0, 0.62, axis)
    s += _index_head(0.75, axis)
    return s


def _index_head(z0, axis):
    s = vcyl(0, 0, 0.6, z0 - 0.6, 0.22, dome=False)
    s += box(-0.55, -0.55, 0.55, 0.55, z0, z0 + 1.0, T["s1"], T["s3"], T["s2"], T["edge"])
    face = [P(0.55, -0.4, z0 + 0.85), P(0.55, 0.4, z0 + 0.85), P(0.55, 0.4, z0 + 0.2), P(0.55, -0.4, z0 + 0.2)]
    s += poly(face, T["lcd"])
    return s


def _surf(axis, r, u, deg):
    """Point on a horizontal cylinder's surface; deg = angle from the viewer-facing side (+v) towards the top."""
    import math
    a = math.radians(deg)
    return P(*W(u, r * math.cos(a), r * math.sin(a), axis))


def _face(axis, r, u0, u1, d0, d1):
    """Patch on the cylinder surface between angles d0..d1 (degrees) — faces the viewer for 10..80."""
    return [_surf(axis, r, u0, d1), _surf(axis, r, u1, d1), _surf(axis, r, u1, d0), _surf(axis, r, u0, d0)]


def _seg(axis, r, u0, d0, u1, d1, colour="#eef3f6", width=1.1):
    a, b = _surf(axis, r, u0, d0), _surf(axis, r, u1, d1)
    return f'<line x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}" stroke="{colour}" stroke-width="{width}" stroke-linecap="round"/>'


def _counter_head(z0, axis):
    """Mechanical counter / display head: steel neck, box with a white face and a dark digit strip."""
    s = vcyl(0, 0, 0.6, z0 - 0.6, 0.2, dome=False)
    s += box(-0.62, -0.5, 0.62, 0.5, z0, z0 + 0.95, T["s1"], T["s3"], T["s2"], T["edge"])
    face = [P(0.62, -0.38, z0 + 0.82), P(0.62, 0.38, z0 + 0.82), P(0.62, 0.38, z0 + 0.13), P(0.62, -0.38, z0 + 0.13)]
    s += poly(face, "#f4f6f8", T["s3"], 0.6)
    strip = [P(0.62, -0.3, z0 + 0.62), P(0.62, 0.3, z0 + 0.62), P(0.62, 0.3, z0 + 0.36), P(0.62, -0.3, z0 + 0.36)]
    s += poly(strip, T["lcd"])
    return s


def _band(axis, u, r, colour, width=2.2):
    """Thin band wrapped round the visible half of a horizontal body."""
    pts = [_surf(axis, r * 1.03, u, d) for d in range(-90, 181, 15)]
    return f'<polyline points="{" ".join(f"{f(x)},{f(y)}" for x, y in pts)}" fill="none" stroke="{colour}" stroke-width="{width}"/>'


def _flow_arrow(axis, r):
    """White flow arrow on the viewer-facing side of a horizontal body."""
    a, b = _surf(axis, r * 1.01, -0.45, 35), _surf(axis, r * 1.01, 0.25, 35)
    tip = [_surf(axis, r * 1.01, 0.55, 35), _surf(axis, r * 1.01, 0.22, 60), _surf(axis, r * 1.01, 0.22, 10)]
    return (f'<line x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round" opacity="0.92"/>'
            + poly(tip, "#ffffff", extra=' opacity="0.92"'))


def _turbine_meter(state, axis):
    """Turbine meter: clean coloured body with two housing bands and a flow arrow, counter head on top."""
    r = 0.72
    c = COLOR[state] if state else T["s2"]
    s = _stubs(axis, 1.7) + _flanges(axis, 1.35, 0.85)
    s += _body_cyl(state, -1.25, 1.25, r, axis)
    for u in (-0.85, 0.85):
        s += _band(axis, u, r, mix(c, "#000000", 0.35))
    s += _flow_arrow(axis, r)
    s += _counter_head(1.0, axis)
    return s


def _usm(state, axis):
    """Ultrasonic meter: coloured body with crossing acoustic paths, transducer bosses, display head."""
    r = 0.72
    s = _stubs(axis, 2.2) + _flanges(axis, 1.85, 0.85)
    s += _body_cyl(state, -1.75, 1.75, r, axis)
    for d0, d1 in ((10, 80), (80, 10)):                 # crossing acoustic paths
        s += _seg(axis, r, -1.1, d0, 1.1, d1, "#f2f6f8", 1.4)
    for u, d in ((-1.1, 10), (1.1, 80), (-1.1, 80), (1.1, 10)):   # transducer ports
        X, Y = _surf(axis, r, u, d)
        s += f'<circle cx="{f(X)}" cy="{f(Y)}" r="2.1" fill="{T["s1"]}" stroke="{T["s3"]}" stroke-width="0.7"/>'
    for u in (-1.1, 1.1):                               # transducer housings on top
        x_, y_, _ = W(u, 0, 0, axis)
        s += vcyl(x_, y_, 0.55, 0.35, 0.16, dome=False)
    s += _counter_head(1.05, axis)
    return s


def _handwheel(cx, cy, cz, r):
    """Hand-wheel in the plane facing +y (rim, three spokes, hub)."""
    pt = lambda a, rr: P(cx + rr * math.cos(a), cy, cz + rr * math.sin(a))
    rim = " ".join(f"{f(x)},{f(y)}" for x, y in (pt(math.radians(a), r) for a in range(0, 361, 10)))
    hx, hy = pt(0, 0)
    out = (f'<polyline points="{rim}" fill="none" stroke="#212529" stroke-width="2.6"/>'
           f'<polyline points="{rim}" fill="none" stroke="#868e96" stroke-width="1.2"/>')
    for a in (90, 210, 330):
        x, y = pt(math.radians(a), r)
        out += f'<line x1="{f(hx)}" y1="{f(hy)}" x2="{f(x)}" y2="{f(y)}" stroke="#495057" stroke-width="1.2"/>'
    return out + f'<circle cx="{f(hx)}" cy="{f(hy)}" r="1.6" fill="#343a40"/>'


def _electric_control_valve(state, axis):
    """Globe control valve with an electric actuator: coloured body and bonnet, steel yoke, grey motor housing
    with a status window, hand-wheel on a shaft out of the left-front face (same side for both pipe axes)."""
    s = _stubs(axis, 1.25) + _flanges(axis, 1.0)
    s += _body_cyl(state, -0.7, 0.7, 0.5, axis) + _ball(state, 0.74, 0.05, axis)
    s += vcyl(0, 0, 0.7, 0.35, 0.3, fill_id=f"g-state-{state}-v" if state else "g-steel-v", dome=False)
    for v in (-0.3, 0.3):                         # yoke pillars
        x_, y_, _ = W(0, v, 0, axis)
        s += vcyl(x_, y_, 1.05, 0.5, 0.07, dome=False)
    s += box(-0.62, -0.62, 0.62, 0.62, 1.55, 2.7, "#aeb6bd", "#5c6670", "#7d868e", T["edge"])   # motor housing
    s += box(-0.5, -0.5, 0.5, 0.5, 2.7, 2.9, "#c9d0d6", "#6c757d", "#8a939b")
    s += f'<g data-part="handwheel">{tube(P(0, 0.62, 2.1), P(0, 1.0, 2.1), 3, TONES["steel"])}{_handwheel(0, 1.0, 2.1, 0.5)}</g>'
    wx, wy = P(*W(0.62, 0, 2.15, axis)) if axis == "x" else P(*W(0, 0.62, 2.15, axis))
    s += (f'<rect x="{f(wx - 1)}" y="{f(wy - 3)}" width="6.5" height="5.5" rx="1" fill="{T["lcd"]}" stroke="#2b3138" stroke-width="0.6"/>'
          f'<rect x="{f(wx)}" y="{f(wy - 1.6)}" width="4.2" height="1.4" fill="#40c057" opacity="0.9"/>')
    return s


def _flow_control_valve(state, axis):
    """Flow control valve (FCV-50x): electric actuated globe valve."""
    return _electric_control_valve(state, axis)


def _three_way_valve(state, axis):
    """3-way mixing valve: coloured body with a third port across the pipe, blue actuator."""
    s = _stubs(axis, 1.2) + _flanges(axis, 0.95)
    a, b = P(*W(0, 0.2, 0, axis)), P(*W(0, 1.3, 0, axis))
    s += tube(a, b, 8, TONES["steel"])
    s += flange(*W(0, 1.3, 0, axis), "y" if axis == "x" else "x", 0.62)
    s += _ball(state, 0.78, 0.0, axis)
    s += vcyl(0, 0, 0.7, 0.5, 0.15, dome=False)
    s += box(-0.5, -0.5, 0.5, 0.5, 1.2, 2.0, "#7f95ec", "#2a409e", "#3b5bdb", "#253888")
    return s


def _rotary_meter(state, axis):
    """Rotary (lobe) gas meter: square coloured body with end covers, steel index head."""
    s = _stubs(axis, 1.5) + _flanges(axis, 1.15, 0.7)
    c = COLOR[state] if state else None
    top = mix(c, "#ffffff", 0.35) if c else T["s1"]
    left = mix(c, "#000000", 0.3) if c else T["s3"]
    right = f"url(#g-state-{state})" if c else T["s2"]
    x0, y0, _ = W(-0.85, -0.8, 0, axis)
    x1, y1, _ = W(0.85, 0.8, 0, axis)
    s += box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), -0.8, 0.8, top, left, right, T["edge"])
    s += _index_head(1.0, axis)
    return s


def _proportional_valve(state, axis):
    """Proportional (motorised) control valve OV-1/OV-2: same electric actuated globe valve as the FCV."""
    return _electric_control_valve(state, axis)


def _orifice_flanges(axis, state, r):
    """Orifice flange pair in a darker shade of the body colour, with the plate edge between."""
    c = COLOR[state] if state else T["s2"]
    s = ""
    for u in (-0.13, 0.13):
        X, Y_ = P(*W(u, 0, 0, axis))
        s += end_ellipse(X, Y_, r + 0.16, axis, mix(c, "#000000", 0.3), mix(c, "#000000", 0.5), 1.0)
    X, Y_ = P(*W(0.0, 0, 0, axis))
    s += end_ellipse(X, Y_, r + 0.17, axis, "none", "#1a1f24", 1.3)
    return s


def _orifice_meter(state, axis):
    """Orifice meter: one continuous coloured meter run, orifice flanges in body colour,
    DP transmitter on a manifold fed by two impulse lines."""
    r = 0.62
    s = _stubs(axis, 1.75) + _flanges(axis, 1.45, 0.78)
    s += _body_cyl(state, -1.4, -0.13, r, axis) + _orifice_flanges(axis, state, r) + _body_cyl(state, 0.13, 1.4, r, axis)
    for u in (-0.32, 0.32):
        x_, y_, _ = W(u, 0, 0, axis)
        s += vcyl(x_, y_, 0.7, 0.65, 0.07, dome=False)
    s += box(-0.5, -0.3, 0.5, 0.3, 1.35, 1.62, T["s2"], T["s3"], T["s0"], T["edge"])
    s += statics._neck(0, 0, 1.62, 1.9, 0.25) + statics._head(0, 0, 1.9, None)
    return s


def _regulator_monitor(state, axis):
    """Axial-flow monitor regulator: two large bolted body flanges joined in the middle, end spools,
    pilot assemblies with sensing tubing on top. Whole body in the state colour (gray in the background)."""
    import math
    c = COLOR[state] if state else T["s2"]
    gap, thick = 0.15, 0.15                                # flange centre offset and half thickness: faces touch
    s = _stubs(axis, 1.75) + _flanges(axis, 1.5, 0.72)
    for a, b in ((-1.35, -(gap + thick + 0.1)), (gap + thick + 0.1, 1.35)):   # end spools
        s += _body_cyl(state, a, b, 0.62, axis)
    for u in (-gap, gap):                                  # joined bolted flanges
        s += hcyl(u - thick, u + thick, 0.0, 0.0, 1.08, axis, state or "steel")
        bolt = mix(c, "#000000", 0.45)
        for k in range(12):                                # bolt circle on the visible face
            t = math.radians(k * 30)
            bx, by = P(*W(u + thick, 0.86 * math.cos(t), 0.86 * math.sin(t), axis))
            s += f'<circle cx="{f(bx)}" cy="{f(by)}" r="1.15" fill="{bolt}"/>'
    for u in (-0.95, 0.95):                                # pilots on top, steel, with tubing
        x_, y_, _ = W(u, 0, 0, axis)
        s += vcyl(x_, y_, 0.55, 0.55, 0.07, dome=False)
        x0, y0, _ = W(u - 0.28, -0.22, 0, axis)
        x1, y1, _ = W(u + 0.28, 0.22, 0, axis)
        s += box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), 1.1, 1.55, T["s1"], T["s3"], T["s2"], T["edge"])
    a, b = P(*W(-0.95, 0, 1.5, axis)), P(*W(0.95, 0, 1.5, axis))
    s += f'<path d="M{f(a[0])},{f(a[1])} L{f(b[0])},{f(b[1])}" stroke="{T["s1"]}" stroke-width="1.2" fill="none"/>'
    return s


def _pressure_tx(state, axis):
    return statics.pt(0, 0, 0, state)


def _temperature_tx(state, axis):
    return statics.tt(0, 0, 0, state)


_DRAW = {
    "valve_actuated": _valve_actuated, "valve_manual": _valve_manual, "regulator": _regulator,
    "slam_shut": _slam_shut, "psv": _psv, "pressure_switch": _pressure_switch, "heater": _heater,
    "pump": _pump, "turbine_meter": _turbine_meter, "usm": _usm, "fuel_meter": _fuel_meter,
    "pressure_tx": _pressure_tx, "temperature_tx": _temperature_tx,
    "flow_control_valve": _flow_control_valve, "three_way_valve": _three_way_valve, "rotary_meter": _rotary_meter,
    "proportional_valve": _proportional_valve, "orifice_meter": _orifice_meter,
    "regulator_monitor": _regulator_monitor,
}


def _raw(sym, state, axis):
    """World-origin drawing in absolute screen px (before translation to local)."""
    return _DRAW[sym](state, axis)


def local_box(sym: str, axis: str) -> tuple[int, int, int, int]:
    return _BOX[(sym, axis, iso.S)]


def draw(sym: str, state: str | None, axis: str = "x") -> str:
    if state is not None and state not in SYMBOLS[sym]:
        raise ValueError(f"{sym} has no state {state}")
    ox, oy = P(0, 0, 0)
    s = f'<g transform="translate({f(-ox)},{f(-oy)})">{_raw(sym, state, axis)}</g>'
    if state == "fault":
        l, t, w, h = local_box(sym, axis)
        k = iso.S / iso.DEFAULT[0]
        s += badge(l + w - 9 * k, t + 9 * k)
    return s
