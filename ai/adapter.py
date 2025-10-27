from app.config import settings
from ai.providers.provider_local import LocalSentiment
from ai.providers.provider_groq import GroqChat

# Инициализация провайдеров по .env
sentiment = LocalSentiment(model_id=settings.AI_SENTIMENT_MODEL_ID) if settings.AI_SENTIMENT_LOCAL else None
chat = GroqChat(api_key=settings.GROQ_API_KEY, model=settings.AI_MODEL_NAME)  # можно подменить потом

def analyze_sentiment(text: str) -> dict:
    """
    Возвращает: {"label": "positive|neutral|negative", "score": float, "model": str}
    """
    if sentiment is None:
        return {"label": "neutral", "score": 0.0, "model": "none"}
    return sentiment.analyze(text)

def generate_reply(prompt: str, system: str | None = None) -> str:
    """
    Простая обёртка под генерацию ответа/креатива.
    """
    return chat.complete(prompt=prompt, system=system)

