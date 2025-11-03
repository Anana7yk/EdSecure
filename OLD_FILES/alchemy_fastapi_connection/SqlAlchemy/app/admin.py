from sqladmin import Admin, ModelView
from sqladmin.filters import AllUniqueStringValuesFilter
from app.db import engine
from app.models import User

class UserAdmin(ModelView, model=User):
    column_list = ["id", "first_name", "last_name", "email", "full_name"]
    column_searchable_list = ["first_name", "last_name", "email"]
    column_sortable_list = ["id", "email"]
    column_default_sort = ("id", True)

    column_filters = [
        AllUniqueStringValuesFilter(User.email),
        AllUniqueStringValuesFilter(User.first_name),
        AllUniqueStringValuesFilter(User.last_name),
    ]

    column_labels = {
        "id": "ID",
        "first_name": "Имя",
        "last_name": "Фамилия",
        "email": "Email",
        "full_name": "ФИО",
    }

    form_excluded_columns = ("pass_hash",)
    page_size = 20
    can_delete = True
    can_create = True
    can_edit = True

def setup_admin(app):
    admin = Admin(app=app, engine=engine, title="My Project Admin")
    admin.add_view(UserAdmin)
    return admin