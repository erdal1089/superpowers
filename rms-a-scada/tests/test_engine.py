import dataclasses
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
    byp = [p for p in st.pipes if p.points[0][1] == p.points[-1][1] == max(ys) + 4.0
           and p.points[0][0] == usm.gas_in.x and p.points[-1][0] == usm.gas_out.x]
    assert byp, "bypass pipe between the USM section's headers"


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
