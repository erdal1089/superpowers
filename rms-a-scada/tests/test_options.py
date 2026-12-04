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


def test_pid_three_way():
    c = dataclasses.replace(golbasi(), isitma=dict(golbasi().isitma, pid_uc_yollu=True))
    st = ok(c)
    v = [i for i in st.instances if i.sym == "three_way_valve"]
    assert len(v) == 1
    hot = [q for p in st.pipes if p.kind == "hot" for q in p.points]
    assert any(abs(q[0] - v[0].x) < 0.01 and abs(q[1] - v[0].y) < 0.01 for q in hot) or \
        any(p.kind == "hot" and p.points[0][1] == p.points[-1][1] == v[0].y
            and min(p.points[0][0], p.points[-1][0]) <= v[0].x <= max(p.points[0][0], p.points[-1][0]) for p in st.pipes)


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
