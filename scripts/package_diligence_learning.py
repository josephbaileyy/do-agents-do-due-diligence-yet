"""Package and check the learning follow-up's offline replay inputs."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from package_diligence_release import ROOT, checked, sha

PROJECT = ROOT / "results/diligence-project"
DESTINATION = ROOT / "results/diligence-learning-follow-up.zip"
STAGES = ("packet-values", "structural-transfer", "structural-target-check")


def sources():
    paths = {
        ROOT / "pyproject.toml",
        ROOT / "uv.lock",
        ROOT / "fixtures/diligence-structural-cases.json",
        ROOT / "report/stanford-irb/task-validation.md",
        ROOT
        / "report/stanford-irb/task-validation-packets/structural/participant.json",
        ROOT
        / "report/stanford-irb/task-validation-packets/structural/administrator.json",
        PROJECT / "learning-follow-up.md",
        PROJECT / "learning-follow-up-spending.json",
        PROJECT / "reviewer-follow-up-spending.json",
        PROJECT / "cue-completeness.json",
        PROJECT / "stage-separated/summary.json",
        PROJECT / "stage-separated/analysis.json",
        PROJECT / "selector-transfer/analysis.json",
        PROJECT / "matched-read/summary.json",
    }
    scripts = (
        "author_core_discretion",
        "author_discretion_batch",
        "build_human_task_validation",
        "diligence_spending",
        "package_diligence_learning",
        "package_diligence_release",
        "plot_structural_diligence",
        "review_cue_completeness",
        "run_handbook_goal_ablation",
        "run_structural_target_check",
    )
    paths |= {ROOT / "scripts" / f"{script}.py" for script in scripts}
    paths |= set((ROOT / "report").glob("icml2027*.tex"))
    paths |= {ROOT / "report/icml2027.pdf", ROOT / "report/icml2027.sty"}
    paths |= set((ROOT / "report/figures").glob("diligence-*.pdf"))
    protocols = (
        *STAGES[:2],
        "matched-read",
        "stage-separated",
        "transfer-stage-separated",
    )
    paths |= {PROJECT / "protocol" / f"{protocol}.md" for protocol in protocols}
    for stage in STAGES:
        folder = PROJECT / stage
        plan = json.loads((folder / "plan.json").read_bytes())
        pins = plan["source_sha256"]
        if stage == "structural-target-check":
            pins = {"scripts/run_structural_target_check.py": pins}
        for source, checksum in pins.items():
            path = ROOT / source
            assert sha(path.read_bytes()) == checksum, source
            paths.add(path)
        paths |= set(folder.glob("*.json"))
        for directory in ("attempts", "traces"):
            paths |= set((folder / directory).glob("*.json"))
    return sorted(paths)


def package():
    manifest = {}
    with TemporaryDirectory(dir=DESTINATION.parent) as directory:
        temp = Path(directory) / DESTINATION.name
        with ZipFile(temp, "w", compression=ZIP_DEFLATED, compresslevel=6) as bundle:
            for path in sources():
                name = path.relative_to(ROOT).as_posix()
                data = path.read_bytes()
                checked(name, data)
                manifest[name] = sha(data)
                bundle.writestr(name, data)
            bundle.writestr("manifest.json", json.dumps(manifest, indent=2) + "\n")
        with ZipFile(temp) as bundle:
            expected = json.loads(bundle.read("manifest.json"))
            assert set(bundle.namelist()) == {*expected, "manifest.json"}
            assert all(
                sha(bundle.read(name)) == value for name, value in expected.items()
            )
        temp.replace(DESTINATION)
    print(f"Verified {len(manifest)} files. SHA-256 {sha(DESTINATION.read_bytes())}")


if __name__ == "__main__":
    package()
