"""Convert the pinned OFL fonts to WOFF2 without changing their character set."""

from pathlib import Path
import hashlib
import json
import shutil

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = ROOT / "source/fonts/ofl"
    out = ROOT / "website/assets/fonts"
    out.mkdir(parents=True, exist_ok=True)
    files = [
        (
            source / "barlowsemicondensed/BarlowSemiCondensed-SemiBold.ttf",
            "barlow-semibold.woff2",
        ),
        (
            source / "atkinsonhyperlegiblenext/AtkinsonHyperlegibleNext[wght].ttf",
            "atkinson-next.woff2",
        ),
    ]
    records = []
    for original, name in files:
        font = TTFont(original, recalcTimestamp=False)
        font.flavor = "woff2"
        font.save(out / name)
        raw = (out / name).read_bytes()
        records.append(
            {
                "path": str((out / name).relative_to(ROOT)),
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "conversion": "WOFF2 only; original timestamps, names, geometry and full character set retained.",
            }
        )
    shutil.copyfile(source / "barlowsemicondensed/OFL.txt", out / "BARLOW-OFL.txt")
    shutil.copyfile(
        source / "atkinsonhyperlegiblenext/OFL.txt", out / "ATKINSON-OFL.txt"
    )
    (ROOT / "analysis/font-assets.json").write_text(
        json.dumps(records, indent=2) + "\n"
    )
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
