import logging
import sqlite3
from datetime import datetime
from pathlib import Path

from backend.core.config import DB_DIR, DB_PATH
from backend.core.errors import ERR_DATABASE, raise_biz

logger = logging.getLogger(__name__)

_BACKUP_DIR = DB_DIR / "backups"


def _has_category_column(conn):
    columns = {
        row[1] for row in conn.execute("PRAGMA table_info(detection_records)")
    }
    return "category" in columns


def _has_detection_mode_column(conn):
    columns = {
        row[1] for row in conn.execute("PRAGMA table_info(detection_records)")
    }
    return "detectionMode" in columns


def _backup_database(conn):
    _BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = _BACKUP_DIR / f"app_db_pre_migration_{timestamp}.db"

    dest = sqlite3.connect(str(backup_path))
    with dest:
        conn.backup(dest)
    dest.close()

    verify = sqlite3.connect(str(backup_path))
    try:
        verify.execute("SELECT COUNT(*) FROM detection_records").fetchone()
        verify.execute("SELECT COUNT(*) FROM system_settings").fetchone()
    finally:
        verify.close()

    logger.info("迁移前备份完成并验证：%s", backup_path)
    return backup_path


def migrate_database():
    from backend.core.database import get_connection

    conn = get_connection()
    backup_path = None

    try:
        needs_backup = False
        if not _has_category_column(conn):
            needs_backup = True
        if not _has_detection_mode_column(conn):
            needs_backup = True

        if needs_backup:
            backup_path = _backup_database(conn)

        if not _has_category_column(conn):
            conn.execute(
                "ALTER TABLE detection_records "
                "ADD COLUMN category TEXT NOT NULL DEFAULT 'bottle'"
            )
            conn.commit()
            logger.info("detection_records 已追加 category 列（存量记录标注 bottle）")
        else:
            logger.info("category 列已存在，跳过迁移")

        if not _has_detection_mode_column(conn):
            record_count_before = conn.execute(
                "SELECT COUNT(*) FROM detection_records"
            ).fetchone()[0]
            conn.execute(
                "ALTER TABLE detection_records "
                "ADD COLUMN detectionMode TEXT NOT NULL DEFAULT 'official'"
            )
            conn.commit()
            record_count_after = conn.execute(
                "SELECT COUNT(*) FROM detection_records"
            ).fetchone()[0]
            legacy_modes = conn.execute(
                "SELECT COUNT(*) FROM detection_records "
                "WHERE detectionMode != 'official'"
            ).fetchone()[0]
            assert record_count_before == record_count_after
            assert legacy_modes == 0
            logger.info(
                "detection_records 已追加 detectionMode 列（存量 %d 条记录标注 official）",
                record_count_after,
            )
        else:
            logger.info("detectionMode 列已存在，跳过迁移")

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_records_category "
            "ON detection_records (category)"
        )

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_records_category "
            "ON detection_records (category)"
        )

        conn.execute(
            "CREATE TABLE IF NOT EXISTS category_thresholds ("
            "category TEXT PRIMARY KEY CHECK (category IN "
            "('bottle', 'capsule', 'metal_nut')), "
            "threshold REAL NOT NULL CHECK (threshold >= 0 AND threshold <= 1), "
            "thresholdSource TEXT NOT NULL, "
            "updatedAt TEXT NOT NULL)"
        )

        row = conn.execute(
            "SELECT category FROM category_thresholds WHERE category = 'bottle'"
        ).fetchone()
        if row is None:
            settings = conn.execute(
                "SELECT anomalyThreshold, thresholdSource FROM system_settings "
                "WHERE id = 1"
            ).fetchone()
            conn.execute(
                "INSERT INTO category_thresholds "
                "(category, threshold, thresholdSource, updatedAt) "
                "VALUES ('bottle', ?, ?, ?)",
                (
                    float(settings["anomalyThreshold"]),
                    settings["thresholdSource"],
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            logger.info(
                "category_thresholds 初始化：bottle = %s（%s，沿用存量设置）",
                settings["anomalyThreshold"], settings["thresholdSource"],
            )

        conn.commit()

        final_columns = {
            row[1] for row in conn.execute("PRAGMA table_info(detection_records)")
        }
        assert "category" in final_columns
        assert "detectionMode" in final_columns
        assert conn.execute(
            "SELECT COUNT(*) FROM category_thresholds WHERE category = 'bottle'"
        ).fetchone()[0] == 1

        return {"backupPath": str(backup_path) if backup_path else None}
    except (sqlite3.Error, AssertionError) as exc:
        logger.exception("数据库迁移失败：%s", exc)
        raise_biz(ERR_DATABASE)