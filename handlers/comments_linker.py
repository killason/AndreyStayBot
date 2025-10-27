from telebot.types import Message
from app.loader import bot, CHANNEL_ID_NUM, DISCUSS_CHAT_ID_NUM
from app.config import settings
from core.models import Post
from core.db import db
from keyboards.inline import rating_kb
from utils.links import discussion_thread_url
from app.logging import logger

# @bot.message_handler(func=lambda m: getattr(m.chat, "type", "") in {"group","supergroup"})
# def _dbg_any_group(m: Message):
#     from app.logging import logger
#     logger.info(f"[DBG] any group msg chat_id={m.chat.id} type={m.chat.type} text={getattr(m,'text',None)}"
#                 f"is_automatic_forward={getattr(m, 'is_automatic_forward', False)}"
#                 f" forward_from_chat={getattr(m, 'forward_from_chat', None)}"
#                 f" forward_from_message_id={getattr(m, 'forward_from_message_id', None)}"
    # )

DISCUSS_CHAT_ID = int(settings.COMMENTS_CHAT_ID) if settings.COMMENTS_CHAT_ID else None

@bot.message_handler(func=lambda m: getattr(m.chat, "type", "") in {"group","supergroup"})
def on_any_group_message(message: Message):

    # нужен авто-пересыл из нашего канала
    if getattr(message, "is_automatic_forward", False):
        fchat = getattr(message, "forward_from_chat", None)
        fmsg_id = getattr(message, "forward_from_message_id", None)
        if not (fchat and fmsg_id and isinstance(fchat.id, int)):
            return
        if fchat.id != CHANNEL_ID_NUM:
            return  # авто-пересыл, но не из нашего канала

        # если есть linked_chat_id и текущий чат не он — можно игнорировать (опционально)
        if DISCUSS_CHAT_ID_NUM and message.chat.id != DISCUSS_CHAT_ID_NUM:
            return

        try:
            # находим исходный пост по channel_msg_id == forward_from_message_id
            with db.atomic():
                post = Post.get_or_none(Post.channel_msg_id == fmsg_id)
                if not post:
                    logger.warning(f"Linker: no Post for channel_msg_id={fmsg_id}")
                    return
                if not post.group_msg_id:
                    post.group_msg_id = message.message_id
                    post.save()

            # собираем ссылку на тред
            url = discussion_thread_url(message.chat.id, message.message_id)

            # добавляем кнопку «Комментарии» к посту в канале
            bot.edit_message_reply_markup(
                chat_id=settings.CHANNEL_ID,
                message_id=post.channel_msg_id,
                reply_markup=rating_kb(post.id, comments_url=url)
            )
            logger.info(f"Linked comments OK: post_id={post.id}, chan_msg_id={post.channel_msg_id}, group_msg_id={message.message_id}")

        except Exception as e:
            logger.exception(f"comments linker failed: {e}")
    else:
        logger.info(f"Linker: not an automatic forward from channel, ignoring message {message.message_id} in chat {message.chat.id}")

# from telebot.types import Message
# from app.loader import bot, CHANNEL_ID_NUM
# from app.config import settings
# from core.models import Post
# from keyboards.inline import rating_kb
# from utils.links import discussion_thread_url
# from app.logging import logger

# DISCUSS_CHAT_ID = int(getattr(settings, "COMMENTS_CHAT_ID", 0)) or None

# def _is_root_autopost(m: Message) -> bool:
#     # корневой — у него нет reply_to_message
#     if getattr(m, "reply_to_message", None):
#         return False
#     # классика: forward_from_* указывает на наш канал
#     fchat = getattr(m, "forward_from_chat", None)
#     fmsg  = getattr(m, "forward_from_message_id", None)
#     if fchat and fmsg and fchat.id == CHANNEL_ID_NUM:
#         return True
#     # иногда корневой идёт как sender_chat == наш канал
#     schat = getattr(m, "sender_chat", None)
#     if schat and schat.id == CHANNEL_ID_NUM:
#         return True
#     return False

# @bot.message_handler(func=lambda m: getattr(m.chat, "type", "") in {"group","supergroup"})
# def on_root_autopost(message: Message):
#     # фильтр по нашей группе (если задана)
#     if DISCUSS_CHAT_ID and message.chat.id != DISCUSS_CHAT_ID:
#         return
#     if not _is_root_autopost(message):
#         return

#     # привязываем к Post
#     chan_msg_id = getattr(message, "forward_from_message_id", None)
#     post = None
#     if chan_msg_id is not None:
#         post = Post.get_or_none(Post.channel_msg_id == chan_msg_id)
#     else:
#         # fallback: по тексту/подписи, если forward_* нет
#         root_text = (message.caption or message.text or "").strip()
#         if root_text:
#             post = (Post
#                     .select()
#                     .where(Post.text == root_text)
#                     .order_by(Post.id.desc())
#                     .first())
#     if not post:
#         logger.warning("linker: post not found for this root message")
#         return

#     # сохраняем идентификаторы
#     changed = False
#     tid = getattr(message, "message_thread_id", None)
#     if tid and not post.thread_id:
#         post.thread_id = tid
#         changed = True
#     if not post.group_root_msg_id:
#         post.group_root_msg_id = message.message_id
#         changed = True
#     if changed:
#         post.save()

#     # меняем кнопку на точный URL треда
#     try:
#         url = discussion_thread_url(message.chat.id, message.message_id)
#         bot.edit_message_reply_markup(
#             chat_id=settings.CHANNEL_ID,
#             message_id=post.channel_msg_id,
#             reply_markup=rating_kb(post.id, comments_url=url, comments_count=post.comments_count)
#         )
#         logger.info(f"[linker] post_id={post.id} root={message.message_id} url set")
#     except Exception as e:
#         logger.warning(f"[linker] edit_message_reply_markup failed: {e}")

