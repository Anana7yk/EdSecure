from sqladmin import Admin
from app.db.session import engine
from app.admin.views.user_admin import UserAdmin

def setup_admin(app):
    """Инициализация SQLAdmin"""
    admin = Admin(
        app=app, 
        engine=engine, 
        title="My Project Admin",
        base_url="/admin"  # Опционально: кастомный URL
    )

    # Регистрируем все ModelView классы
    admin.add_view(UserAdmin)

    # В будущем добавляем другие админ-классы:
    # admin.add_view(ProductAdmin)
    # admin.add_view(OrderAdmin)

    return admin