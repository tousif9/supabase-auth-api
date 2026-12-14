"""Routes anyone can call, no token needed."""

from fastapi import APIRouter

router = APIRouter(prefix="/public", tags=["Public"])


@router.get("/info", summary="Read public, unprotected data")
def info():
    return {"message": "Welcome stranger! This info is public."}
