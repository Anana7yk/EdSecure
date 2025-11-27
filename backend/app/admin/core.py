from sqladmin import Admin
from sqladmin.authentication import AuthenticationBackend
from fastapi import Request, Response
from fastapi.responses import RedirectResponse
from app.db.session import engine
from app.admin.views import UserAdmin, VideoAdmin, VideoPermissionAdmin
from app.core.config import settings


class AdminAuth(AuthenticationBackend):
    def __init__(self, secret_key: str):
        super().__init__(secret_key)

    async def login(self, request: Request) -> Response:
        form = await request.form()
        username = form.get("username")
        password = form.get("password")

        if username == settings.ADMIN_LOGIN and password == settings.ADMIN_PASSWORD:
            request.session["token"] = "ok"
            return RedirectResponse(url="/admin", status_code=302)
        else:
            return False

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        token = request.session.get("token")
        return bool(token)


def setup_admin(app):
    """Инициализация SQLAdmin"""
    admin = Admin(
        app=app,
        engine=engine,
        authentication_backend=AdminAuth(secret_key=settings.ADMIN_SECRET_KEY),
    )

    admin.add_view(UserAdmin)
    admin.add_view(VideoAdmin)
    admin.add_view(VideoPermissionAdmin)

    return admin
