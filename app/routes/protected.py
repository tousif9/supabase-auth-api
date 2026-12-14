"""Routes that need a valid access token. The guard does all the checking."""

from fastapi import APIRouter, Depends

from app.auth_guard import CurrentUser, require_user
from app.docs import UNAUTHORIZED, UNAVAILABLE

router = APIRouter(prefix="/protected", tags=["Protected"], responses={401: UNAUTHORIZED, 503: UNAVAILABLE})


@router.get("/profile", summary="Read private user profile data")
def profile(user: CurrentUser = Depends(require_user)):
    return {"id": user.id, "email": user.email, "created_at": user.created_at.isoformat()}


@router.get("/dashboard", summary="A second protected route that reuses the same guard")
def dashboard(user: CurrentUser = Depends(require_user)):
    return {"message": f"Welcome to your dashboard, {user.email}", "user_id": user.id}
