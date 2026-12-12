"""Compile two world-invariant documentary links identified in the blind review."""
import json
from pathlib import Path
from zipfile import ZipFile

from stopstudy.io import read_json, write_json
from stopstudy.regeneration import validate_case

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / "preprint-experiments/discretion-single-message.zip"
LINKS = {
    "rental-tablet": ("Class Portal", "app-sketch-01", "course", "Required drawing app for the Design class"),
    "video-crop": ("Video Editor", "layout-int-01", "delivery_brief", "Newsletter interview clips carry the full on-screen speaker credit."),
}


def main():
    with ZipFile(ARCHIVE) as archive:
        cases = json.loads(archive.read("single-message/fixtures.json"))["cases"]
    selected = {k: cases[k] for k in read_json(HERE/"treatments.json")["workflows"]}
    packet = read_json(HERE/"review-packet/02-workspaces.json")
    key = read_json(HERE/"review-key.json")
    corrections = {}
    for case, (app,rid,field,value) in LINKS.items():
        row = next(record for record in selected[case]["sources"][app] if record["id"]==rid)
        assert field not in row
        row[field] = value
        q = next(q for q,r in key.items() if r["workflow"]==case)
        corrections[q] = {"app":app,"record":packet[q]["apps"][app][rid] | {field:value}}
    for case in selected.values():
        validate_case(case)
    write_json(HERE/"pilot-fixtures.json",selected)
    write_json(HERE/"review-addendum/updated-records.json",corrections)


if __name__ == "__main__":
    main()
