from fastapi import APIRouter

from domain import board_routes, copy_routes, recheck_routes

router=APIRouter()
router.include_router(board_routes.router)
router.include_router(copy_routes.router)
router.include_router(recheck_routes.router)
