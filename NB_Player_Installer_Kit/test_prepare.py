import struct
import tempfile
import unittest
from pathlib import Path
from prepare_installer import generate

def fake_pe(path, machine=0x8664):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = bytearray(128)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 60, 64)
    data[64:68] = b"PE\0\0"
    struct.pack_into("<H", data, 68, machine)
    path.write_bytes(data)

class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.dist = self.root/"dist"/"NBPlayer"
        self.out = self.root/"kit"
        self.bins = self.dist/"_internal"/"bin"
        for p in (self.dist/"NBPlayer.exe", self.bins/"ffmpeg.exe", self.bins/"libmpv-2.dll"):
            fake_pe(p)
    def test_complete_bundle(self):
        data = self.dist/"_internal"/"assets"/"name with spaces.png"
        data.parent.mkdir()
        data.write_bytes(b"asset")
        notices = self.root/"notices"
        notices.mkdir()
        (notices/"NOTICE.txt").write_text("test")
        self.assertEqual(generate(self.dist,self.out,notices),5)
        install = (self.out/"install-files.nsh").read_text(encoding="utf-8-sig")
        remove = (self.out/"uninstall-files.nsh").read_text(encoding="utf-8-sig")
        self.assertIn('name with spaces.png"', install)
        self.assertIn('Delete "$INSTDIR\\_internal\\assets\\name with spaces.png"', remove)
        self.assertIn('Third-party-notices\\NOTICE.txt"', remove)
        self.assertNotIn("RMDir /r", remove)
        self.assertEqual(install.count("  File "), 5)
        self.assertEqual(remove.count("  Delete "), 5)
        self.assertLess(remove.index('RMDir "$INSTDIR\\_internal\\bin"'),remove.index('RMDir "$INSTDIR\\_internal"'))
        self.assertIn('".mp4"',(self.out/"register-types.nsh").read_text(encoding="utf-8-sig"))
    def test_missing_engine(self):
        (self.bins/"ffmpeg.exe").unlink()
        with self.assertRaisesRegex(ValueError,"missing FFmpeg"):
            generate(self.dist,self.out)
    def test_wrong_architecture(self):
        fake_pe(self.bins/"ffmpeg.exe",0x14c)
        with self.assertRaisesRegex(ValueError,"x64"):
            generate(self.dist,self.out)
    def test_not_windows(self):
        (self.dist/"NBPlayer.exe").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError,"Not a Windows binary"):
            generate(self.dist,self.out)
    def test_duplicate_reserved(self):
        (self.dist/"Uninstall.exe").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError,"reserved"):
            generate(self.dist,self.out)
    def test_missing_build(self):
        (self.dist/"NBPlayer.exe").unlink()
        with self.assertRaisesRegex(ValueError,"build.bat"):
            generate(self.dist,self.out)

if __name__ == "__main__":
    unittest.main()
