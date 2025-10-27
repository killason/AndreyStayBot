# handlers/comments_catcher.py
from datetime import datetime, timezone, timedelta
from telebot.types import Message
from app.loader import bot, CHANNEL_ID_NUM
from app.config import settings
from core.db import db
from core.models import Post, User, Comment
from keyboards.inline import rating_kb
from utils.links import discussion_thread_url, comment_message_url
from services.comments_payload import extract_comment_payload
from app.logging import logger

DISCUSS_CHAT_ID = int(getattr(settings, "COMMENTS_CHAT_ID", 0)) or None
FALLBACK_TO_LAST = int(getattr(settings, "COMMENT_FALLBACK_TO_LAST", 1)) == 1
WINDOW_MIN = int(getattr(settings, "COMMENT_MATCH_WINDOW_MIN", 120))

def _root(msg: Message):
    cur = msg
    for _ in range(8):
        nxt = getattr(cur, "reply_to_message", None)
        if not nxt: break
        cur = nxt
    return cur

def _post_by_reply_chain(m: Message) -> Post | None:
    root = _root(m)
    if not root:
        return None
    fchat = getattr(root, "forward_from_chat", None)
    fmsg  = getattr(root, "forward_from_message_id", None)
    if fchat and fmsg and fchat.id == CHANNEL_ID_NUM:
        return Post.get_or_none(Post.channel_msg_id == fmsg)
    # иногда корневой идет как sender_chat == канал
    schat = getattr(root, "sender_chat", None)
    if schat and schat.id == CHANNEL_ID_NUM:
        # fallback — пробуем по тексту
        root_text = (root.caption or root.text or "").strip()
        if root_text:
            return (Post
                    .select()
                    .where(Post.text == root_text)
                    .order_by(Post.id.desc())
                    .first())
    return None

def _post_last_in_window(now_ts: int) -> Post | None:
    if not FALLBACK_TO_LAST:
        return None
    now = datetime.utcfromtimestamp(now_ts)
    start = now - timedelta(minutes=WINDOW_MIN)
    # берём последний пост, у которого уже есть group_root_msg_id (корень пойман)
    q = (Post
         .select()
         .where(
             (Post.created_at.between(start, now)) &
             (Post.group_root_msg_id.is_null(False))
         )
         .order_by(Post.group_root_msg_id.desc())   # корни идут по возрастанию msg_id
         .limit(1))
    return q.first()

def _ensure_user(tg_user) -> User | None:
    if not tg_user:
        return None
    u, _ = User.get_or_create(
        tg_id=tg_user.id,
        defaults={
            "username": tg_user.username or "",
            "first_name": tg_user.first_name or "",
            "last_name": tg_user.last_name or "",
        }
    )
    # обновим username, если изменился
    if u.username != (tg_user.username or ""):
        u.username = tg_user.username or ""
        u.save()
    return u

@bot.message_handler(content_types=["text","photo","audio","document","video","sticker","voice","video_note"])
def on_group_comment(message: Message):
    # 0) только группы
    if getattr(message.chat, "type", "") not in {"group","supergroup"}:
        return
    # 1) фильтруем по нужной группе (если задана)
    if DISCUSS_CHAT_ID and message.chat.id != DISCUSS_CHAT_ID:
        return
    # 2) пропускаем корневой автопост (он ловится линкером)
    if getattr(message, "forward_from_chat", None) is not None and not getattr(message, "reply_to_message", None):
        return
    # 3) пропускаем сообщения ботов (по желанию)
    if getattr(getattr(message, "from_user", None), "is_bot", False):
        return

    # A) пробуем строгую привязку по reply-цепочке
    post = None
    if getattr(message, "reply_to_message", None):
        post = _post_by_reply_chain(message)

    # B) если не вышло и сообщение «свободное» — привязываем к последнему посту (в окне)
    if not post and not getattr(message, "reply_to_message", None):
        post = _post_last_in_window(getattr(message, "date", int(datetime.now(timezone.utc).timestamp())))

    if not post:
        return  # не к чему привязать — считаем оффтопом

    # 4) вытаскиваем полезные данные
    ctype, text, file_id, extra_json = extract_comment_payload(message)
    created_at = datetime.utcfromtimestamp(message.date) if getattr(message, "date", None) else datetime.utcnow()

    # 5) пишем комментарий и ++ счётчик
    with db.atomic():
        u = _ensure_user(message.from_user)
        Comment.create(
            post_ref=post,
            chat_id=message.chat.id,
            tg_message_id=message.message_id,
            from_user_ref=u,
            from_user_id=(message.from_user.id if message.from_user else 0),
            from_username=(message.from_user.username if message.from_user else None),
            content_type=ctype,
            text=text,
            file_id=file_id,
            extra_json=extra_json,
            created_at=created_at
        )
        (Post.update(comments_count=Post.comments_count + 1)
             .where(Post.id == post.id)
             .execute())
        post = Post.get_by_id(post.id)

    # 6) обновляем кнопку «💬 N» у поста в канале
    try:
        url = None
        if post.group_root_msg_id:
            url = discussion_thread_url(message.chat.id, post.group_root_msg_id)
        bot.edit_message_reply_markup(
            chat_id=settings.CHANNEL_ID,
            message_id=post.channel_msg_id,
            reply_markup=rating_kb(post.id, comments_url=url, comments_count=post.comments_count)
        )
    except Exception as e:
        logger.warning(f"[comment] edit_message_reply_markup failed: {e}")

    # 7) уведомление админу с ссылкой на сам комментарий
    try:
        if message.from_user:
            if message.from_user.username:
                author = f"@{message.from_user.username}"
            else:
                name = f"{message.from_user.first_name or ''} {message.from_user.last_name or ''}".strip() or "Без имени"
                author = f"{name} (id{message.from_user.id})"
        else:
            author = "неизвестно"
        link = comment_message_url(message.chat.id, message.message_id)
        preview = (text or f"[{ctype}]")
        bot.send_message(
            chat_id=settings.ADMIN_ID,
            text=f"💬 Комментарий к посту #{post.id}\nОт: {author}\n{preview}\n↗️ {link}",
            parse_mode=None,
            disable_web_page_preview=False
        )
    except Exception:
        pass

    logger.info(f"[comment] post_id={post.id} -> {post.comments_count}")

