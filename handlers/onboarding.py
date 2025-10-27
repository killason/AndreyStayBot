from telebot.types import Message
from app.loader import bot
from app.config import settings
from core.models import User
from core.db import db
from keyboards.reply import choose_kb

@bot.message_handler(commands=["start"])
def cmd_start(message: Message):
    with db.atomic():
        User.get_or_create(id=message.from_user.id, defaults={
            "username": message.from_user.username or "",
            "consent_dm": True
        })
    bot.send_message(
        message.chat.id,
        "👋 Привет! Я канал-ассистент.\nКоманды: /help\nМеню ниже.",
        reply_markup=choose_kb(message.from_user.id)
    )

@bot.message_handler(commands=["help"])
def cmd_help(message: Message):
    bot.send_message(message.chat.id,
        "<b>Команды</b>:\n",
        reply_markup=choose_kb(message.from_user.id)
    )

# @bot.message_handler(commands=["menu"])
# def cmd_menu(message: Message):
#     bot.send_message(message.chat.id, "Меню обновлено.", reply_markup=choose_kb(message.from_user.id))

# # Примеры реакций на кнопки Reply
# @bot.message_handler(func=lambda m: m.text == "📌 Помощь")
# def on_help_btn(message: Message):
#     cmd_help(message)

# @bot.message_handler(func=lambda m: m.text == "📰 Меню канала")
# def on_channel_menu(message: Message):
#     bot.send_message(message.chat.id, "Открываю меню (демо).")

