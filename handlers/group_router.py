# handlers/group_router.py
from datetime import datetime, timezone, timedelta
import json
from telebot.types import Message
from app.loader import bot, CHANNEL_ID_NUM
from app.config import settings
from core.db import db
from core.models import Post, User, Comment
from keyboards.inline import rating_kb
from utils.links import discussion_thread_url, comment_message_url, discuss_entry_url
from app.logging import logger


# @bot.message_handler(func=lambda m: getattr(m.chat, "type", "") in {"group","supergroup"})
# def _dbg_any_group(m: Message):
#     from app.logging import logger
#     logger.info(f"[DBG] any group msg chat_id={m.chat.id} type={m.chat.type} text={getattr(m,'text',None)}")

DISCUSS_CHAT_ID = int(getattr(settings, "COMMENTS_CHAT_ID", 0) or 0) or None
FALLBACK_TO_LAST = int(getattr(settings, "COMMENT_FALLBACK_TO_LAST", 1)) == 1
WINDOW_MIN = int(getattr(settings, "COMMENT_MATCH_WINDOW_MIN", 120))

def _is_root_autopost(m: Message) -> bool:
    # корневой: нет reply_to_message
    if getattr(m, "reply_to_message", None):
        return False
    # классический автопересыл из канала
    fchat = getattr(m, "forward_from_chat", None)
    fmsg  = getattr(m, "forward_from_message_id", None)
    if fchat and fmsg and fchat.id == CHANNEL_ID_NUM:
        return True
    # иногда идёт как sender_chat == канал
    schat = getattr(m, "sender_chat", None)
    if schat and schat.id == CHANNEL_ID_NUM:
        return True
    return False

def _thread_root(msg: Message):
    cur = msg
    for _ in range(8):
        nxt = getattr(cur, "reply_to_message", None)
        if not nxt: break
        cur = nxt
    return cur

def _post_by_reply_chain(m: Message):
    root = _thread_root(m)
    if not root:
        return None
    fchat = getattr(root, "forward_from_chat", None)
    fmsg  = getattr(root, "forward_from_message_id", None)
    if fchat and fmsg and fchat.id == CHANNEL_ID_NUM:
        return Post.get_or_none(Post.channel_msg_id == fmsg)
    # редкий кейс: корень пришёл как sender_chat == канал → fallback по тексту
    schat = getattr(root, "sender_chat", None)
    if schat and schat.id == CHANNEL_ID_NUM:
        root_text = (root.caption or root.text or "").strip()
        if root_text:
            return (Post.select()
                    .where(Post.text == root_text)
                    .order_by(Post.id.desc())
                    .first())
    return None

def _post_last_in_window(msg_ts: int):
    if not FALLBACK_TO_LAST:
        logger.info("[router] Fallback to last post is disabled")   
        return None
    now = datetime.utcfromtimestamp(msg_ts)
    start = now - timedelta(minutes=WINDOW_MIN)
    logger.info(f"[router] Looking for last post in window: {start} to {now}")
    q = (Post
         .select()
         .where((Post.created_at.between(start, now)) &
                (Post.group_root_msg_id.is_null(False)))
         .order_by(Post.group_root_msg_id.desc())
         .limit(1))
    logger.info(f"[router] Query for last post in window: {q.first()}")
    return q.first()

def _ensure_user(tgu):
    if not tgu:
        return None
    u, _ = User.get_or_create(
        tg_id=tgu.id,
        defaults=dict(username=tgu.username or "", first_name=tgu.first_name or "", last_name=tgu.last_name or "")
    )
    if u.username != (tgu.username or ""):
        u.username = tgu.username or ""
        u.save()
    return u

def _extract_payload(m: Message):
    text = (getattr(m, "text", None) or getattr(m, "caption", None) or None)
    if getattr(m, "photo", None):
        ph = m.photo[-1]
        return "photo", text, ph.file_id, json.dumps({"sizes":[{"w":s.width,"h":s.height,"id":s.file_id} for s in m.photo]}, ensure_ascii=False)
    if getattr(m, "voice", None):
        v=m.voice; return "voice", text, v.file_id, json.dumps({"duration":v.duration,"mime":v.mime_type}, ensure_ascii=False)
    if getattr(m, "audio", None):
        a=m.audio; return "audio", text, a.file_id, json.dumps({"duration":a.duration,"mime":a.mime_type,"title":a.title,"performer":a.performer}, ensure_ascii=False)
    if getattr(m, "video", None):
        v=m.video; return "video", text, v.file_id, json.dumps({"duration":v.duration,"w":v.width,"h":v.height,"mime":v.mime_type}, ensure_ascii=False)
    if getattr(m, "video_note", None):
        v=m.video_note; return "video_note", text, v.file_id, json.dumps({"duration":v.duration,"length":v.length}, ensure_ascii=False)
    if getattr(m, "document", None):
        d=m.document; return "document", text, d.file_id, json.dumps({"mime":d.mime_type,"name":d.file_name}, ensure_ascii=False)
    if getattr(m, "sticker", None):
        s=m.sticker; return "sticker", text, s.file_id, json.dumps({"emoji":s.emoji,"set_name":s.set_name,"is_animated":s.is_animated}, ensure_ascii=False)
    return "text", text, None, None




@bot.message_handler(content_types=["text","photo","audio","document","video","sticker","voice","video_note"])
def on_group_router(message: Message):
    logger.info(f"[router] Received message from {message.chat.id} ({message.chat.type})")
    # фильтруем только группы (и при желании только нужную)
    if getattr(message.chat, "type", "") not in {"group","supergroup"}:
        logger.warning(f"[router] Ignored non-group message: {message.chat.type}")
        return
    # if DISCUSS_CHAT_ID and message.chat.id != DISCUSS_CHAT_ID:
    #     logger.warning(f"[router] Ignored message from non-discuss chat: {message.chat.id}")
    #     return
    # не считаем сообщения ботов
    # if getattr(getattr(message, "from_user", None), "is_bot", False):
    #     logger.warning(f"[router] Ignored message from bot: {message.from_user.id if message.from_user else 'unknown'}")
    #     return

    # 1) КОРЕНЬ ТРЕДА (автопост из канала): сохраняем и подменяем ссылку на точный тред
    if _is_root_autopost(message):
        # найти Post
        post = None
        chan_msg_id = getattr(message, "forward_from_message_id", None)
        if chan_msg_id is not None:
            post = Post.get_or_none(Post.channel_msg_id == chan_msg_id)
        else:
            root_text = (message.caption or message.text or "").strip()
            if root_text:
                post = (Post.select().where(Post.text == root_text).order_by(Post.id.desc()).first())
        if not post:
            logger.warning("[linker] post not found for root")
            return

        changed = False
        if not post.group_root_msg_id:
            post.group_root_msg_id = message.message_id
            changed = True
        tid = getattr(message, "message_thread_id", None)
        if tid and not getattr(post, "thread_id", None):
            post.thread_id = tid
            changed = True
        if changed:
            post.save()

        # подменяем URL на точный тред
        try:
            url = discussion_thread_url(message.chat.id, message.message_id)
            bot.edit_message_reply_markup(
                chat_id=settings.CHANNEL_ID,
                message_id=post.channel_msg_id,
                reply_markup=rating_kb(post.id, comments_url=url)
            )
            logger.info(f"[linker] post_id={post.id} root={message.message_id} url set")
        except Exception as e:
            logger.warning(f"[linker] edit_message_reply_markup failed: {e}")
        return

    # 2) КОММЕНТАРИЙ В ТРЕДЕ (reply-цепочка) ИЛИ СВОБОДНОЕ СООБЩЕНИЕ
    post = None
    if getattr(message, "reply_to_message", None):
        logger.info(f"[router] Reply to message: {message.reply_to_message.message_id}")
        post = _post_by_reply_chain(message)
    else:
        # свободное сообщение — по желанию привязываем к последнему посту в окне
        logger.info(f"[router] Free message, looking for last post in window")
        post = _post_last_in_window(getattr(message, "date", int(datetime.now(timezone.utc).timestamp())))

    if not post:
        logger.warning("[router] No post found for this message")
        return  # оффтоп — игнор

    # записываем комментарий
    ctype, text, file_id, extra_json = _extract_payload(message)
    created_at = datetime.utcfromtimestamp(message.date) if getattr(message, "date", None) else datetime.utcnow()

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

    # обновляем кнопку «💬 N»
    try:
        url = discussion_thread_url(message.chat.id, post.group_root_msg_id) if post.group_root_msg_id else discuss_entry_url()
        bot.edit_message_reply_markup(
            chat_id=settings.CHANNEL_ID,
            message_id=post.channel_msg_id,
            reply_markup=rating_kb(post.id, comments_url=url, comments_count=post.comments_count)
        )
    except Exception as e:
        logger.warning(f"[comment] edit_message_reply_markup failed: {e}")

    # уведомление админу (со ссылкой на конкретный коммент)
    try:
        if message.from_user and message.from_user.username:
            author = f"@{message.from_user.username}"
        elif message.from_user:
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
