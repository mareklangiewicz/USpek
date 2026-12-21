"""Verify the signed Maven file repository before compiling the isolated consumer."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

GROUP = "pl.mareklangiewicz"
MULTI = {"uspek", "uspekx"}
KMP = MULTI | {"uspekx-junit4", "uspekx-junit5"}
EXPECTED = KMP | {f"{name}-jvm" for name in KMP}
CHECKSUMS = {".md5", ".sha1", ".sha256", ".sha512"}


def check_dependency(source, group, name, requested, version):
    if group == GROUP and (name not in EXPECTED or requested != version):
        raise ValueError(f"{source}: unexpected internal dependency {name}:{requested}")
    if group == "org.jetbrains.kotlin" and not re.fullmatch(r"\d+\.\d+\.\d+", requested or ""):
        raise ValueError(f"{source}: expected stable Kotlin, found {name}:{requested}")


def check_module(base, name, version):
    stem = f"{name}-{version}"
    pom = base / f"{stem}.pom"
    for dep in ET.parse(pom).iterfind(".//{*}dependency"):
        check_dependency(pom, dep.findtext("{*}groupId"), dep.findtext("{*}artifactId"),
                         dep.findtext("{*}version"), version)

    metadata = base / f"{stem}.module"
    variants = {v["name"]: v for v in json.loads(metadata.read_text())["variants"]}
    for variant in variants.values():
        for dep in variant.get("dependencies", []):
            check_dependency(metadata, dep["group"], dep["module"],
                             dep.get("version", {}).get("requires"), version)
        for file in variant.get("files", []):
            path = base / file["url"]
            if path.parent != base or sha256(path.read_bytes()).hexdigest() != file["sha256"]:
                raise ValueError(f"{metadata}: invalid file or checksum for {path}")
        if "available-at" in variant:
            link = variant["available-at"]
            check_dependency(metadata, link["group"], link["module"], link["version"], version)
            target = base.parents[1] / f"{name}-jvm" / version / f"{name}-jvm-{version}.module"
            if (link["group"] != GROUP or link["module"] != f"{name}-jvm"
                    or (base / link["url"]).resolve() != target.resolve() or not target.is_file()):
                raise ValueError(f"{metadata}: bad JVM link {link}")

    suffixes = ["-sources.jar", ".kar.xz" if name in KMP else ".jar"]
    for suffix in suffixes:
        if not (base / f"{stem}{suffix}").is_file():
            raise ValueError(f"Missing {base / (stem + suffix)}")
    if name in KMP and "available-at" not in variants["jvmApiElements-published"]:
        raise ValueError(f"{metadata}: missing JVM redirect")
    if name in MULTI:
        for target in ("js", "linuxX64"):
            files = variants[f"{target}ApiElements-published"]["files"]
            if [f["url"] for f in files] != [f"{stem}.kar.xz"]:
                raise ValueError(f"{metadata}: bad {target} archive {files}")


def verify(repo, version):
    root = repo / GROUP.replace(".", "/")
    expected = {root / name / version for name in EXPECTED}
    actual = {p.parent for p in repo.rglob("*") if p.is_file()
              and not p.name.startswith("maven-metadata.xml")}
    if actual != expected:
        raise ValueError(f"Missing {expected - actual}, unexpected {actual - expected}")

    bundle = repo.parent / "signed-publications.zip"
    count = size = 0
    with ZipFile(bundle, "w", ZIP_DEFLATED) as output:
        for base in sorted(expected):
            check_module(base, base.parent.name, version)
            files = {p for p in base.iterdir() if p.suffix not in CHECKSUMS}
            payload = {p for p in files if p.suffix != ".asc"}
            if files - payload != {Path(f"{p}.asc") for p in payload}:
                raise ValueError(f"{base}: missing or orphaned signatures")
            for path in sorted(payload):
                subprocess.run(["gpg", "--batch", "--quiet", "--verify", f"{path}.asc", path], check=True)
            for path in sorted(files):
                output.write(path, path.relative_to(repo))
                size += path.stat().st_size
            count += len(files)
            print(f"{base.parent.name}: {len(payload)} signed files")
    print(f"{len(expected)} coordinates, {count} files including signatures, "
          f"{size} bytes, {bundle.stat().st_size} bytes zipped (excluding checksums)")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), sys.argv[2])
