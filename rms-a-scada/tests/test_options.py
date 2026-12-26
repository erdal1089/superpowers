import dataclasses

import pytest

import config
import engine
import layout
import sprites
from test_engine import golbasi


def with_section(n, **opts):
    c = golbasi()
    secs = list(c.bolumler)
    secs[n] = config.Section(secs[n].tip, secs[n].hat, dict(secs[n].opts, **opts))
    return dataclasses.replace(c, bolumler=secs)


def tags(st):
    return {i.tag: i for i in st.instances}


def ok(cfg):
    st = engine.layout(cfg)
    layout.check(st)
    return st


def test_pay_check():
    st = ok(with_section(2, pay_check=True))
    tx = [s.tag for s in st.statics if s.tag.startswith(("PT-HAT", "TT-HAT"))]
    assert len(tx) == 12
    assert len(sprites.transmitter_rows(st)) == 26


def test_flow_control_valve():
    t = tags(ok(with_section(2, akis_kontrol_vanasi=True)))
    for i in (1, 2, 3):
        assert t[f"FCV-50{i}"].sym == "flow_control_valve" and t[f"FT-{i}"].x < t[f"FCV-50{i}"].x < t[f"50{i}B"].x


def test_c_valve():
    t = tags(ok(with_section(2, c_vanasi=True)))
    for i in (1, 2, 3):
        assert t[f"50{i}C"].x > t[f"50{i}B"].x


def test_psv_per_line():
    c = dataclasses.replace(with_section(3, psv="hat_basina"), cikis=dict(golbasi().cikis, psv=""))
    t = tags(ok(c))
    assert all(t[k].sym == "psv" for k in ("608A", "608B", "608C"))


def test_duplicate_instance_tag_rejected():
    with pytest.raises(config.ConfigError) as e:
        engine.layout(with_section(3, psv="hat_basina"))   # 608A on line 1 and on the exit branch
    assert "608A" in str(e.value)


def test_ara_psv():
    c = dataclasses.replace(golbasi(), ara_psv=[{"sonra": 2, "tag": "608A"}], cikis=dict(golbasi().cikis, psv=""))
    st = ok(c)
    _, blocks = engine.layout_main(c, __import__("tags").TagMap({}), engine.Shifts())
    psv = tags(st)["608A"]
    assert blocks[1].gas_out.x < psv.x < blocks[2].gas_in.x


def test_pid_group():
    c = dataclasses.replace(golbasi(), isitma=dict(golbasi().isitma, pid_grubu=True))
    st = ok(c)
    prop = [i for i in st.instances if i.sym == "proportional_valve"]
    ball = [i for i in st.instances if i.tag == "PID-KV"]
    assert len(prop) == 2 and len(ball) == 1 and ball[0].sym == "valve_manual"
    assert len({i.y for i in prop + ball}) == 3, "three parallel branches"
    hot = [p for p in st.pipes if p.kind == "hot"]
    for v in prop + ball:   # each valve sits on a straight hot run
        assert any(a[1] == b[1] == v.y and min(a[0], b[0]) < v.x < max(a[0], b[0])
                   for p in hot for a, b in zip(p.points, p.points[1:])), v.tag


def test_pid_group_between_boilers_and_pumps():
    """EÜAŞ-1 layout (user decision): boilers -> shared collector -> PID valve group -> pump suction header;
    the pump discharge still feeds the hot header to the exchangers. No pump draws straight from the collector."""
    import modules.front as F
    c = dataclasses.replace(golbasi(), isitma=dict(golbasi().isitma, pid_grubu=True))
    st = ok(c)
    valves = [i for i in st.instances if i.sym == "proportional_valve" or i.tag == "PID-KV"]
    pumps = [i for i in st.instances if i.sym == "pump"]
    heaters = [i for i in st.instances if i.sym == "heater"]
    hot = [p for p in st.pipes if p.kind == "hot"]
    assert min(v.x for v in valves) > max(h.x for h in heaters), "group sits past the boiler row"
    # collector (boiler outlets): the thick hot run in front of the pumps that starts at the first boiler;
    # it runs from the boilers to the group inlet and no further
    col = [p for p in hot if p.width_px == 7 and len({q[1] for q in p.points}) == 1
           and p.points[0][1] > max(m.y for m in pumps) and min(q[0] for q in p.points) <= min(h.x for h in heaters)]
    assert col and max(q[0] for p in col for q in p.points) < min(v.x for v in valves)
    y_col = col[0].points[0][1]
    # each pump's suction comes from a header behind the collector, not from the collector itself
    for pmp in pumps:
        suction = [p for p in hot if p.points[-1][1] == pmp.y and abs(p.points[-1][0] - pmp.x) < 2.0]
        assert suction and all(q[1] < y_col for q in suction[0].points), pmp.tag


def test_metering_valve_types():
    t = tags(ok(with_section(2, a_vanasi="manuel", b_vanasi="manuel")))
    assert t["501A"].sym == "valve_manual" and t["501B"].sym == "valve_manual"
    t = tags(ok(with_section(2, a_vanasi="yok")))
    assert "501A" not in t and t["501B"].sym == "valve_actuated"


def test_orifice_meter():
    t = tags(ok(with_section(2, sayac="orifis")))
    assert t["FT-1"].sym == "orifice_meter"


def test_slam_shut_none():
    c = dataclasses.replace(golbasi(), yakit=dict(golbasi().yakit, slam_shut=[]))
    st = ok(c)
    assert not [i for i in st.instances if i.sym == "slam_shut"]


def test_two_switches():
    c = dataclasses.replace(golbasi(), cikis=dict(golbasi().cikis, basinc_anahtari=["PAHH 600A", "PAHH 600B"]))
    st = ok(c)
    assert sorted(i.tag for i in st.instances if i.sym == "pressure_switch") == ["PAHH 600A", "PAHH 600B"]


def test_rotary_meter():
    t = tags(ok(with_section(2, sayac="rotary")))
    assert t["FT-1"].sym == "rotary_meter"


def test_usm_without_valves():
    t = tags(ok(with_section(1, vanalar=False)))
    assert "USM" in t and "504A" not in t and "504B" not in t


def test_fuel_transmitters_optional():
    c = dataclasses.replace(golbasi(), yakit=dict(golbasi().yakit, pt=False, tt=False))
    st = ok(c)
    assert not [s for s in st.statics if s.tag in ("PT-yakıt", "TT-yakıt")]


def test_fuel_second_valve():
    c = dataclasses.replace(golbasi(), yakit=dict(golbasi().yakit, vana2="710B"))
    t = tags(ok(c))
    assert t["710B"].x > t["Yakıt sayacı"].x > t["710"].x
    assert t["710B"].y == t["710"].y


def test_fuel_tap_after_section():
    c = dataclasses.replace(golbasi(), yakit=dict(golbasi().yakit, sonra=2))
    st = ok(c)
    _, blocks = engine.layout_main(c, __import__("tags").TagMap({}), engine.Shifts())
    x_tap, x_last = blocks[1].gas_out.x, blocks[-1].gas_out.x
    f_row = engine.y_byp(c) + 4.0 + 2.0     # tap reaches the front skid (route row or fuel row)
    verticals = [p for p in st.pipes if p.kind == "gas" and p.points[0][0] == p.points[-1][0]
                 and max(p.points[0][1], p.points[-1][1]) >= f_row - 1e-6]
    assert [p.points[0][0] for p in verticals] == [x_tap]


def test_pump_collector_when_fewer_pumps():
    c = dataclasses.replace(golbasi(), isitma=dict(golbasi().isitma, kazan=4, pompa=2))
    st = ok(c)
    hot = [p for p in st.pipes if p.kind == "hot"]
    rows = {}
    for p in hot:
        for a, b in zip(p.points, p.points[1:]):
            if a[1] == b[1] and a[2] == b[2] and a[0] != b[0] and a[1] > engine.y_byp(c):
                rows.setdefault(a[1], []).append((min(a[0], b[0]), max(a[0], b[0])))
    heaters = [i for i in st.instances if i.sym == "heater"]
    y_hdr = min(rows)                      # the hot corridor header
    collectors = {y: segs for y, segs in rows.items() if y != y_hdr}
    # a collector row (not the corridor header) runs behind every boiler
    assert any(all(any(lo <= h.x <= hi for lo, hi in segs) for h in heaters) for segs in collectors.values())
    # and no boiler outlet runs straight to the corridor header any more
    assert not any(p.points[0][0] == h.x and p.points[-1][1] == y_hdr for p in hot for h in heaters)


def test_fuel_from_mid_header_enters_through_slam_shuts():
    c = dataclasses.replace(config.load_station(__import__("pathlib").Path(__file__).resolve().parents[1]
                                                / "stations" / "pendik-sahil.toml"),
                            yakit=dict(config.load_station(__import__("pathlib").Path(__file__).resolve().parents[1]
                                                           / "stations" / "pendik-sahil.toml").yakit,
                                       sonra=2, slam_shut=["761B-SS", "762B-SS"]))
    st = ok(c)
    t = tags(st)
    y_row = t["710"].y
    x_slam = max(t["761B-SS"].x, t["762B-SS"].x)
    fuel = [p for p in st.pipes if p.kind in ("fuel", "gas")]
    arrivals = [b for p in fuel for a, b in zip(p.points, p.points[1:])
                if a[0] == b[0] and a[1] != b[1] and abs(b[1] - y_row) < 1e-6 and a[1] < y_row - 4.0]
    assert arrivals and all(b[0] > x_slam for b in arrivals), arrivals
