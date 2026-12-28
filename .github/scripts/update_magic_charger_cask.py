#!/usr/bin/env python3
"""Update Magic Charger's cask from the latest verified stable GitHub release."""

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import tempfile
import plistlib
import urllib.request

REPOSITORY = "arshiaghaf/magic-charger"
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
CASK_URL = f"https://github.com/{REPOSITORY}/releases/download/v#{{version}}/Magic-Charger-#{{version}}.dmg"
ALIAS = "MagicCharger.dmg"


def request(url):
    # No credentials on public releases, even when GitHub redirects.
    return urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "arshiaghaf-homebrew-tap-updater"}),
        timeout=60,
    )


def version_parts(version):
    if not re.fullmatch(VERSION, version):
        raise SystemExit("expected stable x.y.z version")
    return tuple(map(int, version.split(".")))


def verify_apple_dmg(dmg, version):
    """Check Apple trust and the actual packaged application, without launching it."""
    def run(*command):
        return subprocess.run(command, check=True, capture_output=True, text=True).stdout

    run("/usr/bin/xcrun", "stapler", "validate", str(dmg))
    run("/usr/sbin/spctl", "--assess", "--type", "open", "--context", "context:primary-signature", str(dmg))
    with tempfile.TemporaryDirectory(prefix="magic-charger-check-") as directory:
        mount = pathlib.Path(directory) / "mount"
        mount.mkdir()
        run("/usr/bin/hdiutil", "attach", "-readonly", "-nobrowse", "-noautoopen", "-mountpoint", str(mount), str(dmg))
        try:
            app = mount / "Magic Charger.app"
            with (app / "Contents/Info.plist").open("rb") as file:
                info = plistlib.load(file)
            if (info.get("CFBundleIdentifier") != "co.arshia.magiccharger" or
                    info.get("CFBundleShortVersionString") != version or
                    info.get("CFBundleExecutable") != "MagicCharger" or
                    info.get("LSMinimumSystemVersion") != "14.0"):
                raise SystemExit("downloaded app identity, version or minimum OS mismatch")
            run("/usr/bin/codesign", "--verify", "--deep", "--strict", str(app))
            details = subprocess.run(
                ["/usr/bin/codesign", "-d", "--verbose=4", str(app)],
                check=True, capture_output=True, text=True,
            ).stderr.splitlines()
            if ("TeamIdentifier=QYB6GN2HTX" not in details or
                    not any(line.startswith("Authority=Developer ID Application: ") and
                            line.endswith("(QYB6GN2HTX)") for line in details)):
                raise SystemExit("unexpected app signing identity")
            run("/usr/sbin/spctl", "--assess", "--type", "execute", str(app))
            executable = app / "Contents/MacOS/MagicCharger"
            if run("/usr/bin/lipo", "-archs", str(executable)).split() != ["arm64"]:
                raise SystemExit("downloaded app is not ARM64-only")
        finally:
            run("/usr/bin/hdiutil", "detach", str(mount))


def verified_release_digest(tag):
    if not re.fullmatch("v" + VERSION, tag):
        raise SystemExit("expected stable vX.Y.Z tag")
    version = tag[1:]
    filename = f"Magic-Charger-{version}.dmg"
    with request(f"https://api.github.com/repos/{REPOSITORY}/releases/latest") as response:
        release = json.load(response)
    if release.get("tag_name") != tag or release.get("draft") is not False or release.get("prerelease") is not False:
        raise SystemExit("requested tag must be the latest published stable release")

    def asset(name):
        matches = [a for a in release["assets"] if a["name"] == name]
        if len(matches) != 1 or matches[0].get("state") != "uploaded" or not matches[0].get("size"):
            raise SystemExit(f"missing or incomplete asset: {name}")
        return matches[0]

    def verified_download(name, url, destination=None):
        item = asset(name)
        digest = hashlib.sha256()
        length = 0
        with request(url) as response:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                length += len(chunk)
                if destination is not None:
                    destination.write(chunk)
        fingerprint = digest.hexdigest()
        if item.get("digest") != f"sha256:{fingerprint}" or length != item["size"]:
            raise SystemExit(f"download bytes do not match GitHub release asset: {name}")
        return fingerprint

    asset("appcast.xml")
    base = f"https://github.com/{REPOSITORY}/releases/download/{tag}/"
    with tempfile.TemporaryDirectory(prefix="magic-charger-release-") as directory:
        dmg_path = pathlib.Path(directory) / filename
        with dmg_path.open("wb") as file:
            digest = verified_download(filename, base + filename, destination=file)
        verify_apple_dmg(dmg_path, version)
    alias_digest = verified_download(ALIAS, f"https://github.com/{REPOSITORY}/releases/latest/download/{ALIAS}")
    if alias_digest != digest:
        raise SystemExit("latest download alias does not match the versioned DMG")
    checksum_asset = asset("SHA256SUMS")
    with request(base + "SHA256SUMS") as response:
        checksums = response.read(16 * 1024 + 1)
    if (len(checksums) > 16 * 1024 or len(checksums) != checksum_asset["size"] or
            checksum_asset.get("digest") != "sha256:" + hashlib.sha256(checksums).hexdigest()):
        raise SystemExit("checksum manifest does not match the release asset")
    for name in (filename, ALIAS):
        matches = [line for line in checksums.splitlines() if line.endswith(b"  " + name.encode())]
        if matches != [f"{digest}  {name}".encode()]:
            raise SystemExit(f"checksum manifest does not match {name}")
    # Recheck the pointer after the downloads to avoid racing a new stable release.
    with request(f"https://api.github.com/repos/{REPOSITORY}/releases/latest") as response:
        if json.load(response).get("tag_name") != tag:
            raise SystemExit("latest stable release changed during verification")
    return digest


def update_cask(path, version, digest):
    text = path.read_text()
    versions = re.findall(r'^  version "([^"]+)"$', text, flags=re.MULTILINE)
    hashes = re.findall(r'^  sha256 "([0-9a-f]{64})"$', text, flags=re.MULTILINE)
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise SystemExit("invalid DMG checksum")
    if (not text.startswith('cask "magic-charger" do\n') or
            text.splitlines().count(f'  url "{CASK_URL}"') != 1 or
            len(versions) != 1 or len(hashes) != 1):
        raise SystemExit("invalid Magic Charger version-pinned cask")
    current, incoming = version_parts(versions[0]), version_parts(version)
    if current > incoming:
        raise SystemExit("refusing to roll the cask back")
    if current == incoming and hashes[0] != digest:
        raise SystemExit("refusing to replace the checksum of an existing release version")
    result = text.replace(f'  version "{versions[0]}"\n', f'  version "{version}"\n', 1)
    result = result.replace(f'  sha256 "{hashes[0]}"\n', f'  sha256 "{digest}"\n', 1)
    if result != text:
        path.write_text(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()
    tag = args.tag.strip()
    if not re.fullmatch("v" + VERSION, tag):
        raise SystemExit("tag must look like v0.1.0")
    path = pathlib.Path("Casks/magic-charger.rb")
    if not path.exists():
        raise SystemExit("first cask must be installed in the tap from a verified release")
    digest = verified_release_digest(tag)
    update_cask(path, tag[1:], digest)
    print(f"{digest}  Magic-Charger-{tag[1:]}.dmg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
