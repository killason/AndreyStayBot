from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Telegram
    BOT_TOKEN: str
    ADMIN_ID: int
    CHANNEL_ID: str | int
    COMMENTS_CHAT_ID: int | None = None
    COMMENT_FALLBACK_TO_LAST: int         # 1 = привязываем свободные сообщения к последнему посту
    COMMENT_MATCH_WINDOW_MIN: int         # окно привязки свободных сообщений (минуты)

    # DB
    DB_URL: str = "sqlite:///./bot_data.sqlite3"

    # Links / Shortener
    USE_REDIRECT_SERVICE: bool = False
    BITLY_TOKEN: str | None = None
    # REDIRECT_BASE_URL: str | None = None
    # REDIRECT_API_KEY: str | None = None

    # AI
    AI_PROVIDER: str = "local"  # local|groq|openai
    AI_MODEL_NAME: str = "llama-3.1-8b-instant"  # для генерации (позже)
    GROQ_API_KEY: str | None = None
    # OPENAI_API_KEY: str | None = None

    # Sentiment (RU локально)
    AI_SENTIMENT_LOCAL: bool = True
    AI_SENTIMENT_MODEL_ID: str = "cointegrated/rubert-tiny2-russian-sentiment"
    AI_LANG_DEFAULT: str = "ru"
    AI_TIMEOUT_SEC: int = 20
    AI_AUTOREPLY_ENABLED: bool = True
    AI_MAX_REPLY_PER_THREAD: int = 3

    # Reports / Scheduler
    DAILY_REPORT_HOUR: int = 20
    TIMEZONE: str = "Asia/Almaty"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)

settings = Settings()
