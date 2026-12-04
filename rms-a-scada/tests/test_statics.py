import re
import xml.dom.minidom as md

import prims
import statics
import style

STATE_HEX = [style.COLOR[s] for s in ("open", "transit", "closed", "fault")]


def all_outputs():
    return {
        "filter": statics.filter_(10, 10),
        "pt": statics.pt(10, 10, 3),
        "tt": statics.tt(10, 10, 3),
        "pdt": statics.pdt(10, 10, 3),
        "exchanger": statics.exchanger(10, 10),
        "fan": statics.fan(10, 10, "x"),
        "fuel_meter": statics.fuel_meter(10, 10, "x"),
        "skid": statics.skid(0, 0, 10, 10),
        "pipe": prims.pipe([(0, 0, 3), (5, 0, 3)], 10),
        "hot": prims.pipe([(0, 0, 3), (5, 0, 3)], 6, "hot"),
    }


def wrap(s):
    return f'<svg xmlns="http://www.w3.org/2000/svg">{style.defs()}{s}</svg>'


def test_no_text():
    for k, s in list(all_outputs().items()) + [("badge", prims.badge(5, 5))]:
        assert "<text" not in s, k


def test_wellformed():
    for k, s in list(all_outputs().items()) + [("badge", prims.badge(5, 5))]:
        md.parseString(wrap(s))


def test_transmitter_parts():
    pt = statics.pt(10, 10, 3)
    assert "<circle" in pt or "<ellipse" in pt
    hexes = [m for m in re.findall(r'<polygon points="([^"]+)"', pt) if len(m.split()) == 6]
    assert hexes, "hexagon process connection missing"
    assert len(statics.tt(10, 10, 3)) > len(pt)
    assert statics.pdt(10, 10, 3).count('data-part="port"') == 2


def test_gray_only():
    for k, s in all_outputs().items():
        if k in ("hot", "pt", "tt", "pdt"):
            continue
        assert "g-state-" not in s, k
        for h in STATE_HEX:
            assert h.lower() not in s.lower(), (k, h)


def test_badge_has_no_text_but_mark():
    b = prims.badge(5, 5)
    assert 'data-part="badge"' in b
    assert style.COLOR["fault"] in b


def test_transmitter_head_colours():
    assert "g-rosemount" in statics.pt(10, 10, 3)
    assert "g-rosemount" in statics.tt(10, 10, 3)
    red = statics.pt(10, 10, 3, state="closed")
    assert "g-state-closed" in red and "g-rosemount" not in red
