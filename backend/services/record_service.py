import sqlite3

from backend.core.config import SUPPORTED_CATEGORIES
from backend.core.database import _RECORD_COLUMNS, get_connection
from backend.core.errors import (
    ERR_CATEGORY_INVALID,
    ERR_DATABASE,
    ERR_RECORD_NOT_FOUND,
    ERR_STORAGE_FAILED,
    raise_biz,
)

_LABEL_MAP = {"all": None, "normal": "正常", "anomaly": "异常"}


def validate_category_filter(category):
    if category != "all" and category not in SUPPORTED_CATEGORIES:
        raise_biz(ERR_CATEGORY_INVALID)


def _row_to_dict(row):
    return {key: row[key] for key in _RECORD_COLUMNS}


def insert_record(record):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO detection_records "
            "(recordId, category, imageName, detectedAt, predLabel, predScore, "
            "threshold, inferenceTime, imagePath, artifactsPath, "
            "maskAreaRatio, anomalyMapMin, anomalyMapMax, anomalyMapMean, "
            "detectionMode) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                record["recordId"], record["category"], record["imageName"],
                record["detectedAt"], record["predLabel"], record["predScore"],
                record["threshold"], record["inferenceTime"], record["imagePath"],
                record["artifactsPath"], record["maskAreaRatio"],
                record["anomalyMapMin"], record["anomalyMapMax"],
                record["anomalyMapMean"], record.get("detectionMode", "official"),
            ),
        )
        conn.commit()
    except sqlite3.Error:
        raise_biz(ERR_STORAGE_FAILED)


def get_records(page, page_size, label="all", category="all", start_time=None, end_time=None):
    conn = get_connection()
    conditions = []
    params = []

    label_value = _LABEL_MAP.get(label)
    if label_value is not None:
        conditions.append("predLabel = ?")
        params.append(label_value)

    if category != "all":
        conditions.append("category = ?")
        params.append(category)

    if start_time:
        conditions.append("detectedAt >= ?")
        params.append(start_time)
    if end_time:
        conditions.append("detectedAt <= ?")
        params.append(end_time)

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    try:
        total = conn.execute(
            f"SELECT COUNT(*) FROM detection_records {where_clause}",
            params,
        ).fetchone()[0]

        offset = (page - 1) * page_size
        rows = conn.execute(
            f"SELECT * FROM detection_records {where_clause} "
            "ORDER BY detectedAt DESC LIMIT ? OFFSET ?",
            params + [page_size, offset],
        ).fetchall()
    except sqlite3.Error:
        raise_biz(ERR_DATABASE)

    return {
        "total": total,
        "page": page,
        "pageSize": page_size,
        "records": [_row_to_dict(row) for row in rows],
    }


def get_record_by_id(record_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM detection_records WHERE recordId = ?",
            (record_id,),
        ).fetchone()
    except sqlite3.Error:
        raise_biz(ERR_DATABASE)

    if row is None:
        raise_biz(ERR_RECORD_NOT_FOUND)
    return _row_to_dict(row)