import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings
from config.backup import archive_uploads, digest, validate_archive, verify_bundle


class BackupTests(SimpleTestCase):
    def test_upload_archive_preserves_binary_and_unicode_paths(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "uploads"
            source.mkdir()
            (source / "ছবি.bin").write_bytes(b"\x00\xff")
            archive_uploads(source, root / "upload.zip")
            self.assertEqual(validate_archive(root / "upload.zip"), 1)
            with ZipFile(root / "upload.zip") as archive:
                self.assertEqual(archive.read("ছবি.bin"), b"\x00\xff")

    def test_archive_rejects_parent_paths(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "bad.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("../outside", "bad")
            with self.assertRaises(CommandError):
                validate_archive(path)

    def test_bundle_detects_tampering(self):
        with TemporaryDirectory() as temp, override_settings(BASE_DIR=Path(temp)):
            bundle = Path(temp) / ".backups" / "test"
            bundle.mkdir(parents=True)
            (bundle / "database.dump").write_bytes(b"test")
            for name in ("media.zip", "private.zip"):
                archive_uploads(Path(temp) / "missing", bundle / name)
            manifest = {"version": 1, "status": "complete", "files": {
                name: digest(bundle / name) for name in ("database.dump", "media.zip", "private.zip")}}
            (bundle / "manifest.json").write_text(json.dumps(manifest))
            verify_bundle(bundle)
            (bundle / "database.dump").write_bytes(b"changed")
            with self.assertRaises(CommandError):
                verify_bundle(bundle)

    def test_restore_bundle_must_be_in_designated_directory(self):
        with TemporaryDirectory() as temp, override_settings(BASE_DIR=Path(temp)):
            with self.assertRaises(CommandError):
                verify_bundle(Path(temp) / "outside")
