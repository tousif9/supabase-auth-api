"""Routes that need a valid access token. The guard does all the checking."""

from fastapi import APIRouter, Depends

from app.auth_guard import CurrentUser, require_admin, require_user
from app.docs import ADMIN_OK, DASHBOARD_OK, PROFILE_OK, UNAUTHORIZED, UNAVAILABLE, error

router = APIRouter(prefix="/protected", tags=["Protected"], responses={401: UNAUTHORIZED, 503: UNAVAILABLE})


@router.get("/profile", summary="Read private user profile data", responses={200: PROFILE_OK})
def profile(user: CurrentUser = Depends(require_user)):
    return {"id": user.id, "email": user.email, "created_at": user.created_at.isoformat()}


@router.get("/dashboard", summary="A second protected route that reuses the same guard", responses={200: DASHBOARD_OK})
def dashboard(user: CurrentUser = Depends(require_user)):
    return {"message": f"Welcome to your dashboard, {user.email}", "user_id": user.id}


@router.get(
    "/admin",
    summary="Admin-only route: 403 for a logged-in user who is not an admin",
    responses={200: ADMIN_OK, 403: error("Logged in, but not an admin", "Admins only")},
)
def admin(user: CurrentUser = Depends(require_admin)):
    return {"message": f"Hello admin {user.email}"}
