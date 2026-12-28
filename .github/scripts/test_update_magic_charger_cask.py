import hashlib
import io
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch

import update_magic_charger_cask as updater


class CaskTests(unittest.TestCase):
    def test_pinned_cask_retry_and_downgrade(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "magic-charger.rb"
            path.write_text(f'cask "magic-charger" do\n  version "0.1.0"\n  sha256 "{"a" * 64}"\n  url "{updater.CASK_URL}"\n  auto_updates true\nend\n')
            original = path.read_text()
            for version, digest in [("0.0.9", "b" * 64), ("0.1.0", "b" * 64), ("0.2.0", "bad"), ("0.2.0-rc", "b" * 64)]:
                with self.assertRaises(SystemExit):
                    updater.update_cask(path, version, digest)
                self.assertEqual(path.read_text(), original)
            updater.update_cask(path, "0.2.0", "b" * 64)
            result = path.read_text()
            self.assertIn('version "0.2.0"', result)
            self.assertIn('  auto_updates true\n', result)
            updater.update_cask(path, "0.2.0", "b" * 64)
            self.assertEqual(path.read_text(), result)
            path.write_text(result.replace(updater.CASK_URL, "https://wrong.test"))
            with self.assertRaises(SystemExit):
                updater.update_cask(path, "0.2.1", "c" * 64)

    def test_release_verification(self):
        dmg = b"notarized DMG fixture"
        digest = hashlib.sha256(dmg).hexdigest()
        name = "Magic-Charger-0.1.0.dmg"
        checksum = f"{digest}  {name}\n{digest}  MagicCharger.dmg\n".encode()

        def asset(name, content):
            return {"name": name, "size": len(content), "state": "uploaded",
                    "digest": "sha256:" + hashlib.sha256(content).hexdigest()}

        release = {
            "tag_name": "v0.1.0", "draft": False, "prerelease": False,
            "assets": [asset(name, dmg), asset("MagicCharger.dmg", dmg),
                       asset("appcast.xml", b"feed"), asset("SHA256SUMS", checksum)],
        }

        def check(data=release, payload=dmg, alias=dmg, manifest=checksum, recheck=release):
            with patch.object(updater, "verify_apple_dmg") as verify, patch.object(updater, "request", side_effect=[
                io.BytesIO(json.dumps(data).encode()), io.BytesIO(payload),
                io.BytesIO(alias), io.BytesIO(manifest), io.BytesIO(json.dumps(recheck).encode())
            ]):
                result = updater.verified_release_digest("v0.1.0")
                verify.assert_called_once()
                self.assertEqual(verify.call_args.args[1], "0.1.0")
                return result

        self.assertEqual(check(), digest)
        for changed in ({"draft": True}, {"prerelease": True}, {"tag_name": "v0.1.1"},
                        {"assets": []}, {"assets": release["assets"][:-1]}):
            with self.subTest(changed=changed), self.assertRaises(SystemExit):
                check({**release, **changed})
        for kwargs in ({"payload": b"tampered"}, {"alias": b"tampered"},
                       {"manifest": b"bad"}, {"recheck": {"tag_name": "v0.2.0"}}):
            with self.subTest(kwargs=kwargs), self.assertRaises(SystemExit):
                check(**kwargs)
        # Asset digest is valid for the different alias, but not identical to the versioned bytes.
        altered = b"legit differing asset"
        with self.assertRaises(SystemExit):
            check({**release, "assets": [asset(name, dmg), asset("MagicCharger.dmg", altered),
                                         *release["assets"][2:]]}, alias=altered)
        with self.assertRaises(SystemExit):
            updater.verified_release_digest("v0.1.0-beta")

    def test_failed_apple_verification_blocks_updates(self):
        dmg = b"untrusted DMG"
        digest = hashlib.sha256(dmg).hexdigest()
        release = {"tag_name": "v0.1.0", "draft": False, "prerelease": False,
                   "assets": [{"name": "appcast.xml", "size": 1, "state": "uploaded"},
                              {"name": "Magic-Charger-0.1.0.dmg", "size": len(dmg),
                               "state": "uploaded", "digest": "sha256:" + digest}]}
        with patch.object(updater, "request", side_effect=[
            io.BytesIO(json.dumps(release).encode()), io.BytesIO(dmg)
        ]), patch.object(updater, "verify_apple_dmg", side_effect=SystemExit("invalid Apple signature")):
            with self.assertRaisesRegex(SystemExit, "invalid Apple signature"):
                updater.verified_release_digest("v0.1.0")
