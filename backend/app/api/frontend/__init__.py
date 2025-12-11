from fastapi import APIRouter

frontend_router = APIRouter()


def _include_routers():
    from app.api.frontend.player import router as player_router
    from app.api.frontend.media import router as media_router

    frontend_router.include_router(
        player_router, prefix="/player", tags=["video_player"]
    )
    frontend_router.include_router(media_router, prefix="/media", tags=["media"])


_include_routers()
