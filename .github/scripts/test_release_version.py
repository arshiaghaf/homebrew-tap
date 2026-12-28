import unittest

from release_version import tag_version, version_parts


class ReleaseVersionTests(unittest.TestCase):
    def test_legacy_and_calendar_versions_sort(self):
        versions = ["0.1.0", "0.13.3", "2026.1228.1", "2026.1228.2",
                    "2026.1231.99", "2027.104.1", "2028.229.1", "2028.1231.1"]
        self.assertEqual(sorted(versions, key=version_parts), versions)
        for version in versions:
            self.assertEqual(tag_version("v" + version), version)

    def test_invalid_dates_sequences_and_format(self):
        for version in ("2027.229.1", "2026.431.1", "2026.1301.1", "2026.100.1",
                        "2026.0104.1", "2026.1228.0", "2026.1228.100", "2026.1228.01",
                        "2026.1228.1-rc", "2026.1228.1+build", "10000.104.1",
                        "0.01.0", "0.1", "0.1.0\n"):
            with self.subTest(version=version), self.assertRaises(SystemExit):
                version_parts(version)
        with self.assertRaises(SystemExit):
            tag_version("2026.1228.1")

    def test_preserve_baseline_legacy_guard(self):
        self.assertEqual(version_parts("0.99.99", legacy_minor_patch_below_100=True), (0, 99, 99))
        self.assertEqual(version_parts("2026.1228.1", legacy_minor_patch_below_100=True), (2026, 1228, 1))
        for version in ("0.100.1", "0.1.100"):
            with self.assertRaises(SystemExit):
                version_parts(version, legacy_minor_patch_below_100=True)

class UpdaterTransitionTests(unittest.TestCase):
    def test_baseline_semver_to_calendar_and_year_rollover(self):
        import pathlib
        import tempfile
        import update_baseline_cask as baseline

        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "baseline.rb"
            path.write_text('cask "baseline" do\n  version "0.13.3"\n  sha256 "' + "a" * 64 +
                            '"\n  url "https://github.com/arshiaghaf/baseline/releases/download/v#{version}/Baseline-#{version}.dmg"\nend\n')
            for version in ("2026.1228.1", "2026.1228.2", "2027.104.1"):
                baseline.update_cask(path, version, "b" * 64)
                self.assertIn(f'version "{version}"', path.read_text())
                self.assertEqual(baseline.asset_filename(version), f"Baseline-{version}.dmg")
            final = path.read_text()
            for version in ("0.13.4", "2026.1231.1", "2027.230.1"):
                with self.assertRaises(SystemExit):
                    baseline.update_cask(path, version, "c" * 64)
                self.assertEqual(path.read_text(), final)

    def test_magic_semver_to_calendar_and_year_rollover(self):
        import pathlib
        import tempfile
        import update_magic_charger_cask as magic

        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "magic-charger.rb"
            path.write_text('cask "magic-charger" do\n  version "0.1.0"\n  sha256 "' + "a" * 64 +
                            f'"\n  url "{magic.CASK_URL}"\nend\n')
            for version in ("2026.1228.1", "2026.1228.2", "2027.104.1"):
                magic.update_cask(path, version, "b" * 64)
                self.assertIn(f'version "{version}"', path.read_text())
            final = path.read_text()
            for version in ("0.1.1", "2026.1231.1", "2027.230.1"):
                with self.assertRaises(SystemExit):
                    magic.update_cask(path, version, "c" * 64)
                self.assertEqual(path.read_text(), final)

    def test_invalid_requested_tag_is_rejected_without_network(self):
        from unittest.mock import patch
        import update_baseline_cask as baseline
        import update_magic_charger_cask as magic

        for updater in (baseline, magic):
            with self.subTest(updater=updater.__name__), patch.object(updater, "request") as request:
                with self.assertRaises(SystemExit):
                    updater.verified_release_digest("v2026.229.1")
                request.assert_not_called()


class CalendarBuildTests(unittest.TestCase):
    def test_known_builds_and_boundaries(self):
        from release_version import calendar_build
        self.assertEqual(calendar_build("2026.101.1"), 1000001)
        self.assertEqual(calendar_build("2026.1228.2"), 1036102)
        self.assertLess(calendar_build("2026.1231.99"), calendar_build("2027.101.1"))
        self.assertLess(calendar_build("2028.228.99"), calendar_build("2028.229.1"))
        with self.assertRaises(SystemExit):
            calendar_build("0.1.0")

    def test_magic_plist_build_matches_exact_version(self):
        from update_magic_charger_cask import verify_app_info
        for version, build in (("0.1.0", "1"), ("2026.1228.2", "1036102"), ("2027.104.1", "1036801")):
            info = {"CFBundleIdentifier": "co.arshia.magiccharger",
                    "CFBundleShortVersionString": version, "CFBundleVersion": build,
                    "CFBundleExecutable": "MagicCharger", "LSMinimumSystemVersion": "14.0"}
            verify_app_info(info, version)
            for bad_build in (None, "0", str(int(build) + 1)):
                with self.subTest(version=version, bad_build=bad_build), self.assertRaises(SystemExit):
                    verify_app_info({**info, "CFBundleVersion": bad_build}, version)
