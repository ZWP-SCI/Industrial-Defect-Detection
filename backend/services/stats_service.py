import sqlite3
from datetime import date, timedelta

from backend.core.database import _RECORD_COLUMNS, get_connection
from backend.core.errors import ERR_DATABASE, raise_biz

_TREND_DAYS = 14
_RECENT_LIMIT = 10


def _row_to_dict(row):
    return {key: row[key] for key in _RECORD_COLUMNS}


def _category_condition(category):
    if category == "all":
        return "", []
    return "AND category = ?", [category]


def get_overview(category="all"):
    conn = get_connection()
    cond, cond_params = _category_condition(category)

    try:
        total = conn.execute(
            f"SELECT COUNT(*) FROM detection_records WHERE 1=1 {cond}",
            cond_params,
        ).fetchone()[0]
        normal = conn.execute(
            f"SELECT COUNT(*) FROM detection_records "
            f"WHERE predLabel = '正常' {cond}",
            cond_params,
        ).fetchone()[0]
        anomaly = conn.execute(
            f"SELECT COUNT(*) FROM detection_records "
            f"WHERE predLabel = '异常' {cond}",
            cond_params,
        ).fetchone()[0]

        trend_start = (date.today() - timedelta(days=_TREND_DAYS - 1)).isoformat()
        trend_rows = conn.execute(
            "SELECT substr(detectedAt, 1, 10) AS day, predLabel, COUNT(*) AS cnt "
            "FROM detection_records "
            f"WHERE substr(detectedAt, 1, 10) >= ? {cond} "
            "GROUP BY day, predLabel",
            [trend_start] + cond_params,
        ).fetchall()

        trend_map = {}
        for row in trend_rows:
            day_stats = trend_map.setdefault(
                row["day"], {"total": 0, "normal": 0, "anomaly": 0}
            )
            day_stats["total"] += row["cnt"]
            if row["predLabel"] == "正常":
                day_stats["normal"] += row["cnt"]
            else:
                day_stats["anomaly"] += row["cnt"]

        daily_trend = []
        for offset in range(_TREND_DAYS - 1, -1, -1):
            day = (date.today() - timedelta(days=offset)).isoformat()
            stats = trend_map.get(day, {"total": 0, "normal": 0, "anomaly": 0})
            daily_trend.append({"date": day, **stats})

        recent_rows = conn.execute(
            f"SELECT * FROM detection_records WHERE 1=1 {cond} "
            "ORDER BY detectedAt DESC LIMIT ?",
            cond_params + [_RECENT_LIMIT],
        ).fetchall()
    except sqlite3.Error:
        raise_biz(ERR_DATABASE)

    return {
        "totalCount": total,
        "normalCount": normal,
        "anomalyCount": anomaly,
        "dailyTrend": daily_trend,
        "recentRecords": [_row_to_dict(row) for row in recent_rows],
    }