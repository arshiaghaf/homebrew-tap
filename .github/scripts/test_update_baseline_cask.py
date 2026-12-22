import hashlib
import io
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch

import update_baseline_cask as updater

CASK = '''cask "baseline" do
  version "0.12.0"
  sha256 "{digest}"
  url "https://github.com/arshiaghaf/baseline/releases/download/v#{{version}}/Baseline-#{{version}}-unsigned.dmg"
end
'''.format(digest="a" * 64)


class CaskTests(unittest.TestCase):
    def test_transition_and_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "baseline.rb"
            path.write_text(CASK)
            updater.update_cask(path, "0.13.0", "b" * 64)
            result = path.read_text()
            self.assertIn('version "0.13.0"', result)
            self.assertIn('Baseline-#{version}.dmg', result)
            self.assertNotIn("-unsigned.dmg", result)
            updater.update_cask(path, "0.13.0", "b" * 64)
            self.assertEqual(path.read_text(), result)
            with self.assertRaises(SystemExit):
                updater.update_cask(path, "0.12.0", "a" * 64)
            self.assertEqual(path.read_text(), result)

    def test_self_updating_cask_declaration_survives_upgrade(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "baseline.rb"
            path.write_text(CASK.replace("\nend", "\n  auto_updates true\nend"))
            updater.update_cask(path, "0.13.1", "b" * 64)
            self.assertEqual(path.read_text().count("  auto_updates true\n"), 1)
            self.assertIn('version "0.13.1"', path.read_text())

    def test_release_verification(self):
        dmg = b"notarized fixture dmg"
        digest = hashlib.sha256(dmg).hexdigest()
        name = "Baseline-0.13.0.dmg"
        checksum = f"{digest}  {name}\n".encode()
        release = {
            "tag_name": "v0.13.0", "draft": False, "prerelease": False,
            "assets": [
                {"name": name, "size": len(dmg), "state": "uploaded", "digest": "sha256:" + digest},
                {"name": name + ".sha256", "size": len(checksum), "state": "uploaded",
                 "digest": "sha256:" + hashlib.sha256(checksum).hexdigest()},
                *[{"name": filename, "size": 1, "state": "uploaded"} for filename in
                  ("appcast.xml", "Baseline-0.13.0-arm64.zip", "Baseline-0.13.0-arm64.md")],
            ],
        }
        def check(data, payload=dmg, checksum_payload=checksum):
            with patch.object(updater, "request", side_effect=[
                io.BytesIO(json.dumps(data).encode()), io.BytesIO(payload), io.BytesIO(checksum_payload)
            ]):
                return updater.verified_release_digest("v0.13.0")
        self.assertEqual(check(release), digest)
        for changed in ({"draft": True}, {"prerelease": True}, {"tag_name": "v0.14.0"}, {"assets": []}, {"assets": release["assets"][:-1]}):
            with self.subTest(changed=changed), self.assertRaises(SystemExit):
                check({**release, **changed})
        with self.assertRaises(SystemExit):
            check(release, b"tampered")
        with self.assertRaises(SystemExit):
            check(release, checksum_payload=b"wrong")

    def test_legacy(self):
        self.assertEqual(updater.asset_filename("0.12.0"), "Baseline-0.12.0-unsigned.dmg")
        self.assertEqual(updater.asset_filename("0.12.1"), "Baseline-0.12.1.dmg")
        with self.assertRaises(SystemExit):
            updater.asset_filename("0.13.0-beta")


if __name__ == "__main__":
    unittest.main()
