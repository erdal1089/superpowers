import csv
import xml.dom.minidom as md

import layout
import scene
import sprites
from test_layout import TAGS


def test_background_size_and_no_text():
    s = scene.background_svg(layout.station())
    assert 'width="1740" height="900"' in s
    assert "<text" not in s
    md.parseString(s)


def test_no_state_colors_in_background():
    assert "g-state-" not in scene.background_svg(layout.station()).split("</defs>", 1)[1]


def test_rows_integer():
    for r in sprites.placement_rows(layout.station()):
        assert all(isinstance(r[k], int) for k in ("x", "y", "w", "h")), r


def test_rows_in_frame():
    for r in sprites.placement_rows(layout.station()):
        assert 0 <= r["x"] and r["x"] + r["w"] <= 1740, r
        assert 0 <= r["y"] and r["y"] + r["h"] <= 900, r


def test_rows_no_overlap():
    rows = sprites.placement_rows(layout.station())
    bad = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if {a["symbol"], b["symbol"]} == {"pump", "heater_y"}:
                continue     # pump row behind the boilers: allowed by design (layout.check does the same)
            if a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]:
                bad.append((a["tag"], b["tag"]))
    assert not bad, bad


def test_files_column():
    rows = {r["tag"]: r for r in sprites.placement_rows(layout.station())}
    assert rows["201A"]["files"] == "|".join(f"valve_actuated__{s}.png" for s in ("open", "transit", "closed", "fault", "unknown"))
    assert rows["Pompa-1"]["files"].startswith("pump__open.png")
    assert rows["PAH 608"]["files"].startswith("pressure_switch_y__open.png")


def test_csv_roundtrip(tmp_path):
    p = tmp_path / "placement.csv"
    sprites.write_placement(sprites.placement_rows(layout.station()), p)
    rows = list(csv.DictReader(p.open(encoding="utf-8"), delimiter=";"))
    assert len(rows) == 45
    assert {r["tag"] for r in rows} == TAGS


def test_rows_fit_two_lines():
    rows = sprites.placement_rows(layout.station(2, 2, 2, 2))
    for i, a in enumerate(rows):
        assert 0 <= a["x"] and a["x"] + a["w"] <= 1740 and 0 <= a["y"] and a["y"] + a["h"] <= 900, a
        for b in rows[i + 1:]:
            if {a["symbol"], b["symbol"]} == {"pump", "heater_y"}:
                continue
            assert not (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]), (a["tag"], b["tag"])


def test_pipe_layers_merged():
    """All dark strokes of a pipe kind come before any mid stroke, so junctions read as one pipe."""
    from style import STEEL as T
    bg = scene.background_svg(layout.station())
    for d, m in ((T["pipe_d"], T["pipe"]), (T["hot_d"], T["hot"]), (T["cold_d"], T["cold"])):
        last_dark = bg.rfind(f'fill="none" stroke="{d}"')
        first_mid = bg.find(f'fill="none" stroke="{m}"')
        assert -1 < last_dark < first_mid, (d, m)


def test_transmitter_rows():
    rows = sprites.transmitter_rows(layout.station())
    assert len(rows) == 20 and len({r["tag"] for r in rows}) == 20
    assert all(r["files"].split("|")[0] in ("pressure_tx__open.png", "temperature_tx__open.png") for r in rows)
    assert all(isinstance(r[k], int) for r in rows for k in ("x", "y", "w", "h"))
