from sqlalchemy import Column, Integer, String
from app.models.base import Base


class User(Base):
    __tablename__ = 'users'
    id = Column(Integer(), primary_key=True)
    first_name = Column(String(200), nullable=False)
    last_name = Column(String(200), nullable=False)
    email = Column(String(200), nullable=False, unique=True)
    pass_hash = Column(String(200), nullable=False)

    @property
    def full_name(self):
        return f"{self.last_name} {self.first_name}"