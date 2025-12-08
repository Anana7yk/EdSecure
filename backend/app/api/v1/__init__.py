from fastapi import APIRouter

api_router = APIRouter()


# Import inside function to delay module evaluation and prevent circular import
from app.api.v1.auth import router as auth_router
from app.api.v1.storage import router as storage_router
from app.api.v1.users import router as users_router
from app.api.v1.videos import router as videos_router
from app.api.v1.video_permissions import router as permissions_router

api_router.include_router(auth_router, prefix="/auth", tags=["authentication"])
api_router.include_router(storage_router, prefix="/storage", tags=["storage"])
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(videos_router, prefix="/videos", tags=["videos"])
api_router.include_router(
    permissions_router, prefix="/video_permissions", tags=["video_permissions"]
)
