from sqladmin import ModelView
from sqladmin.filters import AllUniqueStringValuesFilter
from app.models import VideoPermission


class VideoPermissionAdmin(ModelView, model=VideoPermission):
    column_list = [
        "id",
        "video",
        "user",
        "can_edit",
        "can_delete",
        "valid_from",
        "valid_until",
    ]
    column_searchable_list = []
    column_sortable_list = ["id", "valid_from", "valid_until"]
    column_default_sort = ("id", True)

    column_filters = [
        AllUniqueStringValuesFilter(VideoPermission.video_id),
        AllUniqueStringValuesFilter(VideoPermission.user_id),
    ]

    column_labels = {
        "id": "ID",
        "video": "Видео",
        "user": "Пользователь",
        "can_edit": "Можно редактировать",
        "can_delete": "Можно удалить",
        "valid_from": "Дата и время начала действия прав",
        "valid_until": "Дата и время окончания действия прав",
    }

    page_size = 20
    can_delete = True
    can_create = True
    can_edit = True
