"""Routes anyone can call, no token needed."""

from fastapi import APIRouter

from app.docs import PUBLIC_OK

router = APIRouter(prefix="/public", tags=["Public"])


@router.get("/info", summary="Read public, unprotected data", responses={200: PUBLIC_OK})
def info():
    return {"message": "Welcome stranger! This info is public."}
