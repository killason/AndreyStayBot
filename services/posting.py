from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from app.loader import bot
from app.config import settings
from core.models import Post
from core.db import db
from keyboards.inline import post_actions_kb, rating_kb
from utils.formatting import render_post_template

def post_to_channel(text: str, url: str | None = None) -> Post:
    markup = post_actions_kb(url) if url else None
    msg = bot.send_message(settings.CHANNEL_ID, text, reply_markup=markup)
    with db.atomic():
        post = Post.create(channel_msg_id=msg.message_id, text=text)
    return post

def post_template_to_channel(*, title: str, body: str, link: str | None) -> Post:
    text = render_post_template(title=title, body=body, link=link)
    # сначала создаём запись Post, чтобы был post.id для callback'ов
    with db.atomic():
        post = Post.create(channel_msg_id=0, text=text)
    # теперь публикуем, имея post.id
    msg = bot.send_message(settings.CHANNEL_ID, text, reply_markup=rating_kb(post.id))
    post.channel_msg_id = msg.message_id
    post.save()
    return post
