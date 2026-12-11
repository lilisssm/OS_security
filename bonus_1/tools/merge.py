"""Combine complete SanitizerCoverage tables from one executable."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def load(path):
    header, *rows = path.read_text().splitlines()
    if not re.fullmatch(r"BB1 [0-9a-f]{32}", header) or not rows:
        raise ValueError(f"{path}: invalid header or empty table")
    pcs, hits = [], set()
    for i, row in enumerate(rows):
        pc, hit = row.split()
        if hit not in ("0", "1"):
            raise ValueError(f"{path}: invalid flag")
        pcs.append(int(pc, 16))
        if hit == "1":
            hits.add(i)
    return header.split()[1], pcs, hits


def source_files(info):
    return {Path(line[3:]).resolve() for line in info.read_text().splitlines()
            if line.startswith("SF:")}


def locations(exe, pcs, sources):
    addresses = "".join(f"0x{pc:x}\n" for pc in pcs)
    if sys.platform == "darwin":
        cmd = ["atos", "-o", str(exe)]
    else:
        cmd = ["addr2line", "-e", str(exe)]
    lines = subprocess.check_output(cmd, input=addresses, text=True).splitlines()
    if len(lines) != len(pcs):
        raise ValueError("unexpected symbolizer output length")
    for pc, line in zip(pcs, lines):
        if sys.platform == "darwin":
            match = re.search(r"\(([^()]+):\d+\)$", line)
            candidates = [] if not match else [p for p in sources if p.name == Path(match[1]).name]
        else:
            name = line.rsplit(":", 1)[0]
            candidates = [p for p in sources if p == Path(name).resolve()]
        if len(candidates) != 1:
            raise ValueError(f"cannot uniquely match PC {pc:#x} ({line}) to LCOV")
        yield candidates[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("exe", "info", "out"):
        parser.add_argument("--" + key, required=True, type=Path)
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    build, pcs, hits = load(args.runs[0])
    if build.encode() not in args.exe.read_bytes():
        raise ValueError("executable does not match the recorded build")
    for path in args.runs[1:]:
        other, table, seen = load(path)
        if other != build or table != pcs:
            raise ValueError("cannot combine different builds or PC tables")
        hits.update(seen)
    files = {}
    for i, path in enumerate(locations(args.exe, pcs, source_files(args.info))):
        counts = files.setdefault(str(path), {"hit": 0, "total": 0})
        counts["total"] += 1
        counts["hit"] += int(i in hits)
    report = {"version": 1, "binary_sha256": hashlib.sha256(args.exe.read_bytes()).hexdigest(),
              "files": files}
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"Basic blocks: {len(hits)}/{len(pcs)}")


if __name__ == "__main__":
    main()
