from playhouse.db_url import connect
from peewee import Model
from app.config import settings

db = connect(settings.DB_URL)

class BaseModel(Model):
    class Meta:
        database = db
