from sqladmin import ModelView
from sqladmin.filters import AllUniqueStringValuesFilter, StaticValuesFilter
from app.models import Video, VideoStatus


class VideoAdmin(ModelView, model=Video):
    column_list = ["id", "title", "status", "owner"]
    column_searchable_list = ["title"]
    column_sortable_list = ["id", "created_at", "title"]

    column_filters = [
        AllUniqueStringValuesFilter(Video.title),
        StaticValuesFilter(
            Video.status,
            values=[(status.value, status.name.capitalize()) for status in VideoStatus],
            title="Статус видео",
        ),
        AllUniqueStringValuesFilter(Video.owner_id),
    ]

    column_labels = {
        "id": "ID",
        "title": "Название",
        "status": "Статус",
        "owner": "Владелец",
    }

    page_size = 20
    can_delete = True
    can_create = True
    can_edit = True
