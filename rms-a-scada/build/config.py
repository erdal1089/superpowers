"""Read and validate a station definition (TOML) into a StationConfig."""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


class ConfigError(ValueError):
    pass


@dataclass
class Section:
    tip: str
    hat: int
    opts: dict


@dataclass
class StationConfig:
    istasyon: str
    dosya_adi: str
    giris: dict
    bolumler: list
    ara_psv: list
    cikis: dict
    isitma: dict | None
    yakit: dict | None
    tag: dict = field(default_factory=dict)
    kaydir: list = field(default_factory=list)
    olcek: float | None = None
    tip: dict = field(default_factory=dict)   # final tag -> symbol name (from [tip])
    orijin: list | None = None      # [x, y] px of the world origin; pins an already-placed screen


SECTION_TYPES = ("filter", "usm_control", "metering", "heating_regulation", "regulation")

# equipment names usable in `ekipman` lists and [tip]: Türkçe ad -> symbol (instances) or static kind
EQUIP_SYMBOLS = {
    "vana": "valve_manual", "aktuatorlu_vana": "valve_actuated", "regulator": "regulator", "monitor": "regulator_monitor",
    "slam_shut": "slam_shut", "psv": "psv", "akis_kontrol_vanasi": "flow_control_valve",
    "oransal_vana": "proportional_valve", "uc_yollu_vana": "three_way_valve", "turbinmetre": "turbine_meter",
    "usm": "usm", "rotary": "rotary_meter", "orifis": "orifice_meter", "sayac": "fuel_meter",
}
EQUIP_STATICS = {"pt": "pt", "tt": "tt", "pdt": "pdt", "esanjor": "exchanger", "filtre": "filter"}


@dataclass(frozen=True)
class Item:
    """One entry of an `ekipman` list: an instance (sym + tag pattern) or a static (kind, optional tag)."""
    name: str          # Türkçe ad as written
    sym: str | None    # symbol for instances
    kind: str | None   # static kind for pt/tt/pdt/esanjor/filtre
    tag: str           # may contain {i}; "" = automatic
DEFAULT_SWITCHES = ["PAH 608", "PAHH 211A", "PAHH 211B"]
DEFAULT_SLAMS = ["761B-SS", "762B-SS"]


def _int(lo, hi):
    return ("int", lo, hi)


def _enum(*vals):
    return ("enum", vals)


def _list(lo, hi):
    return ("list", lo, hi)


REQ = object()   # marks a required key
_BYPASS = ("table", {"vana": ("str", REQ)})
_ITEMS = ("items",)
# key -> (rule, default); None = optional (absent stays absent), REQ = required
_SECTION = {
    "filter": {"hat": (_int(1, 4), 3), "a_vanasi": ("bool", True), "pdt": ("bool", True), "bypass": (_BYPASS, None),
               "ekipman": (_ITEMS, None)},
    "usm_control": {"hat": (_int(1, 1), 1), "vanalar": ("bool", True), "pt": ("bool", True), "tt": ("bool", True),
                    "bypass": (_BYPASS, None), "ekipman": (_ITEMS, None)},
    "metering": {"hat": (_int(1, 4), 3), "sayac": (_enum("turbin", "usm", "rotary", "orifis"), "turbin"),
                 "a_vanasi": (_enum("aktuatorlu", "manuel", "yok"), "aktuatorlu"),
                 "b_vanasi": (_enum("aktuatorlu", "manuel"), "aktuatorlu"),
                 "pay_check": ("bool", False), "akis_kontrol_vanasi": ("bool", False), "c_vanasi": ("bool", False),
                 "bypass": (_BYPASS, None), "ekipman": (_ITEMS, None)},
    "heating_regulation": {"hat": (_int(1, 4), 3), "psv": (_enum("yok", "hat_basina"), "yok"), "a_vanasi": ("bool", True),
                           "ekipman": (_ITEMS, None)},
    "regulation": {"hat": (_int(1, 4), 3), "psv": (_enum("yok", "hat_basina"), "yok"), "a_vanasi": ("bool", True),
                   "ekipman": (_ITEMS, None)},
}
_GIRIS = {"vana": ("str", "201A"), "pt": ("bool", True), "tt": ("bool", True)}
_CIKIS = {"vana": ("str", "211A"), "psv": ("str", "608A"), "basinc_anahtari": (_list(0, 3), DEFAULT_SWITCHES),
          "pt": ("bool", True), "tt": ("bool", True), "ekipman": (_ITEMS, None)}
_ISITMA = {"kazan": (_int(1, 4), 3), "pompa": (_int(1, 3), 3), "pid_grubu": ("bool", False)}
_YAKIT = {"slam_shut": (_list(0, 2), DEFAULT_SLAMS), "sayac": ("bool", True), "vana": ("str", "710"), "bypass": ("str", "700"),
          "vana2": ("str", ""), "pt": ("bool", True), "tt": ("bool", True), "sonra": (_int(1, 99), None),
          "ekipman": (_ITEMS, None)}
_ARA_PSV = {"sonra": (_int(1, 99), REQ), "tag": ("str", REQ)}
_KAYDIR = {"hedef": ("str", REQ), "dx": ("num", 0.0), "dy": ("num", 0.0)}
_TOP = {"istasyon", "dosya_adi", "olcek", "orijin", "tip", "giris", "bolum", "ara_psv", "cikis", "isitma", "yakit", "tag", "kaydir"}


def _err(name, path, msg):
    raise ConfigError(f"{name}: {path}: {msg}")


def _value(name, path, rule, v):
    kind = rule[0] if isinstance(rule, tuple) else rule
    if kind == "bool":
        if not isinstance(v, bool):
            _err(name, path, f"true/false olmalı, {v!r} verildi")
    elif kind == "str":
        if not isinstance(v, str):
            _err(name, path, f"metin olmalı, {v!r} verildi")
    elif kind == "num":
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            _err(name, path, f"sayı olmalı, {v!r} verildi")
        v = float(v)
    elif kind == "int":
        lo, hi = rule[1], rule[2]
        if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
            _err(name, path, f"{lo}–{hi} arası tam sayı olmalı, {v!r} verildi")
    elif kind == "enum":
        if v not in rule[1]:
            _err(name, path, f"şunlardan biri olmalı: {', '.join(rule[1])}; {v!r} verildi")
    elif kind == "list":
        lo, hi = rule[1], rule[2]
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v) or not lo <= len(v) <= hi:
            _err(name, path, f"{lo}–{hi} elemanlı metin listesi olmalı, {v!r} verildi")
        v = list(v)
    elif kind == "items":
        if not isinstance(v, list) or not v or not all(isinstance(x, str) for x in v):
            _err(name, path, "boş olmayan metin listesi olmalı, ör. [\"60{i}A:vana\", \"esanjor\", \"pt\"]")
        v = [parse_item(name, f"{path}[{k}]", x) for k, x in enumerate(v, 1)]
    elif kind == "table":
        if not isinstance(v, dict):
            _err(name, path, "tablo olmalı")
        v = _table(name, path, rule[1], v)
    return v


def _table(name, path, schema, data):
    for k in data:
        if k not in schema:
            _err(name, f"{path}.{k}", f"bilinmeyen anahtar (geçerli: {', '.join(schema)})")
    out = {}
    for k, (rule, default) in schema.items():
        if k in data:
            out[k] = _value(name, f"{path}.{k}", rule, data[k])
        elif default is REQ:
            _err(name, f"{path}.{k}", "zorunlu")
        elif default is not None:
            out[k] = list(default) if isinstance(default, list) else default
    return out


def parse_item(name, path, text: str) -> Item:
    tag, _, kind = text.rpartition(":")
    kind = kind.strip()
    valid = ", ".join(list(EQUIP_SYMBOLS) + list(EQUIP_STATICS))
    if kind in EQUIP_SYMBOLS:
        if not tag and kind != "sayac":
            _err(name, path, f"'{kind}' için tag gerekli, ör. \"60{{i}}B:{kind}\"")
        return Item(kind, EQUIP_SYMBOLS[kind], None, tag.strip() or "Yakıt sayacı")
    if kind in EQUIP_STATICS:
        return Item(kind, None, EQUIP_STATICS[kind], tag.strip())
    _err(name, path, f"bilinmeyen ekipman tipi '{kind}' (geçerli: {valid})")


def parse_station(data: dict, name: str) -> StationConfig:
    for k in data:
        if k not in _TOP:
            _err(name, k, f"bilinmeyen anahtar (geçerli: {', '.join(sorted(_TOP))})")
    for k in ("istasyon", "dosya_adi"):
        if not isinstance(data.get(k), str) or not data[k]:
            _err(name, k, "zorunlu metin")
    secs = data.get("bolum", [])
    if not isinstance(secs, list) or not secs:
        _err(name, "bolum", "en az bir [[bolum]] gerekli")
    bolumler = []
    for i, sd in enumerate(secs, 1):
        tip = sd.get("tip")
        if tip not in SECTION_TYPES:
            _err(name, f"bolum[{i}].tip", f"şunlardan biri olmalı: {', '.join(SECTION_TYPES)}; {tip!r} verildi")
        rest = {k: v for k, v in sd.items() if k != "tip"}
        opts = _table(name, f"bolum[{i}]", _SECTION[tip], rest)
        if tip == "heating_regulation" and "ekipman" in opts and not any(it.kind == "exchanger" for it in opts["ekipman"]):
            _err(name, f"bolum[{i}].ekipman", "heating_regulation listesinde bir \"esanjor\" olmalı (su hatları ona bağlanır)")
        bolumler.append(Section(tip, opts.pop("hat"), opts))
    isitma = _table(name, "isitma", _ISITMA, data["isitma"]) if "isitma" in data else None
    if sum(s.tip == "heating_regulation" for s in bolumler) > 1:
        _err(name, "bolum", "yalnız bir heating_regulation bölümü desteklenir (diğerleri için tip = \"regulation\")")
    if any(s.tip == "heating_regulation" for s in bolumler) and isitma is None:
        _err(name, "isitma", "heating_regulation bölümü var ama [isitma] tablosu yok")
    yakit = _table(name, "yakit", _YAKIT, data["yakit"]) if "yakit" in data else None
    if yakit and "sonra" in yakit and yakit["sonra"] >= len(bolumler):
        _err(name, "yakit.sonra", f"1–{len(bolumler) - 1} arası olmalı (yakıt hangi bölümden sonraki header'dan alınır)")
    ara = [_table(name, f"ara_psv[{i}]", _ARA_PSV, a) for i, a in enumerate(data.get("ara_psv", []), 1)]
    for i, a in enumerate(ara, 1):
        if a["sonra"] >= len(bolumler):
            _err(name, f"ara_psv[{i}].sonra", f"1–{len(bolumler) - 1} arası olmalı")
    tag = data.get("tag", {})
    if not isinstance(tag, dict) or not all(isinstance(v, str) for v in tag.values()):
        _err(name, "tag", "metin → metin tablosu olmalı")
    tip = data.get("tip", {})
    if not isinstance(tip, dict):
        _err(name, "tip", "tag → ekipman tipi tablosu olmalı")
    for k, v in tip.items():
        if v not in EQUIP_SYMBOLS:
            _err(name, f"tip.{k}", f"bilinmeyen ekipman tipi '{v}' (geçerli: {', '.join(EQUIP_SYMBOLS)})")
    tip = {k: EQUIP_SYMBOLS[v] for k, v in tip.items()}
    olcek = data.get("olcek")
    if olcek is not None:
        olcek = _value(name, "olcek", "num", olcek)
    orijin = data.get("orijin")
    if orijin is not None:
        if not (isinstance(orijin, list) and len(orijin) == 2
                and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in orijin)):
            _err(name, "orijin", "[x, y] biçiminde iki sayı olmalı")
        orijin = [float(v) for v in orijin]
    return StationConfig(
        istasyon=data["istasyon"], dosya_adi=data["dosya_adi"],
        giris=_table(name, "giris", _GIRIS, data.get("giris", {})),
        bolumler=bolumler, ara_psv=ara,
        cikis=_table(name, "cikis", _CIKIS, data.get("cikis", {})),
        isitma=isitma, yakit=yakit, tag=dict(tag),
        kaydir=[_table(name, f"kaydir[{i}]", _KAYDIR, k) for i, k in enumerate(data.get("kaydir", []), 1)],
        olcek=olcek, orijin=orijin, tip=tip)


def load_station(path) -> StationConfig:
    p = Path(path)
    try:
        data = tomllib.loads(p.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{p.name}: TOML yazım hatası: {e}") from None
    return parse_station(data, p.name)
