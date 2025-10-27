from app.loader import bot
from app.config import settings

_invite_cache = {}

def chat_id_to_cid(chat_id: int) -> str:
    # -1001234567890 → "1234567890"
    s = str(chat_id)
    if s.startswith("-100"):
        return s[4:]
    if s.startswith("-"):
        return s[1:]
    return s

def discussion_thread_url(group_chat_id: int, root_msg_id: int) -> str:
    # точная ссылка на тред (корневое сообщение)
    return f"https://t.me/c/{chat_id_to_cid(group_chat_id)}/{root_msg_id}"

def discuss_entry_url() -> str | None:
    """
    Временная ссылка на группу (если корень ещё не пойман):
    - если есть username → https://t.me/<username>
    - иначе создаём инвайт (нужно право Invite Users у бота)
    """
    chat_id = int(getattr(settings, "COMMENTS_CHAT_ID", 0)) or None
    if not chat_id:
        return None
    ch = bot.get_chat(chat_id)
    if getattr(ch, "username", None):
        return f"https://t.me/{ch.username}"
    if chat_id in _invite_cache:
        return _invite_cache[chat_id]
    link = bot.create_chat_invite_link(chat_id).invite_link
    _invite_cache[chat_id] = link
    return link

def comment_message_url(group_chat_id: int, msg_id: int) -> str:
    # ссылка на конкретный коммент
    return discussion_thread_url(group_chat_id, msg_id)

