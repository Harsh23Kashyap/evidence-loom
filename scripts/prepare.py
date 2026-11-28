"""Write input-only cohort and bootstrap plans before outcome scoring."""

from pathlib import Path
import hashlib
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def write_once(path, raw):
    if path.exists() and path.read_bytes() != raw:
        raise ValueError("Refusing to replace a different plan: " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def main():
    from src.data import make_cohorts

    sources = [
        json.loads(line)
        for line in (ROOT / "data/ragtruth/source_info.jsonl").read_text().splitlines()
    ]
    qa = {s["source_id"] for s in sources if s["task_type"] == "QA"}
    metadata = {}
    for line in (ROOT / "data/ragtruth/response.jsonl").read_text().splitlines():
        response = json.loads(line)
        if response["source_id"] not in qa:
            continue
        sid, split = response["source_id"], response["split"]
        if sid in metadata and metadata[sid]["official_split"] != split:
            raise ValueError("Mixed official split")
        metadata[sid] = {"official_split": split}
    cohorts = make_cohorts(metadata)
    write_once(
        ROOT / "results/cohorts.json", (json.dumps(cohorts, indent=2) + "\n").encode()
    )
    indices = (
        np.random.Generator(np.random.PCG64(20261128))
        .integers(0, 150, size=(6000, 150))
        .tolist()
    )
    plan = {
        "schema": "evidence-loom/bootstrap-v1",
        "seed": 20261128,
        "generator": "numpy.PCG64",
        "test_source_ids": cohorts["test"],
        "indices": indices,
    }
    raw = (json.dumps(plan, separators=(",", ":")) + "\n").encode()
    write_once(ROOT / "results/bootstrap-plan.json", raw)
    print(
        json.dumps(
            {
                "fit": len(cohorts["fit"]),
                "development": len(cohorts["development"]),
                "test": len(cohorts["test"]),
                "bootstrap_shape": [6000, 150],
                "bootstrap_bytes": len(raw),
                "bootstrap_sha256": hashlib.sha256(raw).hexdigest(),
                "scope": "Input metadata and random plan only; annotations and features not scored.",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
