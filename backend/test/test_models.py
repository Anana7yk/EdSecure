import uuid
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import *


@pytest.fixture(scope="function")
def db_engine():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    Session = sessionmaker(bind=db_engine)
    session = Session()
    yield session
    session.close()


def test_create_user(db_session):
    user = User(
        id=uuid.uuid4(),
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        pass_hash="hashed_password",
        role=UserRole.student,
    )
    db_session.add(user)
    db_session.commit()

    retrieved = db_session.query(User).filter_by(email="john@example.com").first()
    assert retrieved is not None
    assert retrieved.first_name == "John"
    assert retrieved.role == UserRole.student


def test_create_video(db_session):
    user = User(
        id=uuid.uuid4(),
        first_name="Alice",
        last_name="Smith",
        email="alice@example.com",
        pass_hash="hash",
    )
    db_session.add(user)
    db_session.commit()

    video = Video(
        id=uuid.uuid4(), title="Test Video", path="/path/to/video", owner_id=user.id
    )
    db_session.add(video)
    db_session.commit()

    retrieved = db_session.query(Video).filter_by(title="Test Video").first()
    assert retrieved is not None
    assert retrieved.owner_id == user.id
    assert retrieved.owner.first_name == "Alice"


def test_video_permission(db_session):
    user = User(
        id=uuid.uuid4(),
        first_name="Bob",
        last_name="Lee",
        email="bob@example.com",
        pass_hash="hash",
    )
    video = Video(id=uuid.uuid4(), title="Secure Video", path="/vid", owner_id=user.id)
    db_session.add_all([user, video])
    db_session.commit()

    perm = VideoPermission(
        user_id=user.id, video_id=video.id, can_view=True, can_download=False
    )
    db_session.add(perm)
    db_session.commit()

    retrieved_perm = (
        db_session.query(VideoPermission).filter_by(video_id=video.id).first()
    )
    assert retrieved_perm is not None
    assert retrieved_perm.can_view is True
    assert retrieved_perm.user.id == user.id
    assert retrieved_perm.video.id == video.id


def test_encryption_key(db_session):
    user = User(
        id=uuid.uuid4(),
        first_name="Carol",
        last_name="King",
        email="carol@example.com",
        pass_hash="hash",
    )
    video = Video(
        id=uuid.uuid4(), title="Encrypted Video", path="/vid2", owner_id=user.id
    )
    db_session.add_all([user, video])
    db_session.commit()

    key = EncryptionKey(video_id=video.id, key_value="secret_key", init_vector="iv")
    db_session.add(key)
    db_session.commit()

    retrieved_key = db_session.query(EncryptionKey).filter_by(video_id=video.id).first()
    assert retrieved_key is not None
    assert retrieved_key.key_value == "secret_key"
    assert retrieved_key.video.id == video.id
