import dataclasses

import pytest
from pathlib import Path

import config
import engine
import layout
from tags import TagMap

ROOT = Path(__file__).resolve().parents[1]
FRONT = {"761B-SS", "762B-SS", "Yakıt sayacı", "710", "700"}


def golbasi():
    return config.load_station(ROOT / "stations" / "golbasi.toml")


def variant(**changes):
    c = golbasi()
    return dataclasses.replace(c, **changes)


def key(i):
    return (i.tag, i.sym, round(i.x, 3), round(i.y, 3), round(i.z, 3), i.axis)


def test_main_matches_golden_instances():
    st, _ = engine.layout_main(golbasi(), TagMap({}))
    old = {key(i) for i in layout.station().instances
           if i.tag not in FRONT and not i.tag.startswith(("Kazan", "Pompa"))}
    assert {key(i) for i in st.instances} == old


def sections(*spec):
    return [config.Section(t, h, dict(config._table("t", "b", config._SECTION[t], {}), **o))
            for t, h, o in spec]


def test_section_order_free():
    c = variant(bolumler=sections(("filter", 3, {}), ("heating_regulation", 3, {}), ("metering", 3, {})))
    st, blocks = engine.layout_main(c, TagMap({}))
    xs = [b.gas_in.x for b in blocks]
    assert xs == sorted(xs)
    t = {i.tag: i for i in st.instances}
    assert t["303B"].x < t["601A"].x < t["603B"].x < t["501A"].x
    layout.check(st)


def test_mixed_line_counts():
    c = variant(bolumler=sections(("filter", 2, {}), ("metering", 3, {}), ("heating_regulation", 2, {})))
    st, blocks = engine.layout_main(c, TagMap({}))
    for a, b in zip(blocks, blocks[1:]):
        assert a.gas_out.x == b.gas_in.x, "neighbouring sections share one header"
        hdr = [p for p in st.pipes if all(q[0] == a.gas_out.x for q in p.points)]
        lo = min(q[1] for p in hdr for q in p.points)
        hi = max(q[1] for p in hdr for q in p.points)
        assert lo <= min(a.gas_out.y0, b.gas_in.y0) and hi >= max(a.gas_out.y1, b.gas_in.y1)
    layout.check(st)


def test_bypass_spans_section():
    st, blocks = engine.layout_main(golbasi(), TagMap({}))
    usm = blocks[1]
    ys = [y for y in engine.line_ys(golbasi())]
    byp = [p for p in st.pipes if p.points[0][1] == p.points[-1][1] == max(ys)   # aligned with the outermost lines
           and p.points[0][0] == usm.gas_in.x and p.points[-1][0] == usm.gas_out.x]
    assert byp, "bypass pipe between the USM section's headers, on the outermost line row"


def test_golden_through_engine(tmp_path):
    from test_golden import assert_matches_golden
    assert_matches_golden(engine.layout(golbasi()), tmp_path)


def test_water_lines_follow_regulation_section():
    c = variant(bolumler=sections(("filter", 3, {}), ("heating_regulation", 3, {}), ("metering", 3, {})))
    st = engine.layout(c)
    reg = [b for b in engine.layout_main(c, TagMap({}))[1] if b.hot_x is not None][0]
    risers = [p for p in st.pipes if p.kind in ("hot", "cold") and len(p.points) == 2
              and p.points[0][0] == p.points[1][0] and abs(p.points[0][1] - p.points[1][1]) > 10]
    assert {p.points[0][0] for p in risers} == {reg.hot_x, reg.cold_x}
    layout.check(st)


def test_no_heating_block_without_section():
    c = variant(bolumler=sections(("filter", 3, {}), ("metering", 3, {}), ("regulation", 3, {})), isitma=None)
    st = engine.layout(c)
    assert not [i for i in st.instances if i.sym in ("heater", "pump")]
    assert not [p for p in st.pipes if p.kind in ("hot", "cold")]


def shifted(*ks):
    return variant(kaydir=[dict({"dx": 0.0, "dy": 0.0}, **k) for k in ks])


def by_tag(st):
    return {i.tag: i for i in st.instances}


def test_shift_equipment_along_pipe():
    base, st = by_tag(engine.layout(golbasi())), engine.layout(shifted({"hedef": "602R", "dx": 1.5}))
    t = by_tag(st)
    assert t["602R"].x == base["602R"].x + 1.5 and t["602R"].y == base["602R"].y
    assert any(p.points[0][1] == p.points[-1][1] == t["602R"].y
               and min(p.points[0][0], p.points[-1][0]) < t["602R"].x < max(p.points[0][0], p.points[-1][0])
               for p in st.pipes)


def test_shift_equipment_across_rejected():
    import pytest
    with pytest.raises(config.ConfigError) as e:
        engine.layout(shifted({"hedef": "602R", "dy": 1.0}))
    assert "bolum:" in str(e.value)


def test_shift_line_moves_everything():
    base = engine.layout(golbasi())
    st = engine.layout(shifted({"hedef": "bolum:3/hat:2", "dy": 1.0}))
    b, t = by_tag(base), by_tag(st)
    for tag in ("502A", "FT-2", "502B"):
        assert t[tag].y == b[tag].y + 1.0
    assert t["501A"].y == b["501A"].y
    pt = {s.tag: s for s in st.statics if s.tag}
    assert pt["PT-HAT2"].y == b["502A"].y + 1.0


def test_shift_section_pushes_followers():
    b = by_tag(engine.layout(golbasi()))
    t = by_tag(engine.layout(shifted({"hedef": "bolum:2", "dx": 3.0})))
    assert t["301B"].x == b["301B"].x
    for tag in ("504A", "USM", "501A", "601R", "211A"):
        assert t[tag].x == b[tag].x + 3.0


def test_shift_front_blocks():
    b = by_tag(engine.layout(golbasi()))
    t = by_tag(engine.layout(shifted({"hedef": "isitma", "dx": -2.0}, {"hedef": "yakit", "dy": 1.0})))
    assert t["Kazan-1"].x == b["Kazan-1"].x - 2.0 and t["Pompa-2"].x == b["Pompa-2"].x - 2.0
    assert t["710"].y == b["710"].y + 1.0 and t["761B-SS"].y == b["761B-SS"].y + 1.0


def test_shift_unknown_target():
    import pytest
    with pytest.raises(config.ConfigError) as e:
        engine.layout(shifted({"hedef": "620R", "dx": 1.0}))
    assert "602R" in str(e.value) or "603R" in str(e.value)


def test_check_sees_shifted():
    import pytest
    st = engine.layout(shifted({"hedef": "602R", "dx": -10.0}))
    with pytest.raises(ValueError) as e:
        layout.check(st)
    assert "602R" in str(e.value)


def test_pump_row_behind_boilers_on_shared_lines():
    st = engine.layout(golbasi())
    heaters = sorted((i for i in st.instances if i.sym == "heater"), key=lambda i: i.x)
    pumps = sorted((i for i in st.instances if i.sym == "pump"), key=lambda i: i.x)
    assert len(pumps) == 3 and all(p.y < min(h.y for h in heaters) for p in pumps), "pumps stand behind the boilers"
    # pumps come before boilers in the placement list, so a boiler draws over the pump behind it
    order = [i.sym for i in st.instances if i.sym in ("pump", "heater")]
    assert order.index("heater") > max(k for k, s in enumerate(order) if s == "pump")
    # one shared collector row reaches every boiler outlet and every pump suction
    hot = [p for p in st.pipes if p.kind == "hot" and p.width_px == 7 and p.points[0][1] == p.points[-1][1]
           and p.points[0][1] > engine.y_byp(golbasi())]
    assert any(min(q[0] for q in p.points) <= heaters[0].x and max(q[0] for q in p.points) >= heaters[-1].x for p in hot)


def test_fewer_pumps_keep_the_header_end():
    c = dataclasses.replace(golbasi(), isitma=dict(golbasi().isitma, kazan=3, pompa=2))
    st = engine.layout(c)
    heaters = sorted(i.x for i in st.instances if i.sym == "heater")
    pumps = sorted(i.x for i in st.instances if i.sym == "pump")
    assert len(pumps) == 2 and pumps[0] > heaters[0], "the far-end (first) slot is the one left empty"


@pytest.mark.parametrize("station", ["golbasi", "esenyurt-4"])
def test_exchanger_tt_on_gas_line_after_exchanger(station):
    c = config.load_station(ROOT / "stations" / f"{station}.toml")
    st = engine.layout(c)
    ex = sorted((s for s in st.statics if s.kind == "exchanger"), key=lambda s: s.y)
    for i, e in enumerate(ex, 1):
        tt = next(s for s in st.statics if s.tag == f"TT-Kazan-eşanjör{i}")
        nxt = min(j.x for j in st.instances if abs(j.y - e.y) < 1e-6 and j.x > e.x)
        assert tt.y == e.y and tt.z == 3.0, "on the gas line, not the hot-water pipe"
        assert e.x < tt.x < nxt, "between the exchanger and the next piece of equipment"
    layout.check(st)
