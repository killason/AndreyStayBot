from app.loader import bot
from app.logging import logger
# Регистрация хэндлеров (важно импортировать, чтобы декораторы сработали)
from handlers import group_router, onboarding, callbacks, admin_commands   # noqa: F401

def main():
    logger.info("Bot starting polling...")
    try:
        info = bot.get_webhook_info()
        if info and getattr(info, "url", ""):
            logger.warning(f"[main] webhook is set: {info.url} -> deleting")
            bot.delete_webhook(drop_pending_updates=True)
    except Exception as e:
        logger.warning(f"[main] get_webhook_info failed: {e}")
    bot.infinity_polling(skip_pending=True, allowed_updates=[
        "message", "callback_query", "edited_message"
    ])

if __name__ == "__main__":
    main()
