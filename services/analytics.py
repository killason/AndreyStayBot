# app/services/analytics.py
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo
from peewee import fn, JOIN
from core.models import Post, Rating
from app.config import settings

def _local_day_range_utc(date_str: str | None):
    tz = ZoneInfo(settings.TIMEZONE)
    if date_str:
        y, m, d = map(int, date_str.split("-"))
        day_local = datetime(y, m, d, tzinfo=tz)
    else:
        now_local = datetime.now(tz)
        day_local = now_local.replace(hour=0, minute=0, second=0, microsecond=0)

    start_local = day_local.replace(hour=0, minute=0, second=0, microsecond=0)
    end_local   = day_local.replace(hour=23, minute=59, second=59, microsecond=999999)

    # переводим в UTC и ДЕЛАЕМ NAIVE
    start_utc = start_local.astimezone(timezone.utc).replace(tzinfo=None)
    end_utc   = end_local.astimezone(timezone.utc).replace(tzinfo=None)
    return start_utc, end_utc

def _extract_title(text: str | None) -> str:
    if not text:
        return ""
    # Пытаемся вытащить строку с "Название: ..."
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.lower().startswith("название:"):
            return s.split(":", 1)[1].strip() or "Без названия"
    # fallback: первая непустая строка без HTML
    return (text.splitlines()[0] or "").strip()[:80] or "Без названия"

def get_daily_post_stats(date_str: str | None = None):
    """
    Возвращает список словарей по постам за день с полями:
    post_id, message_id, created_at (UTC), ratings_count, ratings_avg
    Отсортировано по времени создания.
    """
    start_utc, end_utc = _local_day_range_utc(date_str)

    q = (
        Post
        .select(
            Post.id.alias("post_id"),
            Post.channel_msg_id.alias("message_id"),
            Post.created_at,
            Post.text,
            Post.comments_count, 
            fn.COUNT(Rating.id).alias("ratings_count"),
            fn.COALESCE(fn.AVG(Rating.value), 0).alias("ratings_avg"),
        )
        .join(Rating, JOIN.LEFT_OUTER, on=(Rating.post_ref == Post.id))  # <= ИСПРАВЛЕНО
        .where(Post.created_at.between(start_utc, end_utc))
        .group_by(Post.id)
        .order_by(Post.created_at.asc())
    )

    items = []
    for row in q.dicts():
        items.append({
            "post_id": row["post_id"],
            "created_at": row["created_at"],  # UTC
            "title": _extract_title(row["text"]),
            "comments_count": int(row["comments_count"] or 0),
            "ratings_count": int(row["ratings_count"] or 0),
            "ratings_avg": float(row["ratings_avg"] or 0.0),
        })
    return items
