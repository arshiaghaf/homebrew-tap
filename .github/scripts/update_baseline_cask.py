#!/usr/bin/env python3
"""Update the Baseline cask for the verified latest stable GitHub release."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import urllib.request


BASELINE_REPOSITORY = "arshiaghaf/baseline"
USER_AGENT = "arshiaghaf-homebrew-tap-updater"
CONTRACT = json.loads(pathlib.Path(__file__).with_name("baseline-release-contract.json").read_text())
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]?)\.(?:0|[1-9][0-9]?)"


def request(url: str):
    # Public download; never forward the tap's write token through redirects.
    return urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=60
    )


def sha256(url: str) -> str:
    digest = hashlib.sha256()
    with request(url) as response:
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def version_parts(version: str) -> tuple[int, ...]:
    if not re.fullmatch(VERSION, version):
        raise SystemExit("expected a stable x.y.z version with minor and patch below 100")
    return tuple(map(int, version.split(".")))


def asset_filename(version: str) -> str:
    if version_parts(version) <= version_parts(CONTRACT["legacyLastVersion"]):
        return f"Baseline-{version}-unsigned.dmg"
    return CONTRACT["notarizedDMG"].format(version=version)


def verified_release_digest(tag: str) -> str:
    version = tag[1:]
    artifact = asset_filename(version)
    with request(f"https://api.github.com/repos/{BASELINE_REPOSITORY}/releases/latest") as response:
        release = json.load(response)
    if release.get("tag_name") != tag or release.get("draft") is not False or release.get("prerelease") is not False:
        raise SystemExit("requested tag must be the latest published stable release")

    def asset(name: str):
        matches = [a for a in release["assets"] if a["name"] == name]
        if len(matches) != 1 or matches[0].get("state") != "uploaded" or not matches[0].get("size"):
            raise SystemExit(f"missing or incomplete asset: {name}")
        return matches[0]

    dmg = asset(artifact)
    checksum = asset(artifact + ".sha256")
    if version_parts(version) >= (0, 11, 0):
        for name in ("appcast.xml", f"Baseline-{version}-arm64.zip", f"Baseline-{version}-arm64.md"):
            asset(name)
    url = f"https://github.com/{BASELINE_REPOSITORY}/releases/download/{tag}/{artifact}"
    digest = sha256(url)
    if dmg.get("digest") != f"sha256:{digest}":
        raise SystemExit("DMG bytes do not match the GitHub release asset digest")
    with request(url + ".sha256") as response:
        checksum_bytes = response.read(1025)
    if checksum_bytes != f"{digest}  {artifact}\n".encode():
        raise SystemExit("DMG checksum file does not match the download")
    if checksum.get("digest") != f"sha256:{hashlib.sha256(checksum_bytes).hexdigest()}":
        raise SystemExit("checksum file does not match the GitHub release asset digest")
    return digest


def replace_once(text: str, pattern: str, replacement: str, description: str) -> str:
    matches = re.findall(pattern, text, flags=re.MULTILINE)
    if len(matches) != 1:
        raise SystemExit(f"expected exactly one {description}, found {len(matches)}")
    return re.sub(pattern, replacement, text, count=1, flags=re.MULTILINE)


def update_cask(path: pathlib.Path, version: str, digest: str) -> None:
    text = path.read_text()
    current = re.search(r'^\s*version\s+"([^"]+)"$', text, flags=re.MULTILINE)
    if not current or version_parts(current[1]) > version_parts(version):
        raise SystemExit("refusing to roll the cask back")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise SystemExit("invalid DMG checksum")
    text = replace_once(text, r'^(\s*version\s+")[^"]+(")', rf"\g<1>{version}\2", "version")
    text = replace_once(
        text, r'^(\s*sha256\s+)(?::no_check|"[0-9a-f]{64}")', rf'\g<1>"{digest}"', "sha256"
    )
    filename = asset_filename(version).replace(version, "#{version}")
    text = replace_once(
        text,
        r'^(\s*url "https://github\.com/arshiaghaf/baseline/releases/download/v#\{version\}/)Baseline-#\{version\}(?:-unsigned)?\.dmg"$',
        rf'\g<1>{filename}"',
        "Baseline release URL",
    )
    path.write_text(text)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True, help="Release tag, e.g. v0.13.0")
    args = parser.parse_args()

    tag = args.tag.strip()
    if not re.fullmatch("v" + VERSION, tag):
        raise SystemExit("tag must look like v0.13.0")
    version = tag[1:]
    path = pathlib.Path("Casks/baseline.rb")
    if not path.exists():
        raise SystemExit(f"{path} does not exist")
    digest = verified_release_digest(tag)
    update_cask(path, version, digest)
    print(f"{digest}  {asset_filename(version)}")
    print(f"updated {path} to {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
