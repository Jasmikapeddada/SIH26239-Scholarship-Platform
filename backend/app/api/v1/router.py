from fastapi import APIRouter

from app.api.v1.health import readiness_router

api_router = APIRouter()
api_router.include_router(readiness_router)
