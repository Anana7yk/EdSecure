from sqladmin import ModelView
from sqladmin.filters import AllUniqueStringValuesFilter, StaticValuesFilter
from app.models import User, UserRole


class UserAdmin(ModelView, model=User):
    column_list = ["id", "first_name", "last_name", "email", "role"]
    column_searchable_list = ["first_name", "last_name", "email"]
    column_sortable_list = ["id", "email"]
    column_default_sort = ("id", True)

    column_filters = [
        AllUniqueStringValuesFilter(User.email),
        AllUniqueStringValuesFilter(User.first_name),
        AllUniqueStringValuesFilter(User.last_name),
        StaticValuesFilter(
            User.role,
            values=[(role.value, role.name.capitalize()) for role in UserRole],
            title="Роль пользователя",
        ),
    ]

    column_labels = {
        "id": "ID",
        "first_name": "Имя",
        "last_name": "Фамилия",
        "email": "Email",
        "role": "Роль",
    }

    page_size = 20
    can_delete = True
    can_create = True
    can_edit = True
