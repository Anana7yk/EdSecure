from fastapi import APIRouter

api_router = APIRouter()


def _include_routers():
    # Import inside function to delay module evaluation and prevent circular import
    from app.api.v1.auth import router as auth_router
    from app.api.v1.storage import router as storage_router
    from app.api.v1.users import router as users_router
    from app.api.v1.video_permissions import router as permissions_router
    from app.api.v1.analytics import router as analytics_router

    api_router.include_router(auth_router, prefix="/auth", tags=["authentication"])
    api_router.include_router(storage_router, prefix="/storage", tags=["storage"])
    api_router.include_router(users_router, prefix="/users", tags=["users"])
    api_router.include_router(
        permissions_router, prefix="/videos", tags=["video_permissions"]
    )
    api_router.include_router(analytics_router, prefix="/analytics", tags=["analytics"])


_include_routers()
