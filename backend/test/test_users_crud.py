import pytest
from uuid import uuid4

from fastapi import HTTPException

from app.api.v1.video_permissions import _is_owner_or_admin
from app.api.v1.dependencies import require_roles
from app.models import UserRole


class DummyUser:
    def __init__(self, id, role):
        self.id = id
        self.role = role


class DummyVideo:
    def __init__(self, owner_id):
        self.owner_id = owner_id


@pytest.mark.parametrize(
    "user_role, user_is_owner, expected",
    [
        (UserRole.admin, False, True),    # админ всегда имеет право
        (UserRole.teacher, True, True),   # владелец + teacher имеет право
        (UserRole.student, True, False),  # владелец но student — не имеет право
        (UserRole.teacher, False, False), # teacher, но не владелец — не имеет право
    ],
)
def test__is_owner_or_admin_variants(user_role, user_is_owner, expected):
    user_id = uuid4()
    owner_id = user_id if user_is_owner else uuid4()
    user = DummyUser(id=user_id, role=user_role)
    video = DummyVideo(owner_id=owner_id)

    assert _is_owner_or_admin(user, video) is expected


def test_require_roles_allows_and_denies():
    # фабрика зависимости: разрешаем teacher и admin
    dep = require_roles("teacher", "admin")

    admin = DummyUser(id=uuid4(), role=UserRole.admin)
    teacher = DummyUser(id=uuid4(), role=UserRole.teacher)
    student = DummyUser(id=uuid4(), role=UserRole.student)

    # вызываем возвращённую функцию напрямую — она должна вернуть пользователя при допуске
    assert dep(current_user=admin) is admin
    assert dep(current_user=teacher) is teacher

    # для student должна быть поднята HTTPException с 403
    with pytest.raises(HTTPException) as excinfo:
        dep(current_user=student)
    assert excinfo.value.status_code == 403