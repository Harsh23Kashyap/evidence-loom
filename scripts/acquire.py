"""Fetch immutable public inputs and restore the historical audit metadata."""

import argparse
import hashlib
import json
from pathlib import Path
import tarfile
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CHAIN = "22af5549a3c154505ab92880fb7be9753c67ed4f"
RAG = "c103204b9ce28d6bbad859304bf30de72b8ed8fe"


def local_path(name):
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Source path must stay inside the project")
    path = ROOT / relative
    if not path.resolve().is_relative_to(ROOT) or any(
        parent.is_symlink() for parent in (path, *path.parents) if parent != ROOT
    ):
        raise ValueError("Source path traverses a symbolic link")
    return path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def matches(path, record):
    return (
        path.is_file()
        and not path.is_symlink()
        and path.stat().st_size == record["bytes"]
        and digest(path) == record["sha256"]
    )


def store(path, raw, record):
    if (
        len(raw) != record["bytes"]
        or hashlib.sha256(raw).hexdigest() != record["sha256"]
    ):
        raise ValueError("Downloaded source identity differs: " + record["path"])
    if path.exists():
        if not matches(path, record):
            raise ValueError(
                "Preserving a different existing source: " + record["path"]
            )
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)


def download(url, destination, expected_bytes, expected_hash):
    record = {
        "path": str(destination.relative_to(ROOT)),
        "bytes": expected_bytes,
        "sha256": expected_hash,
    }
    if destination.exists():
        if not matches(destination, record):
            raise ValueError("Existing archive differs; preserving it")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    part = destination.with_suffix(destination.suffix + ".part")
    if part.exists():
        raise ValueError(
            "A partial download already exists: " + str(part.relative_to(ROOT))
        )
    started = time.monotonic()
    total = 0
    # Failed transfers retain their partial file for inspection.
    with (
        urlopen(
            Request(url, headers={"User-Agent": "Evidence-Loom-source-intake"}),
            timeout=30,
        ) as response,
        part.open("xb") as stream,
    ):
        while chunk := response.read(1024 * 1024):
            total += len(chunk)
            if total > expected_bytes or time.monotonic() - started > 180:
                raise ValueError("Bounded source download exceeded its limit")
            stream.write(chunk)
    if not matches(part, record):
        raise ValueError("Source byte count/hash differs")
    part.replace(destination)


def bundle(url, archive_name, size, sha256, targets):
    if all(matches(local_path(name), record) for name, record in targets.values()):
        return
    archive = local_path("source/downloads/" + archive_name)
    download(url, archive, size, sha256)
    seen = set()
    with tarfile.open(archive, "r:gz") as packed:
        members = packed.getmembers()
        if sum(item.size for item in members) > 100_000_000:
            raise ValueError("Archive expands beyond 100 MB")
        for item in members:
            if item.issym() or item.islnk() or not (item.isfile() or item.isdir()):
                raise ValueError("Linked or special archive member")
            relative = "/".join(item.name.split("/")[1:])
            if relative not in targets:
                continue
            if relative in seen or not item.isfile():
                raise ValueError("Duplicate or invalid selected archive member")
            seen.add(relative)
            name, record = targets[relative]
            store(
                local_path(name), packed.extractfile(item).read(record["bytes"] + 1), record
            )
    if seen != set(targets):
        raise ValueError("Pinned archive lacks a required source")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    frozen = json.loads((ROOT / "results/scientific-freeze.json").read_text())
    records = {r["path"]: r for r in frozen["private_inputs"]}
    for name in records:
        local_path(name)
    chain_prefix = "source/artifact/ChainForge-" + CHAIN + "/"
    chain_targets = {
        name.removeprefix(chain_prefix): (name, r)
        for name, r in records.items()
        if name.startswith(chain_prefix)
    }
    bundle(
        "https://codeload.github.com/ianarawjo/ChainForge/tar.gz/" + CHAIN,
        "chainforge-pinned.tar.gz",
        18_918_528,
        "9dbfa07b03d684d66385eb185970f63784e202a17b4f23b469f99d367dc4dad9",
        chain_targets,
    )
    rag_targets = {
        "dataset/" + Path(name).name: (name, r)
        for name, r in records.items()
        if name.startswith("data/ragtruth/")
    }
    bundle(
        "https://codeload.github.com/ParticleMedia/RAGTruth/tar.gz/" + RAG,
        "ragtruth-pinned.tar.gz",
        7_387_799,
        "fb72a6f0a47c4ca3d39251003c2f75617f2698b5f16bc0ada2799e9cdfdedadd",
        rag_targets,
    )
    papers = {
        "source/papers/chainforge-v3.pdf": "https://arxiv.org/pdf/2309.09128v3",
        "source/papers/ragtruth-acl2024.pdf": "https://aclanthology.org/2024.acl-long.585.pdf",
    }
    for name, url in papers.items():
        r = records[name]
        download(url, local_path(name), r["bytes"], r["sha256"])
    for name, r in records.items():
        if name.startswith("analysis/"):
            historical = ROOT / "provenance" / Path(name).name
            if not historical.is_file():
                raise ValueError("Historical audit metadata is absent")
            store(local_path(name), historical.read_bytes(), r)
    for name, r in records.items():
        if not matches(local_path(name), r):
            raise ValueError("Final frozen source mismatch: " + name)
    print(
        json.dumps(
            {
                "status": "passed",
                "frozen_inputs_checked": len(records),
                "bytes": sum(r["bytes"] for r in records.values()),
                "historical_audit_note": "Restored metadata records the original intake/read coverage; this downloader does not claim new manual paper reading.",
                "scope": "Downloads and byte checks only. No fitting, feature scoring, provider calls or upstream code execution.",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
