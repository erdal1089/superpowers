"""One command: python rms-a-scada/build/build.py [--out rms-a-scada/out]"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import layout  # noqa: E402
import preview  # noqa: E402
import render  # noqa: E402
import scene  # noqa: E402
import sprites  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="RMS-A isometric SCADA assets")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "out"))
    out = Path(ap.parse_args(argv).out)
    st = layout.station()
    layout.check(st)
    render.svg_to_png({"background": scene.background_svg(st)}, out, 1)
    render.svg_to_png({"background": scene.background_svg(st)}, out, 2)
    syms = sprites.symbol_svgs(st)
    render.svg_to_png(syms, out / "symbols", 1)
    render.svg_to_png(syms, out / "symbols", 2)
    rows = sprites.placement_rows(st)
    sprites.write_placement(rows, out / "placement.csv")
    sprites.write_placement(sprites.transmitter_rows(st), out / "placement_transmitters.csv")
    preview.write(out, rows)
    print(f"background.png (1740x900) + @2x; {len(syms)} sembol PNG (+@2x); placement.csv {len(rows)} satır; preview.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
