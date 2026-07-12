from fastapi import APIRouter, Depends

from core.auth import get_current_user
from schemas.me import MeOut

router = APIRouter()


@router.get("/me", response_model=MeOut)
def auth_verification(user=Depends(get_current_user)):
    return MeOut(user_id=user["sub"], email=user["email"])
