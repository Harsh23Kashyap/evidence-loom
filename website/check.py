"""Static bundle and numeric-view checks; browser and speech QA stay separate."""

from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "website/dist"


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.local = []
        self.main = 0
        self.lang = None

    def handle_starttag(self, tag, attributes):
        data = dict(attributes)
        if "id" in data:
            self.ids.append(data["id"])
        if tag == "html":
            self.lang = data.get("lang")
        if tag == "main" and data.get("id") == "ui-content":
            self.main += 1
        if tag in ("script", "link", "img"):
            value = data.get("src") or data.get("href")
            if value and not value.startswith(("https:", "http:", "data:", "#")):
                self.local.append(value)


def main():
    raw = (DIST / "index.html").read_text()
    doc = Document()
    doc.feed(raw)
    assert doc.lang == "en" and doc.main == 1
    assert len(doc.ids) == len(set(doc.ids)), "Duplicate static HTML IDs"
    assert {
        "ui-toolbar",
        "ui-edit-bar",
        "ui-editor-modal",
        "ui-page-styles",
        "workbench",
        "study",
        "methods",
    } <= set(doc.ids)
    for name in doc.local:
        assert (DIST / name).is_file(), "Missing local resource: " + name
    assert (
        "querySelector('head style')" not in raw
        and 'querySelector("head style")' not in raw
    )
    assert (
        'aria-label="Heading level"' in raw and 'aria-label="Page editing tools"' in raw
    )
    assert "prefers-reduced-motion" in raw and "[data-motion=" in raw
    for file in DIST.glob("*.mjs"):
        subprocess.run(["node", "--check", str(file)], check=True)
    inline = re.findall(r"<script>(.*?)</script>", raw, re.S)
    for index, script in enumerate(inline):
        subprocess.run(
            ["node", "--check", "--input-type=commonjs"],
            input=script,
            text=True,
            check=True,
            capture_output=True,
        )
    forbidden = [
        re.compile(r'/Users/[^\s"<>]+'),
        re.compile(r"\bhf_[A-Za-z0-9]{20,}\b"),
        re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}\b"),
    ]
    for file in DIST.rglob("*"):
        if file.suffix in (".html", ".js", ".mjs", ".css", ".json", ".svg", ".txt"):
            text = file.read_text()
            assert not any(pattern.search(text) for pattern in forbidden), (
                "Unexpected private path/token pattern: " + str(file)
            )
    count = 0
    if (DIST / "site.json").exists():
        site = json.loads((DIST / "site.json").read_text())
        assert site["schema"] == "evidence-loom/site-v1"
        assert (
            len(site["contexts"])
            == len({r["source_id"] for r in site["contexts"]})
            == 150
        )
        cases = []
        for context in site["contexts"]:
            case = json.loads(
                (DIST / "cases" / (context["source_id"] + ".json")).read_text()
            )
            cases.append(case)
            assert (
                case["source_id"] == context["source_id"]
                and len(case["units"]) == context["unit_count"]
            )
            assert all(
                "text" not in unit and "response" not in unit and "prompt" not in unit
                for unit in case["units"]
            )
            for fraction, policies in case["budgets"].items():
                assert set(policies) == set(site["summary"]["policies"])
                for key, record in policies.items():
                    assert sorted(record["order"]) == list(range(len(case["units"])))
                    assert (
                        record["selected"] == record["order"][: len(record["selected"])]
                    )
                    assert record["gold_captured"] == sum(
                        case["units"][i]["gold_chars"] for i in record["selected"]
                    )
                    count += 1
        for fraction, metrics in site["summary"]["curves"].items():
            for key, values in metrics.items():
                selected = [c["budgets"][fraction][key] for c in cases]
                assert (
                    sum(r["gold_captured"] for r in selected) == values["gold_captured"]
                )
                assert (
                    sum(len(r["selected"]) for r in selected) == values["review_units"]
                )
    files = [p for p in DIST.rglob("*") if p.is_file()]
    print(
        json.dumps(
            {
                "status": "pass",
                "scope": "Static syntax/IDs/resource/privacy-pattern and saved numeric-view consistency only; no browser/axe/speech/performance claim.",
                "files": len(files),
                "bytes": sum(p.stat().st_size for p in files),
                "inline_scripts_checked": len(inline),
                "case_budget_policy_records_checked": count,
                "recorded_data_present": (DIST / "site.json").exists(),
                "html_sha256": hashlib.sha256(
                    (DIST / "index.html").read_bytes()
                ).hexdigest(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
