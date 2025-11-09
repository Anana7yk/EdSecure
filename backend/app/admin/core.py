from sqladmin import Admin
from app.db.session import engine
from app.admin.views.user_admin import UserAdmin
from app.admin.views.video_admin import VideoAdmin
from app.admin.views.video_permission_admin import VideoPermissionAdmin

def setup_admin(app):
    """Инициализация SQLAdmin"""
    admin = Admin(
        app=app, 
        engine=engine, 
        title="My Project Admin",
        base_url="/admin"
    )

    # Регистрируем все ModelView
    admin.add_view(UserAdmin)
    admin.add_view(VideoAdmin)
    admin.add_view(VideoPermissionAdmin)

    return admin