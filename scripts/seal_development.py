"""Seal an independently checked development result before committing it."""

from pathlib import Path
import json

from src.data import file_hash
from src.study import freeze_valid, validate_development_report

ROOT = Path(__file__).resolve().parents[1]


def main():
    freeze_sha = freeze_valid()
    lock_path = ROOT / "results/development-lock.json"
    lock = json.loads(lock_path.read_text())
    if lock["freeze_sha256"] != freeze_sha:
        raise ValueError("Wrong development freeze")
    for record in lock["files"]:
        if file_hash(ROOT / record["path"]) != record["sha256"]:
            raise ValueError("Changed development artifact")
    path = ROOT / "results/development-validation.json"
    report = json.loads(path.read_text())
    validate_development_report(report, lock)
    lock["independent_validation"] = {
        "path": "results/development-validation.json",
        "sha256": file_hash(path),
    }
    lock_path.write_text(json.dumps(lock, indent=2) + "\n")
    print(
        "Independent report sealed. Commit the lock and report before invoking held-out scoring."
    )


if __name__ == "__main__":
    main()
