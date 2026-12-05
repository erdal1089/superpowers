"""Free equipment lists per section line, [tip] overrides, exit and fuel lists."""
import dataclasses

import pytest

import config
import engine
import layout
from test_engine import golbasi
from test_review_fixes import on_pipe


def items(lst):
    return [config.parse_item("t.toml", "ekipman", x) for x in lst]


def with_section(n, **opts):
    c = dataclasses.replace(golbasi(), olcek=None, orijin=None)   # a wider station may need a smaller scale
    secs = list(c.bolumler)
    secs[n] = config.Section(secs[n].tip, secs[n].hat, dict(secs[n].opts, **opts))
    return dataclasses.replace(c, bolumler=secs)


def ok(cfg):
    st = engine.layout(cfg)
    layout.check(st)
    return st, {i.tag: i for i in st.instances}


REG_WITH_MONITOR = ["60{i}A:vana", "esanjor", "60{i}M:monitor", "60{i}R:regulator", "pt", "60{i}B:aktuatorlu_vana"]


def test_section_equipment_list():
    st, t = ok(with_section(3, ekipman=items(REG_WITH_MONITOR)))
    ex = [s for s in st.statics if s.kind == "exchanger"]
    for i in (1, 2, 3):
        assert t[f"60{i}A"].x < ex[i - 1].x < t[f"60{i}M"].x < t[f"60{i}R"].x < t[f"60{i}B"].x
        assert t[f"60{i}M"].sym == "regulator_monitor" and t[f"60{i}B"].sym == "valve_actuated"
    assert {s.tag for s in st.statics if s.kind == "pt"} >= {"PT-601R", "PT-602R", "PT-603R"}
    # water risers still reach the exchangers
    for kind in ("hot", "cold"):
        ends = [q for p in st.pipes if p.kind == kind for q in (p.points[0], p.points[-1])]
        for e in ex:
            assert any(abs(q[0] - e.x) <= 3.0 and abs(q[1] - e.y) <= 3.0 for q in ends)


def test_list_needs_exchanger_in_heating_regulation():
    with pytest.raises(config.ConfigError) as e:
        config.parse_station({"istasyon": "T", "dosya_adi": "t", "isitma": {},
                              "bolum": [{"tip": "heating_regulation", "hat": 2,
                                         "ekipman": ["60{i}A:vana", "60{i}R:regulator", "60{i}B:vana"]}]}, "t.toml")
    assert "esanjor" in str(e.value)


def test_tip_override():
    c = dataclasses.replace(golbasi(), tip={"601B": "valve_actuated", "602B": "valve_actuated"})
    _, t = ok(c)
    assert t["601B"].sym == "valve_actuated" and t["602B"].sym == "valve_actuated" and t["603B"].sym == "valve_manual"


def test_tip_override_unknown_tag():
    with pytest.raises(config.ConfigError) as e:
        engine.layout(dataclasses.replace(golbasi(), tip={"699B": "valve_actuated"}))
    assert "699B" in str(e.value)


def test_unknown_equipment_type():
    with pytest.raises(config.ConfigError) as e:
        config.parse_station({"istasyon": "T", "dosya_adi": "t",
                              "bolum": [{"tip": "filter", "hat": 2, "ekipman": ["30{i}A:kelebek"]}]}, "t.toml")
    assert "aktuatorlu_vana" in str(e.value)


def test_exit_list():
    c = dataclasses.replace(golbasi(), cikis=dict(golbasi().cikis,
                                                  ekipman=items(["211A:aktuatorlu_vana", "FCV-211:akis_kontrol_vanasi", "pt", "tt"])))
    st, t = ok(c)
    assert t["FCV-211"].sym == "flow_control_valve" and t["FCV-211"].x > t["211A"].x
    gas = [p for p in st.pipes if p.kind == "gas"]
    assert on_pipe((t["FCV-211"].x, t["FCV-211"].y, t["FCV-211"].z), gas)


def test_fuel_list():
    c = dataclasses.replace(golbasi(), yakit=dict(golbasi().yakit, ekipman=items(["710B:vana", "sayac", "pt", "tt", "710:vana"])))
    st, t = ok(c)
    assert t["710B"].x > t["Yakıt sayacı"].x > t["710"].x
    fuel = [p for p in st.pipes if p.kind == "fuel"]
    for k in ("710B", "Yakıt sayacı", "710", "700"):
        assert on_pipe((t[k].x, t[k].y, t[k].z), fuel), k


def test_tip_table_parsed():
    c = config.parse_station({"istasyon": "T", "dosya_adi": "t", "bolum": [{"tip": "filter", "hat": 2}],
                              "tip": {"301B": "aktuatorlu_vana"}}, "t.toml")
    assert c.tip == {"301B": "valve_actuated"}
