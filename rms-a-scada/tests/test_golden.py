"""Gölbaşı reference outputs frozen before the station-definition refactor."""
import csv
import io
from pathlib import Path

from PIL import Image, ImageChops

import layout
import render
import scene
import sprites

GOLDEN = Path(__file__).resolve().parent / "golden"


def csv_text(rows):
    buf = io.StringIO()
    wr = csv.DictWriter(buf, fieldnames=["tag", "symbol", "files", "x", "y", "w", "h"], delimiter=";", lineterminator="\r\n")
    wr.writeheader()
    wr.writerows(rows)
    return buf.getvalue()


def bad_pixels(a: Image.Image, b: Image.Image) -> int:
    r, g, bl = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
    worst = ImageChops.lighter(ImageChops.lighter(r, g), bl)
    return worst.point(lambda v: 255 if v > 60 else 0).histogram()[255]


def assert_matches_golden(st, tmp_path):
    assert csv_text(sprites.placement_rows(st)) == (GOLDEN / "golbasi_placement.csv").read_bytes().decode("utf-8")
    assert csv_text(sprites.transmitter_rows(st)) == (GOLDEN / "golbasi_placement_transmitters.csv").read_bytes().decode("utf-8")
    render.svg_to_png({"bg": scene.background_svg(st)}, tmp_path, 1)
    assert bad_pixels(Image.open(tmp_path / "bg.png"), Image.open(GOLDEN / "golbasi_background.png")) <= 200


def test_golden_matches_current_layout(tmp_path):
    assert_matches_golden(layout.station(), tmp_path)
