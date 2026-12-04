"""Regression tests for the final review findings."""
import dataclasses
import itertools
from pathlib import Path

import pytest

import config
import engine
import layout
from test_engine import golbasi, sections, shifted

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return config.load_station(ROOT / "stations" / f"{name}.toml")


def on_pipe(q, pipes):
    """q lies on one of the straight segments of pipes (same kind)."""
    for p in pipes:
        for a, b in zip(p.points, p.points[1:]):
            if a[2] != b[2] and abs(a[0] - q[0]) < 1e-6 and abs(a[1] - q[1]) < 1e-6:
                return True
            if (min(a[0], b[0]) - 1e-6 <= q[0] <= max(a[0], b[0]) + 1e-6 and
                    min(a[1], b[1]) - 1e-6 <= q[1] <= max(a[1], b[1]) + 1e-6 and abs(a[2] - q[2]) < 1e-6):
                if a[0] == b[0] or a[1] == b[1]:
                    return True
    return False


@pytest.mark.parametrize("name,order", [
    ("esenyurt-2", None),
    ("tepeoren-2", None),
    ("euas-doga", None),
    ("golbasi", None),
    ("golbasi", ("heating_regulation", "filter", "usm_control", "metering")),
])
def test_water_lines_reach_every_consumer(name, order):
    c = load(name)
    if order:
        byt = {s.tip: s for s in c.bolumler}
        c = dataclasses.replace(c, bolumler=[byt[t] for t in order], orijin=None, olcek=None)
    st = engine.layout(c)
    gear = [(i.x, i.y) for i in st.instances] + [(s.x, s.y) for s in st.statics if s.kind == "exchanger"]
    at_gear = lambda q: any(abs(q[0] - x) <= 3.0 and abs(q[1] - y) <= 3.0 for x, y in gear)
    for kind in ("hot", "cold"):
        pipes = [p for p in st.pipes if p.kind == kind]
        for p in pipes:
            others = [o for o in pipes if o is not p]
            for e in (p.points[0], p.points[-1]):
                # every water pipe end sits on another pipe of its kind or at a piece of equipment
                assert on_pipe(e, others) or at_gear(e), (kind, e, p.points)
    pid = [i for i in st.instances if i.sym == "proportional_valve" or i.tag == "PID-KV"]
    for v in pid:
        assert on_pipe((v.x, v.y, v.z), [p for p in st.pipes if p.kind == "hot"])


def test_any_section_order_fits():
    types = ["filter", "usm_control", "metering", "heating_regulation"]
    for a, b in itertools.permutations(types, 2):
        c = dataclasses.replace(golbasi(), bolumler=sections((a, 3 if a != "usm_control" else 1, {}),
                                                             (b, 3 if b != "usm_control" else 1, {})),
                                orijin=None, olcek=None, yakit=None,
                                isitma=golbasi().isitma if "heating_regulation" in (a, b) else None)
        layout.check(engine.layout(c))


@pytest.mark.parametrize("secs,kazan", [
    ((("filter", 3, {}), ("heating_regulation", 3, {})), 2),
    ((("heating_regulation", 3, {}),), 3),
])
def test_short_station_front_skid_fits(secs, kazan):
    c = dataclasses.replace(golbasi(), bolumler=sections(*secs), orijin=None, olcek=None,
                            isitma=dict(golbasi().isitma, kazan=kazan, pompa=min(3, kazan)))
    st = engine.layout(c)
    layout.check(st)
    fuel = [p for p in st.pipes if p.kind == "fuel"]
    for i in st.instances:
        if i.sym == "heater":
            feeds = [p for p in fuel if p.points[0][0] == i.x]
            assert feeds and any(on_pipe(feeds[0].points[0], [o for o in fuel if o is not feeds[0]]) for _ in [0])


def test_heater_pump_equipment_shift_rejected():
    for tag in ("Pompa-2", "Kazan-1"):
        with pytest.raises(config.ConfigError) as e:
            engine.layout(shifted({"hedef": tag, "dx": 1.0 if tag.startswith("Pompa") else 0.0,
                                   "dy": 1.0 if tag.startswith("Kazan") else 0.0}))
        assert "isitma" in str(e.value)


def test_shift_must_stay_on_its_pipe():
    with pytest.raises(config.ConfigError) as e:
        engine.layout(shifted({"hedef": "301A", "dx": -8.0}))
    assert "301A" in str(e.value)


def test_front_targets_use_final_tags():
    c = dataclasses.replace(golbasi(), tag={"710": "V-710"},
                            kaydir=[{"hedef": "V-710", "dx": 1.0, "dy": 0.0}])
    t = {i.tag: i for i in engine.layout(c).instances}
    base = {i.tag: i for i in engine.layout(golbasi()).instances}
    assert t["V-710"].x == base["710"].x + 1.0
    c2 = dataclasses.replace(golbasi(), kaydir=[{"hedef": "PID-KV", "dx": 0.5, "dy": 0.0}],
                             isitma=dict(golbasi().isitma, pid_grubu=True))
    engine.layout(c2)


def test_single_heating_regulation_only():
    d = {"istasyon": "T", "dosya_adi": "t", "isitma": {},
         "bolum": [{"tip": "heating_regulation", "hat": 2}, {"tip": "heating_regulation", "hat": 2}]}
    with pytest.raises(config.ConfigError) as e:
        config.parse_station(d, "t.toml")
    assert "heating_regulation" in str(e.value)


def test_check_flags_equipment_over_an_instrument():
    st = engine.layout(shifted({"hedef": "602R", "dx": 3.5}))
    with pytest.raises(ValueError) as e:
        layout.check(st)
    assert "602R" in str(e.value) and "PT-602R" in str(e.value)
