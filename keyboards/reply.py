from telebot.types import ReplyKeyboardMarkup, KeyboardButton
from app.config import settings

def user_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton("📌 Помощь"))
    kb.add(KeyboardButton("📰 Меню канала"))
    return kb

def admin_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton("➕ Опубликовать пост"))
    kb.add(KeyboardButton("📈 Отчёт за сегодня"))
    kb.add(KeyboardButton("⚙️ Админ-помощь"))
    return kb

def choose_kb(user_id: int) -> ReplyKeyboardMarkup:
    return admin_kb() if user_id == settings.ADMIN_ID else user_kb()
