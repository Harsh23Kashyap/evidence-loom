"""Bind the complete prospective study before fitting or queue scoring."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "PROTOCOL.md",
    "AMENDMENTS.md",
    "requirements.txt",
    "src/data.py",
    "src/text.py",
    "src/model.py",
    "src/metrics.py",
    "src/queue.py",
    "src/study.py",
    "src/descriptive.py",
    "src/chainforge.mjs",
    "scripts/prepare.py",
    "scripts/seal_development.py",
    "scripts/check_results.py",
    "scripts/check_native.py",
    "scripts/native_parity.mjs",
    "scripts/freeze.py",
    "tests/test_core.py",
    "tests/test_validation.py",
    "tests/test_adapter.mjs",
    "vendor/chainforge-response-grid.ts",
    "vendor/CHAINFORGE-LICENSE.md",
    "results/cohorts.json",
    "results/bootstrap-plan.json",
]
ARTIFACT = "source/artifact/ChainForge-22af5549a3c154505ab92880fb7be9753c67ed4f/"
PRIVATE_INPUTS = [
    "source/papers/chainforge-v3.pdf",
    "source/papers/ragtruth-acl2024.pdf",
    "data/ragtruth/source_info.jsonl",
    "data/ragtruth/response.jsonl",
    ARTIFACT + "chainforge/react-server/src/backend/responseGrid.ts",
    ARTIFACT + "LICENSE.md",
    ARTIFACT + "chainforge/examples/no-key-starter.cforge",
    ARTIFACT + "chainforge/examples/evaluate-rag-pipeline.cfzip",
    ARTIFACT + "chainforge/examples/chainforge-docs.cfzip",
    "analysis/annotation-integrity.json",
    "analysis/duplicate-audit.json",
    "analysis/source-intake-ledger.json",
]


def record(name):
    path = ROOT / name
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing or linked scientific file: " + name)
    raw = path.read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    forbidden = [
        "models.json",
        "selection.json",
        "fit-units.jsonl.gz",
        "development-units.jsonl.gz",
        "test-units.jsonl.gz",
        "test-summary.json",
        "fit-failure.json",
        "native-parity.json",
    ]
    if any((ROOT / "results" / name).exists() for name in forbidden):
        raise ValueError(
            "Real study output already exists; do not claim a prospective initial freeze"
        )
    destination = ROOT / "results/scientific-freeze.json"
    if destination.exists():
        raise ValueError("The scientific freeze already exists; preserve it")
    import numpy as np

    manifest = {
        "schema": "evidence-loom/scientific-freeze-v1",
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "boundary": "Input integrity/cohort/random-plan preparation and authored fixtures only. No released feature scoring, model fits, development choices or held-out outcomes observed.",
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "node": subprocess.check_output(["node", "--version"], text=True).strip(),
        },
        "files": [record(name) for name in FILES],
        "private_inputs": [record(name) for name in PRIVATE_INPUTS],
        "ranking": "round(float(score),10), Python half-even; raw scores retained; exact ID/start ties",
        "provenance": "Independent checker by NYU lane; producer by UIUC/Cornell lane; parent protocol/freeze review. All pre-score findings resolved before this manifest.",
        "publication_scope": "This binds relative source metadata only. Private input bytes, acquisition files, papers and QA are not redistributed.",
    }
    with destination.open("x") as stream:
        json.dump(manifest, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(
        json.dumps(
            {
                "path": "results/scientific-freeze.json",
                "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
                "scientific_paths": len(FILES),
                "private_input_paths": len(PRIVATE_INPUTS),
                "scientific_bytes": sum(r["bytes"] for r in manifest["files"]),
                "private_input_bytes": sum(
                    r["bytes"] for r in manifest["private_inputs"]
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
