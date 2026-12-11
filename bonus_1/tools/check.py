"""Independently verify merged counts, HTML scope, and preservation of original pages."""
import json
from pathlib import Path
import re
import sys
from merge import load, source_files

MARK = re.compile(rb'<section class="bb-summary" data-hit="(\d+)" data-total="(\d+)".*?</section>\n', re.S)


def verify(dir):
    info = dir / "coverage.info"
    trace = info.read_text()
    for field in ("DA:", "FN:", "BRDA:"):
        if not any(line.startswith(field) for line in trace.splitlines()):
            raise ValueError(f"{info}: missing {field}")
    paths = source_files(info)
    stats = json.loads((dir / "bb_coverage.json").read_text())["files"]
    build, pcs, hits = load(dir / "0.bb")
    for run in ("1.bb", "2.bb"):
        other, table, seen = load(dir / run)
        assert build == other and pcs == table
        hits |= seen
    assert (len(hits), len(pcs)) == (sum(v["hit"] for v in stats.values()),
                                     sum(v["total"] for v in stats.values()))
    root = dir / "html"
    groups = {}
    pages = list(root.rglob("*.gcov.html"))
    assert pages, "missing source pages"
    for page in pages:
        suffix = page.relative_to(root).as_posix().removesuffix(".gcov.html")
        matches = [p for p in paths if str(p).endswith("/" + suffix)]
        if len(matches) != 1:
            matches = [p for p in paths if p.name == Path(suffix).name]
        assert len(matches) == 1, suffix
        src = matches[0]
        groups[page] = {src}
        for parent in page.parents:
            groups.setdefault(parent / "index.html", set()).add(src)
            if parent == root:
                break
    assert groups[root / "index.html"] == paths
    assert any(p.name == "index.html" and p.parent != root for p in groups), "missing directory page"
    for p, sources in groups.items():
        data = p.read_bytes()
        m = MARK.search(data)
        assert m, p
        for i, key in enumerate(("hit", "total"), 1):
            assert int(m[i]) == sum(stats.get(str(s), {}).get(key, 0) for s in sources), p
        assert "<progress " in m[0].decode("ascii"), p
    # Compare each extended page with the original after removing just our panel.
    for p in (dir / "original").rglob("*.html"):
        data = (root / p.relative_to(dir / "original")).read_bytes()
        if MARK.sub(b"", data) != p.read_bytes():
            raise ValueError(f"standard HTML changed: {p.name}")
    print(f"PASS {dir.name}: {len(pages)} files; project and directories; "
          f"{len(hits)}/{len(pcs)} basic blocks")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
