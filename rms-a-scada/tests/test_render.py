import csv
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageFilter

import layout
import render
import sprites
import symbols

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp("out")
    r = subprocess.run([sys.executable, str(ROOT / "build" / "build.py"), str(ROOT / "stations" / "golbasi.toml"),
                        "--out", str(d)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + r.stdout
    return d


@pytest.fixture(scope="module")
def out(built):
    """Gölbaşı station folder, with its symbol set reachable as out / 'symbols'."""
    d = built / "golbasi"
    link = d / "symbols"
    if not link.exists():
        link.symlink_to(built / "semboller" / "9.4", target_is_directory=True)
    return d


def used():
    return sorted({(i.sym, i.axis) for i in layout.station().instances} | {("pressure_tx", "x"), ("temperature_tx", "x")})


def test_background_png(out):
    assert Image.open(out / "background.png").size == (1740, 900)
    assert Image.open(out / "background@2x.png").size == (3480, 1800)


def test_state_pngs_same_size(out):
    for sym, axis in used():
        stem = sprites.file_stem(sym, axis)
        _, _, w, h = symbols.local_box(sym, axis)
        for s in symbols.SYMBOLS[sym]:
            assert Image.open(out / "symbols" / f"{stem}__{s}.png").size == (w, h), (stem, s)
            assert Image.open(out / "symbols" / f"{stem}__{s}@2x.png").size == (2 * w, 2 * h), (stem, s)


def test_transparent_edges(out):
    # a sprite whose drawing touches its border has been clipped
    for sym, axis in used():
        stem = sprites.file_stem(sym, axis)
        for s in symbols.SYMBOLS[sym]:
            a = Image.open(out / "symbols" / f"{stem}__{s}.png").getchannel("A")
            w, h = a.size
            edge = [a.getpixel((x, 0)) for x in range(w)] + [a.getpixel((x, h - 1)) for x in range(w)]
            edge += [a.getpixel((0, y)) for y in range(h)] + [a.getpixel((w - 1, y)) for y in range(h)]
            assert max(edge) == 0, (stem, s)


def test_covers_neutral(out, tmp_path):
    neutral = {f"{sprites.file_stem(s, a)}__neutral": sprites.sprite_svg(s, a, None) for s, a in used()}
    render.svg_to_png(neutral, tmp_path, 1)
    for sym, axis in used():
        stem = sprites.file_stem(sym, axis)
        n = Image.open(tmp_path / f"{stem}__neutral.png").getchannel("A").point(lambda v: 255 if v > 128 else 0)
        n = n.filter(ImageFilter.MinFilter(3))
        for s in symbols.SYMBOLS[sym]:
            a = Image.open(out / "symbols" / f"{stem}__{s}.png").getchannel("A")
            miss = sum(1 for nv, av in zip(n.tobytes(), a.tobytes()) if nv and av == 0)
            assert miss == 0, (stem, s, miss)


def test_build_outputs(out):
    rows = list(csv.DictReader((out / "placement.csv").open(encoding="utf-8"), delimiter=";"))
    assert len(rows) == 45
    for r in rows:
        for fn in r["files"].split("|"):
            assert (out / "symbols" / fn).exists(), fn
    trows = list(csv.DictReader((out / "placement_transmitters.csv").open(encoding="utf-8"), delimiter=";"))
    assert len(trows) == 20
    for r in trows:
        for fn in r["files"].split("|"):
            assert (out / "symbols" / fn).exists(), fn
    html = (out / "preview.html").read_text(encoding="utf-8")
    assert "background.png" in html and "semboller/" in html


def test_composite_matches_truth(out, tmp_path):
    """background.png + every sprite at its placement == scene drawn with those states."""
    st = layout.station()
    states = {i.tag: symbols.SYMBOLS[i.sym][0] for i in st.instances}
    import scene
    render.svg_to_png({"truth": scene.background_svg(st, states)}, tmp_path, 1)
    truth = Image.open(tmp_path / "truth.png").convert("RGB")
    comp = Image.open(out / "background.png").convert("RGBA")
    for r in sprites.placement_rows(st):
        comp.alpha_composite(Image.open(out / "symbols" / r["files"].split("|")[0]).convert("RGBA"), (r["x"], r["y"]))
    comp = comp.convert("RGB")
    from PIL import ImageChops
    r, g, b = ImageChops.difference(truth, comp).split()
    worst = ImageChops.lighter(ImageChops.lighter(r, g), b)
    bad = worst.point(lambda v: 255 if v > 60 else 0).histogram()[255]
    assert bad <= 40, bad


def test_cli_single(built):
    d = built / "golbasi"
    for f in ("background.png", "placement.csv", "placement_transmitters.csv", "preview.html"):
        assert (d / f).exists(), f
    assert list((built / "semboller" / "9.4").glob("*.png"))
    rows = list(csv.DictReader((d / "placement.csv").open(encoding="utf-8"), delimiter=";"))
    assert {r["set"] for r in rows} == {"9.4"}
    assert "../semboller/9.4/" in (d / "preview.html").read_text(encoding="utf-8")


def test_cli_all_continues_on_error(tmp_path):
    import shutil
    sd = tmp_path / "stations"
    sd.mkdir()
    shutil.copy(ROOT / "stations" / "golbasi.toml", sd / "golbasi.toml")
    (sd / "bozuk.toml").write_text('istasyon = "X"\ndosya_adi = "bozuk"\n[[bolum]]\ntip = "boiler"\n', encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "build" / "build.py"), "--hepsi", "--stations", str(sd),
                        "--out", str(tmp_path / "o")], capture_output=True, text=True)
    assert r.returncode == 1
    assert (tmp_path / "o" / "golbasi" / "background.png").exists()
    assert "bozuk.toml" in r.stdout + r.stderr
