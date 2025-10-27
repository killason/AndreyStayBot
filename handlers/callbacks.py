from telebot.types import CallbackQuery
from app.loader import bot
from core.models import User, Post, Rating
from core.db import db
from peewee import fn
from keyboards.inline import RATING_EMOJI

@bot.callback_query_handler(func=lambda c: c.data in {"sub_on", "sub_off", "more"})
def on_cb_basic(cq: CallbackQuery):
    if cq.data == "sub_on":
        with db.atomic():
            u, _ = User.get_or_create(id=cq.from_user.id)
            u.consent_dm = True
            u.save()
        bot.answer_callback_query(cq.id, "Подписка включена")
    elif cq.data == "sub_off":
        with db.atomic():
            u, _ = User.get_or_create(id=cq.from_user.id)
            u.consent_dm = False
            u.save()
        bot.answer_callback_query(cq.id, "Подписка выключена")
    elif cq.data == "more":
        bot.answer_callback_query(cq.id, "Скоро добавим подробности 🙂", show_alert=False)


@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith(("rate:", "want:")))
def on_cb_rate_or_want(cq: CallbackQuery):
    try:
        kind, payload = cq.data.split(":", 1)
    except ValueError:
        bot.answer_callback_query(cq.id)
        return

    if kind == "rate":
        # формат: rate:{post_id}:{value}
        try:
            post_id_str, value_str = payload.split(":")
            post_id = int(post_id_str)
            value = int(value_str)
            if value < 1 or value > 5:
                raise ValueError
        except Exception:
            bot.answer_callback_query(cq.id, "Некорректная оценка")
            return

        with db.atomic():
            # гарантируем наличие пользователя
            u, _ = User.get_or_create(
                tg_id=cq.from_user.id,
                defaults={
                    "username": cq.from_user.username or "",
                    "first_name": getattr(cq.from_user, "first_name", "") or "",
                    "last_name": getattr(cq.from_user, "last_name", "") or "",
                },
            )
            # гарантируем наличие поста
            p = Post.get_or_none(Post.id == post_id)
            if not p:
                bot.answer_callback_query(cq.id, "Пост не найден")
                return
            # upsert: одна оценка на пользователя/пост
            r = Rating.get_or_none((Rating.post_ref == p) & (Rating.user_ref == u))
            if r:
                r.value = value
                r.save()
                created = False
            else:
                Rating.create(post_ref=p, user_ref=u, value=value)
                created = True

            # агрегаты (по желанию, можно в отчёты)
            cnt = Rating.select().where(Rating.post_ref == p).count()
            avg = Rating.select(fn.AVG(Rating.value)).where(Rating.post_ref == p).scalar()  # type: ignore

        bot.answer_callback_query(
            cq.id,
            RATING_EMOJI.get(value, "⭐")
        )

    elif kind == "want":
        # обработаем позже (по вашему плану) — здесь только подтверждение
        bot.answer_callback_query(cq.id, "Заявка «Хочу» принята. Скоро свяжемся!")