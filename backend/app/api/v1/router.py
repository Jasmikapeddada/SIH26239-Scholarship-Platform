from fastapi import APIRouter

from app.api.v1 import admin_schemes, applications, auth, documents, notifications, public, schemes, students
from app.api.v1.health import readiness_router

api_router = APIRouter()
api_router.include_router(readiness_router)
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(public.router, prefix="/public", tags=["public"])
api_router.include_router(schemes.router, prefix="/schemes", tags=["schemes"])
api_router.include_router(admin_schemes.router, tags=["admin-schemes"])
api_router.include_router(students.router, prefix="/students/me", tags=["students"])
api_router.include_router(applications.router, prefix="/applications", tags=["applications"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
