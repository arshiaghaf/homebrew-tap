"""Stable release version parsing shared by the Homebrew cask updaters."""

import datetime
import re

CANONICAL_VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"


def version_parts(version: str, *, legacy_minor_patch_below_100: bool = False) -> tuple[int, int, int]:
    """Parse legacy semver and canonical YYYY.MDD.N calendar versions.

    Numeric tuple ordering preserves existing semver ordering and sorts CalVer
    after the historical releases, without treating MDD as a semantic minor.
    """
    if not re.fullmatch(CANONICAL_VERSION, version):
        raise SystemExit("expected a stable numeric x.y.z version without leading zeros")
    major, minor, patch = map(int, version.split("."))
    if major >= 2026:
        if not 1 <= patch <= 99:
            raise SystemExit("calendar release sequence must be between 1 and 99")
        month, day = divmod(minor, 100)
        try:
            datetime.date(major, month, day)
        except ValueError as exc:
            raise SystemExit("calendar release must have a valid YYYY.MDD date") from exc
    elif legacy_minor_patch_below_100 and (minor >= 100 or patch >= 100):
        raise SystemExit("expected legacy x.y.z minor and patch below 100")
    return major, minor, patch


def tag_version(tag: str, *, legacy_minor_patch_below_100: bool = False) -> str:
    if not tag.startswith("v"):
        raise SystemExit("tag must look like v2026.1228.1 (or a historic stable vX.Y.Z)")
    version = tag[1:]
    version_parts(version, legacy_minor_patch_below_100=legacy_minor_patch_below_100)
    return version


def calendar_build(version: str) -> int:
    year, month_day, sequence = version_parts(version)
    if year < 2026:
        raise SystemExit("calendar build requested for a legacy release")
    month, day = divmod(month_day, 100)
    elapsed = (datetime.date(year, month, day) - datetime.date(2026, 1, 1)).days
    return 1_000_000 + elapsed * 100 + sequence
