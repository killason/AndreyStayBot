# app/services/reports.py
from datetime import timezone, datetime
from zoneinfo import ZoneInfo
from services.analytics import get_daily_post_stats
from app.config import settings

def _fmt_local_full(dt_utc: datetime) -> str:
    tz = ZoneInfo(settings.TIMEZONE)  # "Asia/Almaty"
    # Явно считаем, что в БД хранится UTC без tzinfo
    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)
    else:
        dt_utc = dt_utc.astimezone(timezone.utc)
    return dt_utc.astimezone(tz).strftime("%Y-%m-%d %H:%M")

def _stars(avg: float) -> str:
    # Простой бар: целые звёзды и остаток до 5
    filled = int(round(avg))
    filled = min(max(filled, 0), 5)
    return "★" * filled + "☆" * (5 - filled)

# def _fmt_local(dt_utc: datetime) -> str:
#     tz = ZoneInfo(settings.TIMEZONE)
#     return dt_utc.astimezone(tz).strftime("%H:%M")

def render_daily_report(date_str: str | None = None) -> str:
    items = get_daily_post_stats(date_str)
    tz = ZoneInfo(settings.TIMEZONE)

    # Заголовок
    if date_str:
        title = f"📈 Отчёт за {date_str} ({settings.TIMEZONE})"
    else:
        today_local = datetime.now(tz).strftime("%Y-%m-%d")
        title = f"📈 Отчёт за {today_local} ({settings.TIMEZONE})"

    if not items:
        return f"{title}\n\nПостов за выбранный день нет."

    total_posts = len(items)
    total_ratings = sum(i["ratings_count"] for i in items)
    total_comments = sum(i["comments_count"] for i in items)
    # Среднее по всем оценкам (среднее средних взвешенное по количеству)
    sum_weighted = sum(i["ratings_avg"] * i["ratings_count"] for i in items)
    overall_avg = (sum_weighted / total_ratings) if total_ratings else 0.0

    lines = [title, ""]
    for i in items:
        when = _fmt_local_full(i["created_at"])
        if i["ratings_count"]:
            lines.append(
                f"• {when} — создан пост #{i['post_id']} «{i['title']}»\n"
                f"  Оценок: {i['ratings_count']}, средняя: {i['ratings_avg']:.2f} {_stars(i['ratings_avg'])}"
                f"Комментариев: {i['comments_count']}"
            )
        else:
            lines.append(
                f"• {when} — создан пост #{i['post_id']} «{i['title']}»\n"
                f"  Оценок пока нет | Комментариев: {i['comments_count']}"
            )

    lines += [
        "",
        f"Итого: постов {total_posts}, оценок {total_ratings}, средняя по дню: {overall_avg:.2f} {_stars(overall_avg)}"
        f"комментариев {total_comments}"
    ]
    return "\n".join(lines)
