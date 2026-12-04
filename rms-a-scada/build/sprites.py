"""Per-instance sprite boxes, sprite SVGs and the Reliance placement list."""

import csv

import symbols
from scene import anchor
from style import defs


def file_stem(sym: str, axis: str) -> str:
    return sym if axis == "x" else f"{sym}_y"


def screen_box(inst) -> tuple[int, int, int, int]:
    X, Y = anchor(inst.x, inst.y, inst.z)
    l, t, w, h = symbols.local_box(inst.sym, inst.axis)
    return X + l, Y + t, w, h


def placement_rows(st) -> list[dict]:
    rows = []
    for i in st.instances:
        x, y, w, h = screen_box(i)
        stem = file_stem(i.sym, i.axis)
        files = "|".join(f"{stem}__{s}.png" for s in symbols.SYMBOLS[i.sym])
        rows.append({"tag": i.tag, "symbol": stem, "files": files, "x": x, "y": y, "w": w, "h": h})
    return rows


TX_SYM = {"pt": "pressure_tx", "tt": "temperature_tx"}


def transmitter_rows(st) -> list[dict]:
    """Optional sprites for PT/TT heads (blue in the background); may overlap other sprites."""
    from scene import anchor
    rows = []
    for s in st.statics:
        if s.kind in TX_SYM and s.tag:
            sym = TX_SYM[s.kind]
            X, Y = anchor(s.x, s.y, s.z)
            l, t, w, h = symbols.local_box(sym, "x")
            files = "|".join(f"{sym}__{k}.png" for k in symbols.SYMBOLS[sym])
            rows.append({"tag": s.tag, "symbol": sym, "files": files, "x": X + l, "y": Y + t, "w": w, "h": h})
    return rows


def write_placement(rows, path, symbol_set: str | None = None) -> None:
    """symbol_set (e.g. "9.4") adds a 'set' column: the files live in out/semboller/<set>/."""
    from pathlib import Path
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fields = ["tag", "symbol", "files", "x", "y", "w", "h"] + (["set"] if symbol_set else [])
    with open(path, "w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields, delimiter=";")
        wr.writeheader()
        wr.writerows([dict(r, set=symbol_set) if symbol_set else r for r in rows])


def sprite_svg(sym: str, axis: str, state) -> str:
    l, t, w, h = symbols.local_box(sym, axis)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{l} {t} {w} {h}">'
            f'{defs()}{symbols.draw(sym, state, axis)}</svg>')


def symbol_svgs(st) -> dict[str, str]:
    """File stem (no extension) -> sprite SVG, for every symbol/axis used in the station."""
    out = {}
    used = {(i.sym, i.axis) for i in st.instances} | {(TX_SYM[s.kind], "x") for s in st.statics if s.kind in TX_SYM}
    for sym, axis in sorted(used):
        for s in symbols.SYMBOLS[sym]:
            out[f"{file_stem(sym, axis)}__{s}"] = sprite_svg(sym, axis, s)
    return out


def all_symbol_svgs() -> dict[str, str]:
    """Every symbol, both axes, every state — one shared set per scale."""
    out = {}
    for sym, states in symbols.SYMBOLS.items():
        for axis in ("x", "y"):
            for s in states:
                out[f"{file_stem(sym, axis)}__{s}"] = sprite_svg(sym, axis, s)
    return out
