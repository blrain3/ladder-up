import json
import sqlite3
import tarfile
from contextlib import closing
from re import escape

import pytest
from sqlalchemy import insert, update

from app.models import Attachment, Member
from app.models.base import local_time
from bin.backup import create_backup, main, sha256
from bin.restore_check import restore_check


def test_backup_and_restore(database_url, engine, tmp_path, migration_head):
    uploads = tmp_path / "uploads"
    relative = "2026/11/photo.png"
    photo = uploads / relative
    photo.parent.mkdir(parents=True)
    photo.write_bytes(b"fixture")
    now = local_time()
    with engine.begin() as connection:
        member_id = connection.execute(insert(Member).returning(Member.id), {
            "student_no": "test0001", "name": "测试会员", "password_hash": "fixture",
            "member_type": "正式会员", "member_status": "正式会员", "created_at": now, "updated_at": now,
        }).scalar_one()
        attachment_id = connection.execute(insert(Attachment).returning(Attachment.id), {
            "object_key": relative, "owner_member_id": member_id, "biz_type": "member_photo",
            "biz_id": member_id, "mime": "image/png", "byte_size": photo.stat().st_size,
            "sha256": sha256(photo), "created_at": now,
        }).scalar_one()
        connection.execute(update(Member).where(Member.id == member_id).values(
            photo_attachment_id=attachment_id
        ))

    archive = create_backup(database_url, uploads, tmp_path / "backups")
    with tarfile.open(archive, "r:gz") as bundle:
        with bundle.extractfile("manifest.json") as stream:
            manifest = json.load(stream)
        assert manifest["migration"] == migration_head
        assert manifest["files"] == [{"path": f"uploads/{relative}", "sha256": sha256(photo)}]
        database = manifest["database"]
        snapshot_path = archive.parent / database["path"]
        assert sha256(snapshot_path) == database["sha256"]
        with closing(sqlite3.connect(snapshot_path)) as snapshot:
            assert snapshot.execute("SELECT version_num FROM alembic_version").fetchall() == [
                (manifest["migration"],)
            ]
    assert restore_check(archive) == manifest["file_count"] == 1


@pytest.fixture
def moved_uploads(database_url, engine, tmp_path, monkeypatch):
    uploads = tmp_path / "moved-uploads"
    relative = "2026/11/photo.png"
    photo = uploads / relative
    photo.parent.mkdir(parents=True)
    photo.write_bytes(b"fixture")
    now = local_time()
    with engine.begin() as connection:
        member_id = connection.execute(insert(Member).returning(Member.id), {
            "student_no": "test0001", "name": "测试会员", "password_hash": "fixture",
            "member_type": "正式会员", "member_status": "正式会员", "created_at": now, "updated_at": now,
        }).scalar_one()
        connection.execute(insert(Attachment), {
            "object_key": f"data/uploads/{relative}", "owner_member_id": member_id, "biz_type": "member_photo",
            "biz_id": member_id, "mime": "image/png", "byte_size": photo.stat().st_size,
            "sha256": sha256(photo), "created_at": now,
        })
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("UPLOADS_DIR", str(uploads))
    return uploads, relative


def test_main_backs_up_configured_uploads(moved_uploads):
    uploads, relative = moved_uploads
    archive = main()
    with tarfile.open(archive, "r:gz") as bundle:
        assert f"uploads/{relative}" in bundle.getnames()
        with bundle.extractfile("manifest.json") as stream:
            manifest = json.load(stream)
    assert manifest["uploads_dir"] == str(uploads.resolve())
    assert manifest["scanned_file_count"] == len(manifest["files"]) == 1


def test_main_fails_when_configured_uploads_are_missing(moved_uploads, tmp_path, monkeypatch):
    missing_uploads = tmp_path / "missing-uploads"
    monkeypatch.setenv("UPLOADS_DIR", str(missing_uploads))
    with pytest.raises(ValueError, match=escape(str(missing_uploads))) as error:
        main()
    assert "1 条附件记录" in str(error.value)
