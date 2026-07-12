from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from core.auth import get_current_user
from schemas.images import ImageOut
from services import supabase as db

router = APIRouter()

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


@router.post("/images", response_model=ImageOut)
async def post_images(image: Annotated[UploadFile, File()], user=Depends(get_current_user)):
    # only accept real images so nobody
    # can host executable content (HTML/SVG) under it.
    if not (image.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="file must be an image")

    data = await image.read()
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="image exceeds 5 MB")

    # uuid prefix keeps concurrent uploads of the same filename from colliding
    path = f"uploads/{uuid4()}-{image.filename}"

    public_url = db.upload_image(path, data, image.content_type)
    return ImageOut(image_url=public_url)
