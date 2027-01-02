import importlib.util
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('companion_build', ROOT / 'scripts/build.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
spec = importlib.util.spec_from_file_location('voice_build', ROOT / 'android/voice-search/build.py')
voice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)


class PackageTests(unittest.TestCase):
    def test_install_docs_match_the_checked_out_package_versions(self):
        readme = (ROOT / 'README.md').read_text()
        for path in (ROOT / 'addons').glob('*/addon.xml'):
            addon = ET.parse(path).getroot()
            self.assertIn(f"`{addon.get('id')}` {addon.get('version')}", readme)
            if addon.get('id') == 'script.bingie.companion':
                self.assertIn(f"dist/{addon.get('id')}-{addon.get('version')}.zip", readme)
        apk = f'kodivoice-{voice.version_name()}.apk'
        self.assertIn(f'output/voice-search/{apk}', readme)
        # A development build can be newer than the last published release.
        version, = re.findall(r'/releases/tag/v([0-9.]+)\)', readme)
        self.assertIn(f"`script.bingie.companion` {version} | [Kodi ZIP]", readme)
        base = f'https://github.com/glasgowm148/bingie-companion/releases/download/v{version}/'
        self.assertIn(base + apk, readme)
        for path in (ROOT / 'addons').glob('*/addon.xml'):
            addon = ET.parse(path).getroot()
            package = addon.get('id')
            published = version if package == 'script.bingie.companion' else addon.get('version')
            self.assertIn(base + f"{package}-{published}.zip", readme)

    def test_signing_does_not_replace_a_missing_private_key(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path / 'kodivoice.pass').write_text('synthetic')
            with self.assertRaisesRegex(SystemExit, 'Incomplete signing'):
                voice.keystore('unused', path)
            self.assertFalse((path / 'kodivoice.jks').exists())

    @unittest.skipUnless(os.name == 'posix', 'POSIX permissions')
    def test_declines_shared_signing_dir_without_changing_permissions(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            path.chmod(0o755)
            with self.assertRaisesRegex(SystemExit, 'private signing directory'):
                voice.keystore('unused', path)
            self.assertEqual(path.stat().st_mode & 0o777, 0o755)

    @unittest.skipUnless(os.name == 'posix', 'POSIX permissions')
    def test_existing_owner_only_key_pair_in_legacy_directory_still_works(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            pair = (path / 'kodivoice.jks', path / 'kodivoice.pass')
            for f in pair:
                f.write_text('synthetic')
                f.chmod(0o600)
            path.chmod(0o755)
            self.assertEqual(voice.keystore('unused', path), pair)
            self.assertEqual(path.stat().st_mode & 0o777, 0o755)
            pair[1].chmod(0o644)
            with self.assertRaisesRegex(SystemExit, 'must be private'):
                voice.keystore('unused', path)

    def test_failed_key_generation_leaves_no_partial_pair(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            with self.assertRaises(FileNotFoundError):
                voice.keystore(path / 'missing-keytool', path)
            self.assertEqual(list(path.iterdir()), [])

    def test_packages_are_reproducible_and_exclude_user_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            for folder in (ROOT / 'addons').iterdir():
                if not folder.is_dir():
                    continue
                a = builder.build(folder.name, Path(tmp) / 'a')
                b = builder.build(folder.name, Path(tmp) / 'b')
                self.assertEqual(a.read_bytes(), b.read_bytes())
                with ZipFile(a) as z:
                    self.assertIn(folder.name + '/LICENSE', z.namelist())
                    self.assertFalse(any('/addon_data/' in n or '/userdata/' in n or n.endswith(
                        ('.jks', '.pass', '.db', '.log')) for n in z.namelist()))

    def test_voice_app_id_and_signer_storage_are_separate_from_existing_installation(self):
        text = (ROOT / 'android/voice-search/AndroidManifest.xml').read_text()
        self.assertIn('package="io.github.glasgowm148.kodivoice"', text)
        self.assertIn('android:allowBackup="false"', text)
        self.assertIn('android:permission="android.permission.DUMP"', text)
        self.assertNotIn('com.household', text)
        source = (ROOT / 'android/voice-search/build.py').read_text()
        self.assertIn('.local/share/bingie-companion/signing', source)


if __name__ == '__main__':
    unittest.main()
