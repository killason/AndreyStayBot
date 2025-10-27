from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

RATING_EMOJI = {1: "😡", 2: "😕", 3: "😐", 4: "🙂", 5: "🤩"}
COM_DICT = {
    1: "Комментарий",
    2: "Комментария",
    3: "Комментария",
    4: "Комментария",
    5: "Комментариев",
    6: "Комментариев",
    7: "Комментариев",
    8: "Комментариев",
    9: "Комментариев",
    10: "Комментариев",
    11: "Комментариев",
    12: "Комментариев",
    13: "Комментариев",
    14: "Комментариев",
    15: "Комментариев",
    16: "Комментариев",
    17: "Комментариев",
    18: "Комментариев",
    19: "Комментариев",
    20: "Комментариев"
}

def link_button(text: str, url: str) -> InlineKeyboardMarkup:
    m = InlineKeyboardMarkup()
    m.add(InlineKeyboardButton(text, url=url))
    return m

def subscribe_buttons() -> InlineKeyboardMarkup:
    m = InlineKeyboardMarkup()
    m.add(InlineKeyboardButton("🔔 Подписаться на ЛС-уведомления", callback_data="sub_on"))
    m.add(InlineKeyboardButton("🔕 Отписаться", callback_data="sub_off"))
    return m

def post_actions_kb(target_url: str) -> InlineKeyboardMarkup:
    m = InlineKeyboardMarkup()
    m.add(InlineKeyboardButton("🔥 Перейти", url=target_url))
    m.add(InlineKeyboardButton("ℹ️ Подробнее", callback_data="more"))
    return m

def rating_kb(post_id: int, comments_url: str | None = None, comments_count: int | None = None) -> InlineKeyboardMarkup:
    m = InlineKeyboardMarkup(row_width=5)
    buttons = [InlineKeyboardButton(RATING_EMOJI[i], callback_data=f"rate:{post_id}:{i}") for i in range(1, 6)]
    m.add(*buttons)
    m.add(InlineKeyboardButton("🔥 Хочу себе", callback_data=f"want:{post_id}"))
    if comments_url:
        label = f"💬 {comments_count} {COM_DICT[comments_count]}" if (isinstance(comments_count, int)) else "💬 Обсуждение"
        m.add(InlineKeyboardButton(label, url=comments_url))
    return m