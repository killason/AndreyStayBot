from peewee import (
    AutoField, IntegerField, TextField, CharField, BooleanField,
    DateTimeField, ForeignKeyField, FloatField, CompositeKey, BigIntegerField
)
from datetime import datetime
from core.db import BaseModel

class User(BaseModel):
    id = IntegerField(primary_key=True)       # tg user_id
    tg_id = BigIntegerField(unique=True)
    username = CharField(null=True)
    first_name = CharField(null=True)
    last_name = CharField(null=True)
    consent_dm = BooleanField(default=False)
    created_at = DateTimeField(default=datetime.utcnow)

class Post(BaseModel):
    id = AutoField()
    channel_msg_id = IntegerField()                  # id сообщения в канале
    text = TextField()                               # текст/подпись поста (для fallback-матчинга)
    created_at = DateTimeField(default=datetime.utcnow)
    comments_count = IntegerField(default=0)         # счётчик комментариев
    group_msg_id = IntegerField(null=True)         # id сообщения в группе обсуждений
    group_root_msg_id = IntegerField(null=True)      # id корневого автопоста в группе
    thread_id = IntegerField(null=True)              # запас на случай включения Тем

class Comment(BaseModel):
    id = AutoField()
    post_ref = ForeignKeyField(Post, backref="comments", on_delete="CASCADE")
    chat_id = BigIntegerField()                      # id группы обсуждений
    tg_message_id = IntegerField()                   # id комментария в группе
    from_user_ref = ForeignKeyField(User, backref="comments", null=True, on_delete="SET NULL")
    from_user_id = BigIntegerField()                 # дублируем для удобства
    from_username = CharField(null=True)
    content_type = CharField()                       # text/photo/video/voice/sticker/...
    text = TextField(null=True)                      # текст/подпись если есть
    file_id = TextField(null=True)                   # основной file_id (если применимо)
    extra_json = TextField(null=True)                # доп.структура (размеры, длительность и т.д.)
    created_at = DateTimeField(default=datetime.utcnow)

class Sentiment(BaseModel):
    id = AutoField()
    comment_ref = ForeignKeyField(Comment, backref="sentiment", on_delete="CASCADE")
    label = CharField()                       # positive | neutral | negative
    score = FloatField(default=0.0)
    model = CharField()
    created_at = DateTimeField(default=datetime.utcnow)

class ShortLink(BaseModel):
    id = AutoField()
    provider_id = CharField()                 # id/slug у провайдера
    target_url = TextField()
    created_at = DateTimeField(default=datetime.utcnow)

class Click(BaseModel):
    id = AutoField()
    shortlink_ref = ForeignKeyField(ShortLink, backref="clicks", on_delete="CASCADE")
    ts = DateTimeField(default=datetime.utcnow)
    ip_hash = CharField(null=True)
    ua_hash = CharField(null=True)
    country = CharField(null=True)
    user_id_opt = IntegerField(null=True)     # если знаем TG user_id

class AiJob(BaseModel):
    id = AutoField()
    kind = CharField()                        # sentiment|auto_reply|caption|daily_tips
    payload_json = TextField()
    status = CharField(default="queued")      # queued|running|done|error
    created_at = DateTimeField(default=datetime.utcnow)
    started_at = DateTimeField(null=True)
    finished_at = DateTimeField(null=True)
    error = TextField(null=True)

class AiLog(BaseModel):
    id = AutoField()
    scope = CharField()                       # provider/model/endpoint
    prompt_hash = CharField(null=True)
    model = CharField(null=True)
    tokens = IntegerField(default=0)
    cost = FloatField(default=0.0)
    latency_ms = IntegerField(default=0)
    created_at = DateTimeField(default=datetime.utcnow)

class DailyStats(BaseModel):
    id = AutoField()
    date = CharField(unique=True)             # YYYY-MM-DD
    posts = IntegerField(default=0)
    comments = IntegerField(default=0)
    clicks = IntegerField(default=0)
    positive = IntegerField(default=0)
    neutral = IntegerField(default=0)
    negative = IntegerField(default=0)
    top_post_ref = ForeignKeyField(Post, null=True, backref="as_top")

class Rating(BaseModel):
    id = AutoField()
    post_ref = ForeignKeyField(Post, backref="ratings", on_delete="CASCADE")
    user_ref = ForeignKeyField(User, backref="ratings", on_delete="CASCADE")
    value = IntegerField()  # 1..5
    created_at = DateTimeField(default=datetime.utcnow)

    class Meta:
        indexes = (
            (('post_ref', 'user_ref'), True),  # уникальная связка: один рейтинг от пользователя на пост
        )
