from fastapi import APIRouter

api_router = APIRouter()


def _include_routers():
    # Import inside function to delay module evaluation and prevent circular import
    from .auth import router as auth_router
    from .storage import router as storage_router
    from .users import router as users_router

    api_router.include_router(auth_router, prefix="/auth", tags=["authentication"])
    api_router.include_router(storage_router, prefix="/storage", tags=["storage"])
    api_router.include_router(users_router, tags=["users"])


_include_routers()
