import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.db import SessionLocal, engine, Base
from app.models import User

def add_users():
    db = SessionLocal()
    try:
        users = [
            User(first_name="Ivan", last_name="Ivanov", email="ivan@example.com", pass_hash="secret1"),
            User(first_name="Olga", last_name="Petrova", email="olga@example.com", pass_hash="secret2"),
            User(first_name="Sergey", last_name="Sidorov", email="sergey@example.com", pass_hash="secret3"),
        ]
        for u in users:
            exists = db.query(User).filter(User.email == u.email).first()
            if not exists:
                db.add(u)
        db.commit()
        print("Users added / already existed.")
    except Exception as e:
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    add_users()
