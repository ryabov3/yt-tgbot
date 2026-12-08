from aiogram import Router

from handlers.inline import router as inline_router
from handlers.start import router as start_router


def get_main_router() -> Router:
    root = Router()
    root.include_router(start_router)
    root.include_router(inline_router)
    return root


__all__ = ["get_main_router"]
