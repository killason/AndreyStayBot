# app/bot/handlers/admin_commands.py
import unicodedata as _ud
from telebot.types import Message
from peewee import fn 
from app.loader import bot
from app.config import settings
from app.logging import logger
from core.db import db
from core.models import Post
from keyboards.inline import rating_kb
import html
from datetime import datetime, timezone
from services.reports import render_daily_report


# ------ Константы, которые всегда одинаковые в посте -----
STYLE_CONST = "Hip-Hop | Boombap | Oldschool"
CONTACT_CONST = "По вопросам использования: @andrewstay_prod"
TAG_CONST = "Тэг для быстрого поиска: #andrewstay_boombap"
LINKS_CONST = (
    'Ссылки: '
    '<a href="https://vk.com/andrewstay_prod">ВК</a> | '
    '<a href="https://www.instagram.com/andrewstay_prod/">Instagram</a> | '
    '<a href="https://www.youtube.com/channel/UCc-CoF-iwuMSfFQ4vbuz-Sg">YouTube</a> | '
    '<a href="https://www.tiktok.com/@andrewstay.prod">TikTok</a>'
)

def _is_admin(message: Message) -> bool:
    return bool(message.from_user) and message.from_user.id == settings.ADMIN_ID

def _norm(s: str | None) -> str:
    return _ud.normalize("NFKC", (s or "")).strip().lower()

def _five_nonempty_lines_from_message(m: Message) -> list[str] | None:
    """Берём caption если есть (при медиа), иначе text. Фильтруем пустые строки."""
    raw = (m.caption or m.text or "").strip()
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    return lines

def _has_audio_attachment(m: Message) -> tuple[bool, str | None]:
    """
    Определяем, прикреплён ли трек.
    Возвращаем (есть_аудио, file_id) — поддержка message.audio и message.document с аудио-расширением.
    """
    if getattr(m, "audio", None):
        return True, m.audio.file_id
    doc = getattr(m, "document", None)
    if doc:
        name = (doc.file_name or "").lower()
        if name.endswith((".mp3", ".ogg", ".wav", ".m4a", ".flac")) or (doc.mime_type or "").startswith("audio/"):
            return True, doc.file_id
    return False, None

# === Кнопка Reply: «➕ Опубликовать пост» — присылаем пример ввода ===
@bot.message_handler(func=lambda m: _is_admin(m) and _norm(m.text) in {
    "➕ опубликовать пост", "+ опубликовать пост", "опубликовать пост", "опубликовать",
})
def on_admin_publish_btn(message: Message):
    bot.send_message(
        message.chat.id,
        "Отправьте одно сообщение по форме ниже (строго как в примере):\n\n"
        "Название\n"
        "BPM\n"
        "Type\n"
        "Использованные инструменты\n"
        "Настроение"                 
    )

# # ----- Обработка многострочного ввода по шаблону -----
# @bot.message_handler(commands=["posttrack"])
# def cmd_posttrack(message: Message):
#     if not _is_admin(message):
#         return

#     lines = (message.text or "").splitlines()
#     if len(lines) < 6:
#         bot.reply_to(
#             message,
#             "❗ Неверный ввод. Пришлите одно сообщение вида:\n\n"
#             "Название\n"
#             "BPM\n"
#             "Type\n"
#             "Использованные инструменты\n"
#             "Настроение</code>"
#         )
#         return

@bot.message_handler(commands=["report"])
def cmd_report(message: Message):
    if not _is_admin(message):
        return
    # /report или /report YYYY-MM-DD
    parts = (message.text or "").split(maxsplit=1)
    date_str = parts[1].strip() if len(parts) == 2 else None
    try:
        text = render_daily_report(date_str)
        bot.send_message(message.chat.id, text, disable_web_page_preview=True)
    except Exception as e:
        logger.exception(f"/report failed: {e}")
        bot.reply_to(message, f"❌ Ошибка отчёта: {e}")

# Кнопка Reply «📈 Отчёт за сегодня»
@bot.message_handler(func=lambda m: _is_admin(m) and isinstance(m.text, str) and m.text.strip().startswith("📈"))
def on_admin_report_btn(message: Message):
    try:
        text = render_daily_report(None)  # сегодня
        bot.send_message(message.chat.id, text, disable_web_page_preview=True)
    except Exception as e:
        logger.exception(f"report button failed: {e}")
        bot.reply_to(message, f"❌ Ошибка отчёта: {e}")

#Считываем «то, что после двоеточия» по смыслу: просто 5 строк после команды
@bot.message_handler(
    content_types=["text", "audio", "document", "photo", "video"],
    func=lambda m: _is_admin(m) and _five_nonempty_lines_from_message(m) is not None)
def cmd_posttrack(message: Message):
    if not _is_admin(message):
        return

    lines = _five_nonempty_lines_from_message(message)
    if len(lines) != 5:
        bot.reply_to(
            message,
            "❗ Неверный ввод. Пришлите одно сообщение вида:\n\n"
            "Название\n"
            "BPM\n"
            "Type\n"
            "Использованные инструменты\n"
            "Настроение"
        )
        return

    name = html.escape(lines[0].strip())
    bpm = html.escape(lines[1].strip())
    type_ = html.escape(lines[2].strip())
    tools = html.escape(lines[3].strip())
    mood = html.escape(lines[4].strip())

    final_text = (
        f"Название: {name}\n"
        f"Стиль: {STYLE_CONST}\n"
        f"BPM: {bpm}\n"
        f"Type: {type_}\n"
        f"Использованные инструменты: {tools}\n"
        f"Настроение: {mood}\n"
        f"{CONTACT_CONST}\n"
        f"{TAG_CONST}\n"
        f"{LINKS_CONST}"
    )

    has_audio, file_id = _has_audio_attachment(message)

    try:
        with db.atomic():
            post = Post.create(channel_msg_id=0, text=final_text, created_at=datetime.utcnow())
        if has_audio and file_id:
            msg = bot.send_audio(
                chat_id=settings.CHANNEL_ID,
                audio=file_id,
                caption=final_text,
                reply_markup=rating_kb(post.id),
            )
        else:
            msg = bot.send_message(
                settings.CHANNEL_ID,
                final_text,
                reply_markup=rating_kb(post.id),
                disable_web_page_preview=True
            )
        with db.atomic():
            post.channel_msg_id = msg.message_id
            post.save()
        bot.reply_to(message, f"✅ Опубликовано.\npost_id={post.id}, message_id={post.channel_msg_id}")
        logger.info(f"Posted track: post_id={post.id}, msg_id={post.channel_msg_id}")
    except Exception as e:
        logger.exception(f"Track template publish failed: {e}")
        bot.reply_to(message, f"❌ Ошибка публикации: {e}")

