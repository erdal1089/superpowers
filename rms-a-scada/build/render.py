"""SVG -> PNG through Node Playwright (Python Playwright is not installed here)."""

import json
import subprocess
import tempfile
from pathlib import Path

_JS = Path(__file__).with_name("render.cjs")


def svg_to_png(svgs: dict[str, str], out_dir: Path, scale: int) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
        json.dump(svgs, fh)
        jobs = fh.name
    try:
        subprocess.run(["node", str(_JS), jobs, str(out_dir), str(scale)], check=True)
    finally:
        Path(jobs).unlink(missing_ok=True)
