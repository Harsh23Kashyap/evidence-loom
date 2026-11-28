"""Build the static workbench; recorded numbers require independent validation."""

from collections import defaultdict
from pathlib import Path
import gzip
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website"
DIST = WEB / "dist"
MODELS = [
    "gpt-3.5-turbo-0613",
    "gpt-4-0613",
    "llama-2-13b-chat",
    "llama-2-70b-chat",
    "llama-2-7b-chat",
    "mistral-7B-instruct",
]
BUDGETS = (0.05, 0.1, 0.2, 0.3, 0.5)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rows(name):
    with gzip.open(ROOT / "results" / name, "rt") as stream:
        return [json.loads(line) for line in stream]


def recorded_data():
    report_path = ROOT / "results/test-validation.json"
    if not report_path.exists():
        return None
    report = json.loads(report_path.read_text())
    if report.get("passed") is not True or report.get("phase") != "test":
        raise ValueError("Recorded-site validation has not passed")
    for name, digest in report["artifacts"].items():
        path = ROOT / name
        if not path.resolve().is_relative_to(ROOT) or sha(path) != digest:
            raise ValueError("Recorded scientific artifact changed")
    if report["freeze_sha256"] != sha(ROOT / "results/scientific-freeze.json"):
        raise ValueError("Different scientific freeze")
    summary = json.loads((ROOT / "results/test-summary.json").read_text())
    sources = json.loads((ROOT / "results/test-sources.json").read_text())
    rows = read_rows("test-units.jsonl.gz")
    predictions = read_rows("test-predictions.jsonl.gz")
    by_source = defaultdict(list)
    for row, pred in zip(rows, predictions, strict=True):
        if (row["source_id"], row["response_id"], row["start"]) != (
            pred["source_id"],
            pred["response_id"],
            pred["start"],
        ):
            raise ValueError("Unit/prediction identity mismatch")
        by_source[row["source_id"]].append(
            {**row, "scores": pred["scores"], "model": MODELS[row["answer_index"]]}
        )
    # The frozen queue code determines order; no text, fitting or policy selection happens here.
    import sys

    sys.path.insert(0, str(ROOT))
    from src.queue import order
    import math

    cases = []
    for source in sources:
        sid = source["source_id"]
        if not sid.isdecimal():
            raise ValueError("Unsafe source identifier")
        units = by_source[sid]
        by_budget = {}
        for fraction in BUDGETS:
            by_budget[str(fraction)] = {}
            for key in summary["policies"]:
                sequence = order(units, key, [unit["scores"][key] for unit in units])
                chosen = sequence[: math.ceil(fraction * len(units))]
                by_budget[str(fraction)][key] = {
                    "order": sequence,
                    "selected": chosen,
                    "gold_captured": sum(units[i]["gold_chars"] for i in chosen),
                    "gold_total": source["gold_total"],
                }
        cases.append(
            {
                "schema": "evidence-loom/case-v1",
                "source_id": sid,
                "units": units,
                "budgets": by_budget,
            }
        )
    # Recount the page's case totals against every frozen curve before exposing them.
    for fraction in BUDGETS:
        for policy in summary["policies"]:
            captured = sum(
                case["budgets"][str(fraction)][policy]["gold_captured"]
                for case in cases
            )
            reviewed = sum(
                len(case["budgets"][str(fraction)][policy]["selected"])
                for case in cases
            )
            expected = summary["curves"][str(fraction)][policy]
            if (captured, reviewed) != (
                expected["gold_captured"],
                expected["review_units"],
            ):
                raise ValueError("Website/frozen curve mismatch")
    return {"summary": summary, "sources": sources, "cases": cases}


def main():
    DIST.mkdir(exist_ok=True)
    template = (WEB / "template.html").read_text()
    for marker in ["/* PAGE_STYLES */", "<!-- EDITOR -->"]:
        if template.count(marker) != 1:
            raise ValueError("Ambiguous template marker")
    template = template.replace("/* PAGE_STYLES */", (WEB / "styles.css").read_text())
    template = template.replace("<!-- EDITOR -->", (WEB / "editor.html").read_text())
    (DIST / "index.html").write_text(template)
    for name in ["app.mjs", "workbench.mjs", "recorded.mjs", "stopwords.mjs"]:
        shutil.copyfile(WEB / name, DIST / name)
    shutil.copytree(WEB / "assets", DIST / "assets", dirs_exist_ok=True)
    data = recorded_data()
    if data is None:
        # A missing result stays a genuine load error, never a generated sample dataset.
        if (DIST / "site.json").exists():
            (DIST / "site.json").unlink()
        if (DIST / "cases").exists():
            shutil.rmtree(DIST / "cases")
        status = (
            "Authored workbench only; recorded result files are deliberately absent."
        )
    else:
        (DIST / "cases").mkdir(exist_ok=True)
        expected_paths = set()
        for case in data["cases"]:
            name = case["source_id"] + ".json"
            expected_paths.add(name)
            (DIST / "cases" / name).write_text(
                json.dumps(case, separators=(",", ":"), allow_nan=False) + "\n"
            )
        for path in (DIST / "cases").glob("*.json"):
            if path.name not in expected_paths:
                path.unlink()
        site = {
            "schema": "evidence-loom/site-v1",
            "summary": data["summary"],
            "models": MODELS,
            "contexts": [
                {"source_id": case["source_id"], "unit_count": len(case["units"])}
                for case in data["cases"]
            ],
            "links": {
                "repository": "https://github.com/Harsh23Kashyap/evidence-loom",
                "protocol": "https://github.com/Harsh23Kashyap/evidence-loom/blob/main/PROTOCOL.md",
            },
        }
        (DIST / "site.json").write_text(
            json.dumps(site, separators=(",", ":"), allow_nan=False) + "\n"
        )
        status = "Validated numeric test replay built for 150 source groups."
    records = [
        {"path": str(p.relative_to(DIST)), "bytes": p.stat().st_size, "sha256": sha(p)}
        for p in sorted(DIST.rglob("*"))
        if p.is_file()
    ]
    print(
        json.dumps(
            {
                "status": status,
                "files": len(records),
                "bytes": sum(r["bytes"] for r in records),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
