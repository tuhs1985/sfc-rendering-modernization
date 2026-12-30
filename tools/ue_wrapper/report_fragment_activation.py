"""Join offline KCL probe stages by source identity. Times in ms."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "artifacts/bridge-simulator/sequential"


def table(path, wanted=None):
    with path.open(newline="") as stream:
        rows = {}
        for row in csv.DictReader(stream):
            key = tuple(int(row[s]) for s in ("frame", "sequence", "hash"))
            if wanted is not None and key not in wanted:
                continue
            if key in rows:
                raise ValueError(f"Ambiguous identity in {path}: {key}")
            rows[key] = row
        return rows


def arrivals(folder):
    t = folder / "trial"
    controls = json.loads((folder/"controls.json").read_bytes())
    fleet = controls["fleet"]
    order = {3:(2, 1, 4, 3, 0), 5:(2, 4, 1, 0, 3)}[fleet]
    frequency = int((t/"receiver-timing.csv").read_text().splitlines()[0])
    frames = {k:v for k,v in table(t/"native/frames.csv").items() if 11 <= int(v["pose"]) <= 15}
    stages = [table(t/name, frames) for name in ("activation.csv", "submission.csv", "receiver-decisions.csv")]
    membership = json.loads((t/"break-membership.json").read_bytes())
    sequence = json.loads((t/"sequence.json").read_bytes())
    polls = folder/"activation-polls.json"
    events = json.loads(polls.read_bytes()) if polls.exists() else {}
    seen = []
    for key, native in frames.items():
        step = int(native["pose"])
        seen.append(step)
        activation, submission, receiver = (stage[key] for stage in stages)
        result = sequence[step-11]
        if activation["offer"] != native["offered"] or result["frame"] != key[0] or result["step"] != step:
            raise ValueError("Cross-frame evidence")
        offer = int(native["offered"])
        def elapsed(ns):
            return round(ns/1e6 - offer*1000/frequency, 3) if ns else None
        rev = str(fleet+step-10)
        piece = order[step-11]
        stamps = activation | submission | receiver
        yield dict(run=folder.name, step=step, piece=piece, inserted=int(0x80000001+piece in result["inserted"]),
                   **{s:elapsed(events.get(rev, {}).get(s)) for s in ("owner","feed","decoded","pending")},
                   catalogue=elapsed(membership["fragments"][rev]["published_ns"]),
                   **{s:round((int(stamps[s])-offer)*1000/frequency, 3) if int(stamps[s]) else None
                      for s in "first assets bound sync prepared colour reserve render rhi publish received ready acknowledged".split()},
                   pool=result["pool_ms"])
    if seen != list(range(11,16)):
        raise ValueError("Missing or reordered arrivals")


if __name__ == "__main__":
    writer = None
    for label in sys.argv[1:]:
        if not label.isalnum():
            raise ValueError("Use a replay label")
        for row in arrivals(ROOT/label):
            if writer is None:
                writer = csv.DictWriter(sys.stdout, fieldnames=list(row), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
