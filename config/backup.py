"""Local PostgreSQL backup/rehearsal helpers. Never restore over the source."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import uuid
from zipfile import ZipFile, ZIP_DEFLATED

import psycopg
from psycopg import sql
from django.conf import settings
from django.core.management.base import CommandError
from django.utils import timezone


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def database_options():
    db = settings.DATABASES["default"]
    if db["ENGINE"] != "django.db.backends.postgresql":
        raise CommandError("This backup tool requires PostgreSQL.")
    return dict(dbname=db["NAME"], user=db["USER"], password=db["PASSWORD"],
                host=db["HOST"], port=db["PORT"], connect_timeout=10)


def run_pg(tool, args, options):
    executable = shutil.which(tool)
    if not executable:
        raise CommandError(f"Install {tool} and add it to PATH.")
    env = dict(os.environ, PGDATABASE=str(options["dbname"]), PGUSER=options["user"],
               PGPASSWORD=options["password"], PGHOST=options["host"], PGPORT=str(options["port"]),
               PGCONNECT_TIMEOUT="10")
    result = subprocess.run([executable, *args], env=env, capture_output=True, timeout=600)
    if result.returncode:
        # Raw tool output can contain private identifiers; do not print it.
        raise CommandError(f"{tool} failed; check database permissions and tool/server versions.")


def row_counts(connection):
    tables = connection.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename").fetchall()
    return {table: connection.execute(sql.SQL("SELECT COUNT(*) FROM public.{}").format(sql.Identifier(table))).fetchone()[0]
            for (table,) in tables}


def archive_uploads(source, output):
    source = Path(source).resolve()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        if not source.exists():
            return
        for path in sorted(source.rglob("*")):
            if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()) or not path.resolve().is_relative_to(source):
                raise CommandError("Upload backup refuses links or paths outside its source directory.")
            if path.is_file():
                archive.write(path, path.relative_to(source).as_posix())


def validate_archive(path):
    with ZipFile(path) as archive:
        for item in archive.infolist():
            name = PurePosixPath(item.filename)
            if name.is_absolute() or ".." in name.parts or "\\" in item.filename or ":" in item.filename:
                raise CommandError("Unsafe path in upload archive.")
        if archive.testzip() is not None:
            raise CommandError("Upload archive failed its integrity check.")
        return len(archive.infolist())


def create_bundle():
    options = database_options()
    root = settings.BASE_DIR / ".backups"
    root.mkdir(mode=0o700, exist_ok=True)
    bundle = root / (timezone.now().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8])
    bundle.mkdir(mode=0o700)
    manifest = {"version": 1, "created": timezone.now().isoformat(), "status": "incomplete"}
    try:
        with psycopg.connect(**options) as connection:
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            snapshot = connection.execute("SELECT pg_export_snapshot()").fetchone()[0]
            manifest["rows"] = row_counts(connection)
            run_pg("pg_dump", ["--format=custom", "--no-owner", "--no-acl", f"--snapshot={snapshot}",
                               "--file", str(bundle / "database.dump")], options)
        archive_uploads(settings.MEDIA_ROOT, bundle / "media.zip")
        archive_uploads(settings.BASE_DIR / "private", bundle / "private.zip")
        manifest["files"] = {name: digest(bundle / name) for name in ("database.dump", "media.zip", "private.zip")}
        manifest["status"] = "complete"
    finally:
        (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return bundle


def verify_bundle(bundle):
    bundle = Path(bundle).resolve()
    # Rehearsal accepts only local bundles in the designated, Git-ignored root.
    if bundle.parent != (settings.BASE_DIR / ".backups").resolve():
        raise CommandError("Choose a bundle directly inside the local .backups directory.")
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("version") != 1 or manifest.get("status") != "complete":
        raise CommandError("Backup is incomplete or has an unsupported format.")
    for name in ("database.dump", "media.zip", "private.zip"):
        if (bundle / name).is_symlink() or digest(bundle / name) != manifest.get("files", {}).get(name):
            raise CommandError(f"Backup checksum failed: {name}")
    for name in ("media.zip", "private.zip"):
        validate_archive(bundle / name)
    return manifest


def rehearse(bundle):
    manifest = verify_bundle(bundle)
    options = database_options()
    if options["host"] not in ("127.0.0.1", "localhost", "::1"):
        raise CommandError("Restore rehearsal is restricted to a local PostgreSQL server.")
    target = "bd_restore_" + uuid.uuid4().hex
    admin_options = {**options, "dbname": "postgres"}
    created = False
    with psycopg.connect(**admin_options, autocommit=True) as admin:
        try:
            admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(target)))
            created = True
            run_pg("pg_restore", ["--no-owner", "--no-acl", "--exit-on-error", "--dbname", target,
                                  str(Path(bundle).resolve() / "database.dump")], {**options, "dbname": target})
            with psycopg.connect(**{**options, "dbname": target}) as restored:
                counts = row_counts(restored)
            if counts != manifest["rows"]:
                raise CommandError("Restored table counts differ from the exported snapshot.")
        finally:
            if created:
                # This identifier is generated here, never supplied by the caller.
                admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(target)))
    return len(manifest["rows"])
