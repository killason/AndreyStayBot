from telebot import TeleBot
from telebot.storage import StateMemoryStorage
from app.config import settings

bot = TeleBot(settings.BOT_TOKEN, parse_mode="HTML", state_storage=StateMemoryStorage())

def _resolve_channel_id(channel_id_setting: str) -> int:
    # Если уже число (-100...), просто вернём
    try:
        return int(channel_id_setting)
    except Exception:
        pass
    # Если @username — спросим у API
    ch = bot.get_chat(channel_id_setting)  # требует, чтобы бот был админом канала
    return ch.id

CHANNEL_ID_NUM = _resolve_channel_id(settings.CHANNEL_ID)

def _resolve_linked_group_id(channel_id_setting: str) -> int | None:
    # вернёт -100... если у канала включены обсуждения
    ch = bot.get_chat(channel_id_setting)
    return getattr(ch, "linked_chat_id", None)

CHANNEL_ID_NUM = _resolve_channel_id(settings.CHANNEL_ID)
DISCUSS_CHAT_ID_NUM = _resolve_linked_group_id(settings.CHANNEL_ID)  # может быть None