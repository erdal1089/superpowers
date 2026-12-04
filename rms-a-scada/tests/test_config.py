from pathlib import Path

import pytest

from config import ConfigError, load_station, parse_station
from tags import TagMap

ROOT = Path(__file__).resolve().parents[1]
BASE = {"istasyon": "T", "dosya_adi": "t", "bolum": [{"tip": "filter", "hat": 3}]}


def with_(**kw):
    d = dict(BASE)
    d.update(kw)
    return d


def test_golbasi_loads():
    c = load_station(ROOT / "stations" / "golbasi.toml")
    assert [s.tip for s in c.bolumler] == ["filter", "usm_control", "metering", "heating_regulation"]
    assert [s.hat for s in c.bolumler] == [3, 1, 3, 3]
    assert c.cikis["basinc_anahtari"] == ["PAH 608", "PAHH 211A", "PAHH 211B"]
    assert c.yakit["slam_shut"] == ["761B-SS", "762B-SS"]
    assert c.bolumler[1].opts["bypass"] == {"vana": "511"}


def test_unknown_key():
    with pytest.raises(ConfigError) as e:
        parse_station(with_(bolum=[{"tip": "filter", "hat": 3, "renk": "x"}]), "t.toml")
    assert "t.toml" in str(e.value) and "bolum[1].renk" in str(e.value)


def test_range():
    with pytest.raises(ConfigError) as e:
        parse_station(with_(bolum=[{"tip": "filter", "hat": 6}]), "t.toml")
    assert "1–4" in str(e.value)


def test_unknown_section_type():
    with pytest.raises(ConfigError) as e:
        parse_station(with_(bolum=[{"tip": "boiler", "hat": 2}]), "t.toml")
    assert "heating_regulation" in str(e.value)


def test_heating_requires_isitma():
    with pytest.raises(ConfigError) as e:
        parse_station(with_(bolum=[{"tip": "heating_regulation", "hat": 2}]), "t.toml")
    assert "isitma" in str(e.value)


def test_defaults():
    c = parse_station(with_(), "t.toml")
    assert c.giris["vana"] == "201A" and c.cikis["vana"] == "211A" and c.cikis["psv"] == "608A"
    assert c.bolumler[0].opts["a_vanasi"] is True and c.isitma is None and c.yakit is None


def test_duplicate_tag():
    tm = TagMap({"301B": "X", "302B": "X"})
    tm.get("301B")
    tm.get("302B")
    with pytest.raises(ConfigError) as e:
        tm.check("t.toml")
    assert "301B" in str(e.value) and "302B" in str(e.value)


def test_unused_tag_override():
    with pytest.raises(ConfigError) as e:
        TagMap({"999Z": "A"}).check("t.toml")
    assert "999Z" in str(e.value)


def test_scoped_tag_override():
    tm = TagMap({"bolum:2/504A": "505A"})
    assert tm.get("504A", "bolum:2") == "505A"
    assert tm.get("504A", "bolum:3") == "504A"
    tm.check("t.toml")
