from pydantic import BaseModel


class ImageOut(BaseModel):
    image_url: str
