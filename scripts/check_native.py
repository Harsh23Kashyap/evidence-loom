"""Scalar grouping/score recount against an unmodified native TypeScript module."""

from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "source/artifact/ChainForge-22af5549a3c154505ab92880fb7be9753c67ed4f"
MODELS = (
    "gpt-3.5-turbo-0613",
    "gpt-4-0613",
    "llama-2-13b-chat",
    "llama-2-70b-chat",
    "llama-2-7b-chat",
    "mistral-7B-instruct",
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(responses, table):
    def text(value):
        if isinstance(value, str):
            return value
        if (
            type(value) is int
            and 0 <= value < len(table)
            and isinstance(table[value], str)
        ):
            return table[value]
        raise ValueError("Invalid scalar text reference")

    rows = []
    for response in responses:
        record = {
            "uid": text(response["uid"]),
            "model": text(
                response["llm"]["name"]
                if isinstance(response["llm"], dict)
                else response["llm"]
            ),
            "prompt": text(response["prompt"]),
            "vars": {k: text(v) for k, v in response["vars"].items()},
            "metavars": {k: text(v) for k, v in response["metavars"].items()},
            "responses": [text(v) for v in response["responses"]],
        }
        if "eval_res" in response:
            evaluation = response["eval_res"]
            if len(evaluation["items"]) != len(response["responses"]):
                raise ValueError("Score alignment")
            record["evaluation"] = {
                "dtype": evaluation["dtype"],
                "items": evaluation["items"],
            }
        rows.append(record)
    return {"schema": "evidence-loom/chainforge-v1", "records": rows}


def scalar_grid(records, row_axis):
    row_values, columns = [], []
    for record in records:
        row = (
            record["vars"].get(row_axis, "(unspecified)")
            if row_axis is not None
            else ""
        )
        if row not in row_values:
            row_values.append(row)
        if record["model"] not in columns:
            columns.append(record["model"])
    cells = [[[] for _ in columns] for _ in row_values]
    for record in records:
        row = (
            record["vars"].get(row_axis, "(unspecified)")
            if row_axis is not None
            else ""
        )
        r, c = row_values.index(row), columns.index(record["model"])
        for i, value in enumerate(record["responses"]):
            score = record.get("evaluation", {}).get(
                "items", [None] * len(record["responses"])
            )[i]
            cells[r][c].append(
                {"uid": record["uid"], "index": i, "text": value, "score": score}
            )
    ordered = [
        [item["uid"], item["index"]] for row in cells for cell in row for item in cell
    ]
    return {
        "rowValues": row_values,
        "colValues": columns,
        "cells": [cells],
        "ordered": ordered,
    }


def native_inputs():
    items = []
    for name, count in [
        ("no-key-starter.cforge", 24),
        ("evaluate-rag-pipeline.cfzip", 20),
        ("chainforge-docs.cfzip", 20),
    ]:
        path = ARTIFACT / "chainforge/examples" / name
        if name.endswith(".cfzip"):
            with zipfile.ZipFile(path) as archive:
                infos = archive.infolist()
                if (
                    len(infos) != 1
                    or infos[0].filename != "flow.json"
                    or infos[0].file_size > 5_000_000
                ):
                    raise ValueError("Unexpected saved-bundle container")
                bundle = json.loads(archive.read("flow.json"))
        else:
            bundle = json.loads(path.read_text())
        arrays = [
            v
            for k, v in bundle["cache"].items()
            if k.startswith(("simpleval-", "multieval-")) and isinstance(v, list)
        ]
        if len(arrays) != 1 or len(arrays[0]) != count:
            raise ValueError("Saved evaluated-array selection")
        responses = arrays[0]
        variables = list(responses[0]["vars"])
        items.append(
            {
                "name": name,
                "responses": responses,
                "stringTable": bundle["cache"]["__s"],
                "rowAxis": variables[0] if variables else None,
                "source_sha256": sha(path.read_bytes()),
            }
        )
    source_rows = [
        json.loads(line)
        for line in (ROOT / "data/ragtruth/source_info.jsonl").read_text().splitlines()
    ]
    sources = {s["source_id"]: s for s in source_rows if s["task_type"] == "QA"}
    response_rows = [
        json.loads(line)
        for line in (ROOT / "data/ragtruth/response.jsonl").read_text().splitlines()
    ]
    response_rows = sorted(
        [r for r in response_rows if r["source_id"] in sources],
        key=lambda r: (r["source_id"], MODELS.index(r["model"])),
    )
    if len(response_rows) != 5934:
        raise ValueError("QA parity cohort")
    mapped = []
    for r in response_rows:
        # A stable sentinel checks score association; it is not a benchmark prediction.
        sentinel = (
            int.from_bytes(
                hashlib.sha256(("association-only|" + r["id"]).encode()).digest()[:4],
                "big",
            )
            / 2**32
        )
        mapped.append(
            {
                "uid": r["id"],
                "llm": r["model"],
                "prompt": sources[r["source_id"]]["prompt"],
                "vars": {"Source": r["source_id"]},
                "metavars": {"source_id": r["source_id"], "response_id": r["id"]},
                "responses": [r["response"]],
                "eval_res": {"dtype": "Numeric", "items": [sentinel]},
            }
        )
    items.append(
        {
            "name": "RAGTruth-QA-association-only",
            "responses": mapped,
            "stringTable": [],
            "rowAxis": "Source",
            "source_sha256": sha((ROOT / "data/ragtruth/response.jsonl").read_bytes()),
        }
    )
    return items


def verify_freeze():
    freeze = json.loads((ROOT / "results/scientific-freeze.json").read_text())
    for record in freeze["files"] + freeze["private_inputs"]:
        if sha((ROOT / record["path"]).read_bytes()) != record["sha256"]:
            raise ValueError("Scientific freeze mismatch: " + record["path"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--authored", action="store_true")
    args = parser.parse_args()
    if args.authored:
        items = [
            {
                "name": "authored-only",
                "responses": [
                    {
                        "uid": "a",
                        "llm": {"name": "A"},
                        "prompt": 0,
                        "vars": {"Source": 1},
                        "metavars": {},
                        "responses": [2, 3],
                        "eval_res": {"dtype": "Numeric", "items": [0, 0.9]},
                    },
                    {
                        "uid": "b",
                        "llm": "B",
                        "prompt": 0,
                        "vars": {"Source": 1},
                        "metavars": {},
                        "responses": [3],
                        "eval_res": {
                            "dtype": "KeyValue_Mixed",
                            "items": [{"support": 0.5, "check": False}],
                        },
                    },
                ],
                "stringTable": ["Prompt", "S", "A😀", "B"],
                "rowAxis": "Source",
                "source_sha256": None,
            }
        ]
    else:
        verify_freeze()
        items = native_inputs()
    private = ROOT / "analysis"
    private.mkdir(exist_ok=True)
    input_path, output_path = (
        private / "native-input.json",
        private / "native-output.json",
    )
    input_path.write_text(json.dumps(items, ensure_ascii=False))
    subprocess.run(
        [
            "node",
            str(ROOT / "scripts/native_parity.mjs"),
            str(input_path),
            str(output_path),
        ],
        check=True,
        cwd=ROOT,
    )
    actual = json.loads(output_path.read_text())
    expected = [
        {
            "name": item["name"],
            "canonical": canonical(item["responses"], item["stringTable"]),
            "grid": scalar_grid(
                canonical(item["responses"], item["stringTable"])["records"],
                item["rowAxis"],
            ),
        }
        for item in items
    ]
    if actual != expected:
        raise ValueError("Native/canonical/scalar association mismatch")
    reports = [
        {
            "name": item["name"],
            "response_objects": len(item["responses"]),
            "outputs": sum(len(r["responses"]) for r in item["responses"]),
            "source_sha256": item["source_sha256"],
        }
        for item in items
    ]
    report = {
        "status": "pass",
        "scope": "Authored fixture only"
        if args.authored
        else "Released saved-output identity, round-trip and native/scalar grouping-score parity",
        "native_module_sha256": sha(
            (ROOT / "vendor/chainforge-response-grid.ts").read_bytes()
        ),
        "runtime": subprocess.check_output(["node", "--version"], text=True).strip(),
        "datasets": reports,
        "native_raw_output_sha256": sha(output_path.read_bytes()),
        "sentinel_note": "RAGTruth scores are deterministic association sentinels, not predictions, correctness or measured stats.",
        "limits": "Text-only selected arrays; no Flask, storage import, provider/evaluator calls, human study, or historical-release parity.",
    }
    destination = ROOT / (
        "results/private/native-authored.json"
        if args.authored
        else "results/native-parity.json"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
