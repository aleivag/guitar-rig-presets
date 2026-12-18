#!/usr/bin/env python3
"""Build the presets of the sheets a pull request changes, for reviewers to try.

    python site/preview.py OUT_DIR SHEET.toml ...

Writes OUT_DIR/presets/<artist>/<song>/*.ngrr (uploaded as a workflow artifact)
and OUT_DIR/comment.md, the pull request comment. ``{{ARTIFACT_URL}}`` in it is
filled in by the commenting workflow once the artifact exists.
"""
from __future__ import annotations

import sys
from pathlib import Path

import ngrr

MARKER = "<!-- preset-preview -->"


def main(argv: list[str]) -> None:
    out, sheets = Path(argv[0]), [Path(p) for p in argv[1:] if p.endswith(".toml")]
    lib = ngrr.Library.load(user=False)
    rows, total = [], 0
    for path in sheets:
        if not path.exists():                  # deleted in this PR
            continue
        sheet = ngrr.load_sheet(path)
        dest = out / "presets" / path.parent.name / path.stem
        dest.mkdir(parents=True, exist_ok=True)
        (dest / path.name).write_bytes(path.read_bytes())
        for pdef, data in ngrr.build_sheet(sheet, lib):
            (dest / ngrr.safe_filename(pdef.name)).write_bytes(data)
            chain = " → ".join(u.type + ("" if u.enabled is not False else " *(off)*")
                               for u in ngrr.Preset(data).units())
            rows.append(f"| {sheet.artist} – {sheet.title} | **{pdef.name}**"
                        + (f"<br>{pdef.part}" if pdef.part else "") + f" | {chain} |")
            total += 1
    lines = [MARKER, "### 🎸 Preset preview", ""]
    if total:
        lines += [f"Built {total} preset{'s' if total != 1 else ''} from the sheets changed in this pull request.",
                  "",
                  "**[Download the presets (.zip)]({{ARTIFACT_URL}})**: unzip, then drag the `.ngrr` files "
                  "into Guitar Rig 7. You need to be signed in to GitHub; the link expires after 14 days.",
                  "", "| Song | Preset | Rack (signal order) |", "|---|---|---|", *rows]
    else:
        lines += ["No preset sheets were added or changed in this pull request."]
    out.mkdir(parents=True, exist_ok=True)
    (out / "comment.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"preview: {total} presets from {len(sheets)} sheet(s)")


if __name__ == "__main__":
    main(sys.argv[1:])
