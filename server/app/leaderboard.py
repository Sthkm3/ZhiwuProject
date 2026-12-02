"""全服總榜：總簽到次數、總吱吱次數，加上兩個排行榜。

- 不算管理員（UID 0），總數也不算
- 被反作弊標記的帳號照常上榜；管理員清掉作弊者的數字後，下一次讀取就會反映（不快取，每次即時算）
- 數字是 0 的帳號不上榜；同分同名次（1、1、3），同分時 UID 小的排前面
"""
import sqlite3

from fastapi import APIRouter, Depends

from . import config
from .db import get_db
from .titles import badge, fmt_uid
from .users import avatar_url

router = APIRouter()


def _entries(rows: list[sqlite3.Row]) -> list[dict]:
    out, rank, prev = [], 0, None
    for i, r in enumerate(rows, 1):
        if r["value"] != prev:
            rank, prev = i, r["value"]
        out.append({
            "rank": rank,
            "uid": r["uid"],
            "uid_str": fmt_uid(r["uid"]),
            "display_name": r["display_name"],
            "avatar_url": avatar_url(r),
            **badge(r),
            "value": r["value"],
        })
    return out


@router.get("/api/leaderboard")
def leaderboard(conn: sqlite3.Connection = Depends(get_db)):
    admin, size = config.ADMIN_UID, config.LEADERBOARD_SIZE
    total_checkins = conn.execute("SELECT COUNT(*) FROM checkins WHERE uid != ?", (admin,)).fetchone()[0]
    total_clicks = conn.execute("SELECT COALESCE(SUM(clicks), 0) FROM users WHERE uid != ?", (admin,)).fetchone()[0]
    by_days = conn.execute(
        "SELECT u.*, COUNT(*) AS value FROM users u JOIN checkins c ON c.uid = u.uid "
        "WHERE u.uid != ? GROUP BY u.uid ORDER BY value DESC, u.uid ASC LIMIT ?", (admin, size)).fetchall()
    by_clicks = conn.execute(
        "SELECT *, clicks AS value FROM users WHERE uid != ? AND clicks > 0 "
        "ORDER BY clicks DESC, uid ASC LIMIT ?", (admin, size)).fetchall()
    return {
        "total_checkins": total_checkins,
        "total_clicks": total_clicks,
        "by_days": _entries(by_days),
        "by_clicks": _entries(by_clicks),
    }
