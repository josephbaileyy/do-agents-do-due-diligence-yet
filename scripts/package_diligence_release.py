"""Build, verify and replay the diligence study's public checkout."""

import argparse
import fcntl
import hashlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PROJECT = Path("results/diligence-project")
BASE = Path("results/preprint-experiments/discretion-single-message.zip")
BASE_HASH = "062fcc91f025544c645d2c53a2961792ad74f726cf5cb715db24a590149fee87"
STAGES = ("pilot", "confirmation")
MANIFEST = "release-manifest.json"
GUIDE = PROJECT / "release-guide.md"
PUB_EXTENSIONS = {
    ".json",
    ".md",
    ".py",
    ".csv",
    ".tsv",
    ".tex",
    ".svg",
    ".pdf",
    ".png",
    ".txt",
}
PRIVATE = {
    "response_id",
    "turn_id",
    "request_id",
    "reasoning_details",
    "reasoning_content",
    "thought_signature",
    "thoughtsignature",
    "thinking",
    "signature",
    "encrypted_content",
    "access_token",
    "api_key",
    "authorization",
    "headers",
    "cookie",
    "set-cookie",
}
CREDENTIAL = re.compile(
    rb"sk-(?:or-v1-|ant-api[\w-]*-|proj-)?[A-Za-z0-9_-]{30,}|"
    rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|"
    rb"(?i:Bearer)\s+[A-Za-z0-9._=-]{24,}"
)
MACHINE_PATH = re.compile(rb"/(?:Users|home)/[^/\s]+/|/(?:private/)?[v]ar/folders/")
SELF = Path("scripts/package_diligence_release.py")
REPLAY = Path("scripts/replay_diligence_baseline.py")
ANALYZE = Path("scripts/analyze_cue_study.py")
RUNNER = Path("scripts/run_cue_pilot.py")
ANNOTATE = Path("scripts/annotate_cue_responses.py")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def public_name(name):
    path = PurePosixPath(name)
    check(
        name == path.as_posix()
        and not path.is_absolute()
        and "\\" not in name
        and all(
            part and not part.startswith(".") and part != "__pycache__"
            for part in path.parts
        ),
        f"Invalid release path {name}",
    )
    check(
        path.suffix not in {".log", ".pyc", ".pem", ".key"},
        f"Invalid release extension in {name}",
    )


def json_public(value, scrub=False):
    """Allow effort configuration and token counts while excluding private reasoning."""
    if isinstance(value, list):
        return [json_public(item, scrub) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    for key, item in value.items():
        k = key.lower()
        secret = k in PRIVATE or (
            k == "reasoning"
            and not (
                isinstance(item, dict)
                and set(item) <= {"effort", "enabled", "exclude", "max_tokens"}
            )
        )
        if secret:
            check(scrub, f"Private provider field {key}")
            continue
        result[key] = json_public(item, scrub)
    return result


def checked(name, data):
    public_name(name)
    check(not CREDENTIAL.search(data), f"Credential-shaped value in {name}")
    if name.endswith((".json", ".md", ".txt", ".csv", ".py", ".tex", ".svg")):
        check(not MACHINE_PATH.search(data), f"Machine-specific path in {name}")
    if name.endswith(".json"):
        try:
            json_public(json.loads(data))
        except ValueError as error:
            raise ValueError(f"{name}: {error}") from error


def check_baseline(data):
    check(sha(data) == BASE_HASH, "Original single-message archive digest mismatch")
    with ZipFile(io.BytesIO(data)) as baseline:
        for name in baseline.namelist():
            checked(name, baseline.read(name))
        return json.loads(baseline.read("single-message/plan.json"))["source_sha256"]


def additional_replays():
    """Discover optional controls; a recorded recipe can override their CLI or outputs."""
    root = ROOT / PROJECT
    metadata = root / "protocol/additional-replays.json"
    recipes = json.loads(metadata.read_bytes()) if metadata.exists() else []
    known = {entry["directory"] for entry in recipes}
    for plan in sorted(root.rglob("plan.json")):
        directory = plan.parent.relative_to(root).as_posix()
        if (
            directory in known
            or directory in STAGES
            or not (plan.parent / "summary.json").is_file()
        ):
            continue
        for kind in ("competence", "capability", "frontier"):
            script = f"scripts/run_cue_{kind}.py"
            if kind in directory and (ROOT / script).is_file():
                recipes.append(
                    {
                        "directory": directory,
                        "script": script,
                        "arguments": ["--stage", "replay", "--out", "{run}"],
                        "outputs": ["summary.json"],
                    }
                )
                break
    for entry in recipes:
        public_name(entry["directory"])
        public_name(entry["script"])
        check(
            Path(entry["script"]).parent == Path("scripts")
            and entry["script"].endswith(".py"),
            "Additional replay must reference a study script",
        )
        check(
            "{run}" in entry["arguments"]
            and isinstance(entry["outputs"], list)
            and entry["outputs"],
            "Additional replay needs a {run} argument and expected outputs",
        )
        for output in entry["outputs"]:
            public_name(output)
    return recipes


def inputs():
    paths = {
        BASE,
        GUIDE,
        SELF,
        REPLAY,
        ANALYZE,
        RUNNER,
        ANNOTATE,
        Path("pyproject.toml"),
        Path("uv.lock"),
        Path("report/icml2027.tex"),
        Path("report/icml2027.sty"),
        Path("report/icml2027.pdf"),
        Path("tests/test_cue_pilot.py"),
        Path("scripts/prepare_cue_confirmation.py"),
        Path("scripts/diligence_spending.py"),
        Path("scripts/summarize_diligence_effort.py"),
        Path("scripts/review_task_diversity.py"),
    }
    for directory in ("scripts", "tests"):
        for term in ("cue", "competence", "capability", "frontier"):
            paths.update(
                p.relative_to(ROOT) for p in (ROOT / directory).glob(f"*{term}*.py")
            )
    paths.update(Path(recipe["script"]) for recipe in additional_replays())
    pins = check_baseline((ROOT / BASE).read_bytes())
    for stage in STAGES:
        plan = ROOT / PROJECT / stage / "plan.json"
        if plan.exists():
            value = json.loads(plan.read_bytes())
            for name, digest in value["source_sha256"].items():
                check(
                    name not in pins or pins[name] == digest,
                    f"Conflicting source freeze: {name}",
                )
                pins[name] = digest
            for name, digest in value["input_sha256"].items():
                public_name(name)
                check(
                    sha((plan.parent / name).read_bytes()) == digest,
                    f"{stage} freeze changed: {name}",
                )
    for name, digest in pins.items():
        public_name(name)
        check(
            name.startswith(("scripts/", "src/stopstudy/")) and name.endswith(".py"),
            f"Unexpected pin {name}",
        )
        check(
            sha((ROOT / name).read_bytes()) == digest, f"Source freeze changed: {name}"
        )
        paths.add(Path(name))
    # Expand TeX input dependencies recursively from this paper's entry point.
    sources = [Path("report/icml2027.tex")]
    visited = set()
    while sources:
        path = sources.pop()
        if path in visited:
            continue
        visited.add(path)
        tex = (ROOT / path).read_text()
        for command, ref in re.findall(
            r"\\(includegraphics|input)(?:\[[^]]*\])?\{([^}]+)\}", tex
        ):
            dest = (ROOT / path.parent / ref).resolve()
            if not dest.suffix:
                extensions = (
                    [".tex"] if command == "input" else [".pdf", ".png", ".jpg"]
                )
                dest = next(
                    (
                        dest.with_suffix(ext)
                        for ext in extensions
                        if dest.with_suffix(ext).is_file()
                    ),
                    dest,
                )
            check(dest.is_relative_to(ROOT), f"External TeX dependency {ref}")
            child = dest.relative_to(ROOT)
            paths.add(child)
            if child.suffix == ".tex":
                sources.append(child)
    paths.update(
        p.relative_to(ROOT)
        for p in (ROOT / "report/figures").glob("*")
        if p.suffix in {".pdf", ".svg", ".png"}
        and p.name.startswith(("cue", "diligence", "confirmation", "pilot"))
    )
    # All exportable study evidence, including dated receipts and blind reviews.
    for p in (ROOT / PROJECT).rglob("*"):
        rel = p.relative_to(ROOT)
        if (
            p.is_file()
            and p.suffix in PUB_EXTENSIONS
            and all(
                not part.startswith(".") and part not in {"__pycache__", "logs"}
                for part in rel.parts
            )
        ):
            paths.add(rel)
    return sorted(paths)


def export_data(rel):
    path = ROOT / rel
    check(
        path.is_file() and path == path.resolve(),
        f"Missing or nonlocal regular file: {rel}",
    )
    data = path.read_bytes()
    if "queries" in rel.parts and rel.suffix == ".json":
        payload = json.loads(data)
        clean = json_public(payload, scrub=True)
        if clean != payload:
            data = encode(clean)
    checked(rel.as_posix(), data)
    return data


def add(bundle, name, data):
    info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    bundle.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)


def build(output):
    with ExitStack() as locks:
        root = ROOT / PROJECT
        for lockfile in sorted({*root.rglob(".collection.lock"), *root.rglob(".lock")}):
            lock = locks.enter_context(lockfile.open("rb"))
            try:
                fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise ValueError(
                    f"{lockfile.parent.name} is being collected or replayed; retry when idle"
                ) from error
        write_bundle(output)


def write_bundle(output):
    paths = inputs()
    check(
        output.resolve() not in [ROOT / path for path in paths],
        "Output would overwrite an input",
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        temp = Path(work) / "release.zip"
        hashes = {}
        with ZipFile(temp, "w") as bundle:
            for rel in paths:
                name = rel.as_posix()
                data = export_data(rel)
                hashes[name] = sha(data)
                add(bundle, name, data)
            manifest = {
                "format": 1,
                "guide": GUIDE.as_posix(),
                "sha256": hashes,
                "replay_command": "PYTHONPATH=src python scripts/package_diligence_release.py --replay",
                "additional_replays": [
                    {
                        "directory": r["directory"],
                        "targets": r["outputs"],
                        "command": shlex.join(
                            [
                                "python",
                                r["script"],
                                *[
                                    str(PROJECT / r["directory"]) if a == "{run}" else a
                                    for a in r["arguments"]
                                ],
                            ]
                        ),
                    }
                    for r in additional_replays()
                ],
                "frozen_stages": [
                    s
                    for s in STAGES
                    if (PROJECT / s / "plan.json").as_posix() in hashes
                ],
            }
            add(bundle, MANIFEST, encode(manifest))
        verify(temp)
        os.replace(temp, output)
    print(f"{output}: {sha(output.read_bytes())}")


def verify(archive):
    with ZipFile(archive) as bundle:
        names = bundle.namelist()
        check(len(names) == len(set(names)), "Duplicate archive member")
        manifest = json.loads(bundle.read(MANIFEST))
        hashes = manifest["sha256"]
        check(
            manifest["format"] == 1 and set(names) == {*hashes, MANIFEST},
            "Manifest coverage mismatch",
        )
        for name, expected in hashes.items():
            data = bundle.read(name)
            check(sha(data) == expected, f"Checksum mismatch: {name}")
            checked(name, data)
        check(hashes[BASE.as_posix()] == BASE_HASH, "Baseline archive changed")
    print(
        f"Verified {len(hashes)} files. Frozen stages: {', '.join(manifest['frozen_stages']) or 'none'}."
    )


def replay():
    check(not os.environ.get("PYTHONOPTIMIZE"), "Use Python with assertions enabled")
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONDONTWRITEBYTECODE="1")
    env.pop("OPENROUTER_API_KEY", None)

    def run(script, *args):
        subprocess.run(
            [sys.executable, str(ROOT / script), *map(str, args)],
            cwd=ROOT,
            env=env,
            check=True,
        )

    def compare(actual, expected):
        if actual.suffix == ".json":
            equal = json.loads(actual.read_bytes()) == json.loads(expected.read_bytes())
        else:
            equal = actual.read_bytes() == expected.read_bytes()
        check(equal, f"Offline replay differs from {expected.relative_to(ROOT)}")

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        result = work / "baseline"
        run(REPLAY, "--out", result, "--no-figure")
        for file in result.iterdir():
            compare(file, ROOT / PROJECT / "baseline" / file.name)
        root = ROOT / PROJECT
        for stage in STAGES:
            frozen = root / stage
            if not (frozen / "plan.json").exists():
                print(f"{stage}: no frozen plan in this release")
                continue
            dest = work / stage
            shutil.copytree(
                frozen, dest, ignore=shutil.ignore_patterns("queries", ".*")
            )
            run(RUNNER, "--stage", "replay", "--out", dest)
            if (frozen / "summary.json").exists():
                compare(dest / "summary.json", frozen / "summary.json")
            analysis = root / (stage + "-analysis")
            if (analysis / "analysis.json").exists():
                args = []
                if stage == "confirmation":
                    pilot = json.loads(
                        (root / "pilot-analysis/analysis.json").read_bytes()
                    )
                    args = ["--comparison", *pilot["decision"]["selected"]]
                output = work / (stage + "-analysis")
                run(ANALYZE, dest, output, "--no-figure", *args)
                for file in output.iterdir():
                    if file.suffix in {".json", ".csv", ".tsv"}:
                        compare(file, analysis / file.name)
            annotations = root / "annotations"
            summary = stage + "-ratings-summary.json"
            if (annotations / summary).exists():
                ratings = work / "annotations"
                shutil.copytree(
                    annotations,
                    ratings,
                    dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("queries", ".*"),
                )
                run(ANNOTATE, dest, "--stage", stage, "--out", ratings)
                for name in (summary, stage + "-cards.json"):
                    compare(ratings / name, annotations / name)
        for entry in additional_replays():
            frozen = root / entry["directory"]
            dest = work / "additional" / entry["directory"]
            shutil.copytree(frozen, dest, ignore=shutil.ignore_patterns(".*"))
            for filename in entry["outputs"]:
                check(
                    (frozen / filename).is_file(),
                    f"Missing published replay output: {frozen.name}/{filename}",
                )
                (dest / filename).unlink()
            args = [str(dest) if arg == "{run}" else arg for arg in entry["arguments"]]
            run(entry["script"], *args)
            for filename in entry["outputs"]:
                compare(dest / filename, frozen / filename)
    print("Offline replay matched the retained study outputs.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group()
    action.add_argument("--out", type=Path, help="Build the release at this path")
    action.add_argument(
        "--verify", type=Path, metavar="ARCHIVE", help="Verify archive member digests"
    )
    action.add_argument(
        "--replay",
        action="store_true",
        help="Compare offline computations with the checkout",
    )
    args = cli.parse_args()
    if args.verify:
        verify(args.verify)
    elif args.replay:
        replay()
    else:
        build(args.out or ROOT / "results/diligence-replay.zip")


if __name__ == "__main__":
    main()
