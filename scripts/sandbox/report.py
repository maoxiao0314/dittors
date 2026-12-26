"""Render comparable Windows Sandbox runs as Markdown, retaining the run order."""

import argparse
import json
import math
from pathlib import Path
from statistics import median


def sample_ms(values):
    if len(values) != 9 or not all(math.isfinite(t) and t >= 0 for t in values):
        raise ValueError("Expected nine timed queries after warm-up")
    return median(values)


def measurements(data):
    rows = data["rows"]
    if [row["name"] for row in rows] != ["DittoRs", "Ditto", "CopyQ", "EcoPaste", "ClipboardX"]:
        raise ValueError("Expected the five products in the default run order")
    blank = data["blank"]
    if (
        data.get("error") or blank.get("error") or not blank["popup_visible"]
        or blank["doctor_exit"] != 0 or blank["loaded_crt"]
    ):
        raise ValueError("Incomplete clean start")
    sizes, resources, queries = [], [], []
    for row in rows:
        name = row["name"]
        metrics = ("cold_ms", "ready_ms", "popup_ms", "data_bytes", "install_bytes", "package_bytes")
        if (
            row.get("error") or row.get("action") != "typed and hidden"
            or any(not row.get(k) or not math.isfinite(row[k]) or row[k] < 0 for k in metrics)
        ):
            raise ValueError(f"Incomplete desktop measurement for {name}")
        if name == "CopyQ":
            if row["imported"] != row["retained"]:
                raise ValueError("CopyQ item count changed after import")
            scan = row["copyq"]
            count = int(row["retained"])
            method, precision = "CopyQ ItemSelection", 0
        else:
            scan = row["scan"]
            count = scan["count"]
            method, precision = "SQLite instr", 4
        if (count, scan["images"]) != (10_000, 1_000):
            raise ValueError(f"Unexpected item counts for {name}")
        queries.append((name, method, f'{sample_ms(scan["samples_ms"]):.{precision}f}'))
        sizes.append((
            f'{name} {row["version"]}',
            *(f"{row[k]/2**20:.2f}" for k in ("package_bytes", "install_bytes", "data_bytes")),
            *(f"{row[k]:.2f}" for k in ("cold_ms", "ready_ms", "popup_ms")),
        ))
        for phase in ("idle", "after"):
            tree = row[phase]
            if tree["visible"] or not tree["processes"] or tree["processes"] != len(tree["names"]):
                raise ValueError(f"Invalid hidden process tree for {name}")
            resources.append((
                name, phase, str(tree["processes"]), f'{tree["ws"]/2**20:.2f}',
                f'{tree["private_bytes"]/2**20:.2f}', str(tree["handles"]), f'{tree["cpu_percent"]:.4f}',
            ))
    for key, label in (("cli_ms", "09999"), ("like_ms", "剪贴")):
        queries.append(("DittoRs", f"CLI `{label}`", f'{sample_ms(rows[0][key]):.3f}'))
    return sizes, resources, queries


def tables(data, repeat=None):
    runs = [measurements(data)]
    if repeat is None:
        repeat = data.get("repeat")
    if repeat is not None:
        runs.append(measurements(repeat))
        if (
            any(data[k] != repeat[k] for k in ("build", "processors", "idle", "cpu"))
            or data["date"] == repeat["date"]
            or any(a["digest"] != b["digest"] for a, b in zip(data["rows"], repeat["rows"], strict=True))
        ):
            raise ValueError("Expected independent runs with the same environment and archives")

    def render(*rows):
        cells = (" / ".join(dict.fromkeys(values)) for values in zip(*rows, strict=True))
        return "| " + " | ".join(cells) + " |"

    return [[render(*rows) for rows in zip(*group, strict=True)] for group in zip(*runs, strict=True)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("repeat", type=Path, nargs="?")
    args = parser.parse_args()
    runs = [json.loads(path.read_text(encoding="utf-8-sig")) for path in (args.report, args.repeat) if path]
    for group in tables(*runs):
        print(*group, sep="\n", end="\n\n")
