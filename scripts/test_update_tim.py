import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import update_tim


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "tools").mkdir()
        self.version = "3.5.1.22172"
        self.url = self.make_url(self.version)
        self.new_version = "3.5.2.12345"
        self.new_url = self.make_url(self.new_version)
        self.old_hash = "A" * 64
        self.new_hash = "B" * 64
        self.spec = f'<package xmlns="urn:test"><metadata><version>{self.version}</version></metadata></package>'
        self.script = f"$url = '{self.url}'\r\n$url64 = $url\r\n$checksum = '{self.old_hash}';\r\n# Preserve this\r\n"
        (self.root / update_tim.NUSPEC).write_bytes(self.spec.encode())
        (self.root / update_tim.INSTALL).write_bytes(self.script.encode())

    @staticmethod
    def make_url(version):
        return f"https://qqdl.gtimg.cn/qqfile/qq/TIM/TIM{version.rsplit('.', 1)[0]}/TIM{version}.exe"

    def assert_unchanged(self):
        self.assertEqual((self.root / update_tim.NUSPEC).read_bytes(), self.spec.encode())
        self.assertEqual((self.root / update_tim.INSTALL).read_bytes(), self.script.encode())

    def test_official_url(self):
        self.assertEqual(update_tim.parse_download(self.url), self.version)
        for unsafe in [self.url.replace("qqdl.gtimg.cn", "evil.example"),
                       self.url.replace("https:", "http:"),
                       self.url + "?download=1",
                       self.url.replace("/TIM3.5.1/", "/TIM3.5.2/")]:
            with self.assertRaises(ValueError):
                update_tim.parse_download(unsafe)

    def test_no_update(self):
        with patch("update_tim.official_download", return_value=(self.version, self.url)), \
             patch("update_tim.download_and_verify") as verify:
            self.assertFalse(update_tim.run(self.root))
            verify.assert_not_called()
        self.assert_unchanged()

    def test_update_only_version_url_checksum(self):
        with patch("update_tim.official_download", return_value=(self.new_version, self.new_url)), \
             patch("update_tim.download_and_verify", return_value=self.new_hash) as verify:
            self.assertTrue(update_tim.run(self.root))
            verify.assert_called_once_with(self.new_url)
        self.assertEqual((self.root / update_tim.NUSPEC).read_bytes(),
                         self.spec.replace(self.version, self.new_version).encode())
        self.assertEqual((self.root / update_tim.INSTALL).read_bytes(),
                         self.script.replace(self.url, self.new_url).replace(self.old_hash, self.new_hash).encode())

    def test_signature_failure_leaves_package_unchanged(self):
        with patch("update_tim.official_download", return_value=(self.new_version, self.new_url)), \
             patch("update_tim.download_and_verify", side_effect=RuntimeError("signature failed")):
            with self.assertRaises(RuntimeError):
                update_tim.run(self.root)
        self.assert_unchanged()

    def test_downgrade_rejected(self):
        older = "3.4.0.10000"
        with patch("update_tim.official_download", return_value=(older, self.make_url(older))):
            with self.assertRaises(ValueError):
                update_tim.run(self.root)
        self.assert_unchanged()

    def test_check_only_has_no_writes(self):
        with patch("update_tim.official_download", return_value=(self.new_version, self.new_url)), \
             patch("update_tim.download_and_verify") as verify:
            self.assertTrue(update_tim.run(self.root, check_only=True))
            verify.assert_not_called()
        self.assert_unchanged()

    def test_verified_package_rejects_bad_hash(self):
        with patch("update_tim.official_download", return_value=(self.version, self.url)), \
             patch("update_tim.download_and_verify", return_value=self.new_hash):
            with self.assertRaises(ValueError):
                update_tim.run(self.root, verify_package=True)
        self.assert_unchanged()


if __name__ == "__main__":
    unittest.main()
