from core.db import db
from core.models import Post, Comment, User, Rating

def col_exists(table, col):
    rows = db.execute_sql(f'PRAGMA table_info("{table}")').fetchall()
    return any(r[1] == col for r in rows)

def migrate():
    with db:
        if db.is_closed():
            db.connect()
        # если таблица постов не существует (на случай чистой БД)
        db.create_tables([Post], safe=True)
        db.create_tables([Comment], safe=True)
        db.create_tables([User], safe=True)
        db.create_tables([Rating], safe=True)

if __name__ == "__main__":
    migrate()
