"""Build one or all stations.

    python rms-a-scada/build/build.py rms-a-scada/stations/golbasi.toml
    python rms-a-scada/build/build.py --hepsi

Each station goes to out/<dosya_adi>/; symbol PNGs are shared per scale in out/semboller/<ölçek>/."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import config  # noqa: E402
import engine  # noqa: E402
import layout  # noqa: E402
import preview  # noqa: E402
import render  # noqa: E402
import scene  # noqa: E402
import sprites  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def build_station(path: Path, out: Path, done_sets: set) -> str:
    cfg = config.load_station(path)
    st = engine.layout(cfg)
    layout.check(st)
    d = out / cfg.dosya_adi
    sset = f"{st.scale}"
    bg = scene.background_svg(st)
    render.svg_to_png({"background": bg}, d, 1)
    render.svg_to_png({"background": bg}, d, 2)
    if sset not in done_sets:
        syms = sprites.all_symbol_svgs()
        render.svg_to_png(syms, out / "semboller" / sset, 1)
        render.svg_to_png(syms, out / "semboller" / sset, 2)
        done_sets.add(sset)
    rows = sprites.placement_rows(st)
    sprites.write_placement(rows, d / "placement.csv", sset)
    sprites.write_placement(sprites.transmitter_rows(st), d / "placement_transmitters.csv", sset)
    preview.write(d, rows, f"../semboller/{sset}/")
    return f"{path.name}: tamam — ölçek {sset}, {len(rows)} sembol → {d}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="RMS-A izometrik SCADA görselleri")
    ap.add_argument("istasyon", nargs="*", help="istasyon TOML dosyaları")
    ap.add_argument("--hepsi", action="store_true", help="--stations klasöründeki tüm .toml dosyaları")
    ap.add_argument("--stations", default=str(ROOT / "stations"))
    ap.add_argument("--out", default=str(ROOT / "out"))
    a = ap.parse_args(argv)
    paths = [Path(p) for p in a.istasyon]
    if a.hepsi:
        paths += sorted(Path(a.stations).glob("*.toml"))
    if not paths:
        ap.error("bir istasyon dosyası verin ya da --hepsi kullanın")
    out, done, failed = Path(a.out), set(), []
    for p in paths:
        try:
            print(build_station(p, out, done))
        except ValueError as e:      # ConfigError and layout check errors
            failed.append(p.name)
            print(f"{p.name}: HATA — {e}")
    print(f"Özet: {len(paths) - len(failed)} tamam, {len(failed)} hatalı" + (f" ({', '.join(failed)})" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
