import dataclasses

import pytest

import config
import engine
import iso
import layout
import symbols
from test_engine import golbasi


def wide():
    """4+4+4 lines with PAY/CHECK and flow-control valves: too wide for 9.4."""
    c = golbasi()
    secs = []
    for s in c.bolumler:
        o = dict(s.opts)
        if s.tip == "metering":
            o.update(pay_check=True, akis_kontrol_vanasi=True, c_vanasi=True)
        secs.append(config.Section(s.tip, 1 if s.tip == "usm_control" else 4, o))
    return dataclasses.replace(c, bolumler=secs, tag={"bolum:2/504A": "505A", "bolum:2/504B": "505B"},
                               isitma=dict(c.isitma, kazan=4), olcek=None, orijin=None)


def test_golbasi_keeps_9_4():
    st = engine.layout(golbasi())
    assert st.scale == 9.4 and (iso.OX, iso.OY) == (740.0, 100.0)


def test_big_station_scales_down():
    st = engine.layout(wide())
    assert st.scale < 9.4 and iso.S == st.scale
    layout.check(st)


def test_forced_scale():
    st = engine.layout(dataclasses.replace(golbasi(), olcek=8.5))
    assert st.scale == 8.5 and iso.S == 8.5


def test_unsupported_forced_scale():
    with pytest.raises(config.ConfigError):
        engine.layout(dataclasses.replace(golbasi(), olcek=8.0))


def test_nothing_fits():
    c = golbasi()
    many = [config.Section("metering", 4, dict(c.bolumler[2].opts, pay_check=True, akis_kontrol_vanasi=True))
            for _ in range(5)]
    with pytest.raises(ValueError):
        layout.check(engine.layout(dataclasses.replace(c, bolumler=c.bolumler[:1] + many + c.bolumler[3:],
                                          tag={f"bolum:{n}/{t}": f"{t}-{n}" for n in range(2, 7)
                                               for i in range(1, 5) for t in (f"50{i}A", f"50{i}B", f"FT-{i}", f"FCV-50{i}")})))


def test_boxes_per_scale():
    iso.set_scene(9.4, 740.0, 100.0)
    big = symbols.local_box("valve_manual", "x")
    iso.set_scene(7.6, 700.0, 100.0)
    small = symbols.local_box("valve_manual", "x")
    assert small[2] < big[2] and small[3] < big[3]


def test_small_station_is_centred():
    import iso
    c = config.load_station(__import__("pathlib").Path(__file__).resolve().parents[1] / "stations" / "silivri.toml")
    st = engine.layout(c)
    assert st.scale == 9.4 and (iso.OX, iso.OY) != (740.0, 100.0)


def test_origin_pins_placement():
    import iso
    engine.layout(dataclasses.replace(golbasi(), orijin=[700.0, 120.0]))
    assert (iso.OX, iso.OY) == (700.0, 120.0)
