"""Re-measure every symbol's local box at every supported scale -> boxes.json.
Run after changing a symbol drawing: python rms-a-scada/build/measure_boxes.py"""

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import iso  # noqa: E402
import symbols  # noqa: E402
from style import defs  # noqa: E402

HERE = Path(__file__).resolve().parent


def measure() -> dict:
    out = {}
    for scale in iso.SCALES:
        iso.set_scene(scale, *iso.DEFAULT[1:])
        items = {}
        for sym, states in symbols.SYMBOLS.items():
            for axis in ("x", "y"):
                for st in list(states) + [None]:
                    ox, oy = iso.P(0, 0, 0)
                    items[f"{sym}|{axis}|{st}"] = f'<g transform="translate({-ox},{-oy})">{symbols._raw(sym, st, axis)}</g>'
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "items.json").write_text(json.dumps(items))
            (Path(d) / "defs.svg").write_text(defs())
            r = subprocess.run(["node", str(HERE / "measure_boxes.cjs"), str(Path(d) / "items.json"), str(Path(d) / "defs.svg")],
                               capture_output=True, text=True, check=True)
        agg = {}
        for k, (x, y, w, h) in json.loads(r.stdout).items():
            sym, axis, _ = k.split("|")
            a = agg.setdefault((sym, axis), [1e9, 1e9, -1e9, -1e9])
            a[0], a[1], a[2], a[3] = min(a[0], x), min(a[1], y), max(a[2], x + w), max(a[3], y + h)
        for (sym, axis), (x0, y0, x1, y1) in agg.items():
            # stroke margin and fault-badge corner, both proportional to the scale (4 / 12 px at 9.4)
            k = scale / iso.DEFAULT[0]
            m, mb = round(4 * k), round(12 * k)
            l, t, r_, b = math.floor(x0) - m, math.floor(y0) - mb, math.ceil(x1) + mb, math.ceil(y1) + m
            out[f"{sym}|{axis}|{scale}"] = [l, t, r_ - l, b - t]
    iso.reset()
    return out


if __name__ == "__main__":
    (HERE / "boxes.json").write_text(json.dumps(measure(), indent=0, sort_keys=True))
    print("boxes.json yazıldı")
