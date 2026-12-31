import sqlite3
import threading
from datetime import datetime

from backend.core.config import DB_PATH, SUPPORTED_CATEGORIES, ensure_platform_dirs

_LOCAL = threading.local()

_CREATE_RECORDS_TABLE = """
CREATE TABLE IF NOT EXISTS detection_records (
    recordId TEXT PRIMARY KEY,
    category TEXT NOT NULL DEFAULT 'bottle',
    imageName TEXT NOT NULL,
    detectedAt TEXT NOT NULL,
    predLabel TEXT NOT NULL CHECK (predLabel IN ('正常', '异常')),
    predScore REAL NOT NULL CHECK (predScore >= 0),
    threshold REAL NOT NULL CHECK (threshold >= 0 AND threshold <= 1),
    inferenceTime INTEGER NOT NULL CHECK (inferenceTime > 0),
    imagePath TEXT NOT NULL,
    artifactsPath TEXT NOT NULL,
    maskAreaRatio REAL,
    anomalyMapMin REAL,
    anomalyMapMax REAL,
    anomalyMapMean REAL,
    detectionMode TEXT NOT NULL DEFAULT 'official'
)
"""

_CREATE_SETTINGS_TABLE = """
CREATE TABLE IF NOT EXISTS system_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    anomalyThreshold REAL NOT NULL CHECK (anomalyThreshold >= 0 AND anomalyThreshold <= 1),
    thresholdSource TEXT NOT NULL,
    maxUploadSizeMb INTEGER NOT NULL CHECK (maxUploadSizeMb > 0),
    updatedAt TEXT NOT NULL
)
"""

_CREATE_CATEGORY_THRESHOLDS_TABLE = """
CREATE TABLE IF NOT EXISTS category_thresholds (
    category TEXT PRIMARY KEY CHECK (category IN ('bottle', 'capsule', 'metal_nut')),
    threshold REAL NOT NULL CHECK (threshold >= 0 AND threshold <= 1),
    thresholdSource TEXT NOT NULL,
    updatedAt TEXT NOT NULL
)
"""

_RECORD_COLUMNS = (
    "recordId", "category", "imageName", "detectedAt", "predLabel", "predScore",
    "threshold", "inferenceTime", "imagePath", "artifactsPath",
    "maskAreaRatio", "anomalyMapMin", "anomalyMapMax", "anomalyMapMean",
    "detectionMode",
)


def get_connection():
    conn = getattr(_LOCAL, "conn", None)
    if conn is None:
        ensure_platform_dirs()
        conn = sqlite3.connect(str(DB_PATH), timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        _LOCAL.conn = conn
    return conn


def init_database(default_threshold):
    conn = get_connection()
    conn.execute(_CREATE_RECORDS_TABLE)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_records_detectedAt "
        "ON detection_records (detectedAt DESC)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_records_predLabel "
        "ON detection_records (predLabel)"
    )

    conn.execute(_CREATE_SETTINGS_TABLE)
    conn.execute(_CREATE_CATEGORY_THRESHOLDS_TABLE)
    row = conn.execute(
        "SELECT COUNT(*) FROM system_settings WHERE id = 1"
    ).fetchone()
    if row[0] == 0:
        conn.execute(
            "INSERT INTO system_settings "
            "(id, anomalyThreshold, thresholdSource, maxUploadSizeMb, updatedAt) "
            "VALUES (1, ?, '自适应校准（P99）', 20, ?)",
            (default_threshold, datetime.now().isoformat(timespec="seconds")),
        )
    conn.commit()


def close_connection():
    conn = getattr(_LOCAL, "conn", None)
    if conn is not None:
        conn.close()
        _LOCAL.conn = None