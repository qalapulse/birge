from aiogram import Router

from .common import router as common_router
from .user import router as user_router
from .admin import router as admin_router


def get_main_router() -> Router:
    root = Router()
    root.include_router(common_router)
    root.include_router(admin_router)
    root.include_router(user_router)
    return root
