"""Build offline source views from the archived P07 versions and methodology."""
import json
from pathlib import Path
root = Path(__file__).resolve().parents[1]
versions = next(root.glob("3.*/Paralelna*/04_Verzije"))
sources = {}
paths = []
for i in range(10):
    if i < 7:
        folder = next(versions.glob(f"V{i if i>=3 else 0}*_*"))
        name = "psi_parallel.h" if i<3 else "psi_grid_ids.h" if i==6 else "psi_bulk_ids.h"
        path = folder / "src" / name
    else:
        path = versions / f"V{i}.cpp"
    key = path.relative_to(root).as_posix()
    paths.append(key)
    sources[key] = path.read_text(encoding="utf-8-sig")
data = dict(paths=paths, sources=sources, method=(root/"METODOLOGIJA.md").read_text(encoding="utf-8-sig"))
(root/"docs/odbrana/guide-data.js").write_text("const P07_GUIDE = "+json.dumps(data,ensure_ascii=False,indent=1)+";\n", encoding="utf8")
