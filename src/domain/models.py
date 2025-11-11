from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
import base64, re
ALLOWED_TYPES = {"image/jpeg","image/png","image/webp"}
class UploadRequest(BaseModel):
    filename: str
    content_type: str
    user_id: str
    data_base64: str
    tags: Optional[List[str]] = Field(default_factory=list)
    client_request_id: Optional[str] = None
    @field_validator('content_type')
    @classmethod
    def check_type(cls, v):
        if v not in ALLOWED_TYPES: raise ValueError("content_type not allowed")
        return v
    @field_validator('data_base64')
    @classmethod
    def check_b64(cls, v):
        try:
            base64.b64decode(v, validate=True)
        except Exception:
            raise ValueError("data_base64 invalid")
        return v
class ImageItem(BaseModel):
    image_id: str
    user_id: str
    filename: str
    content_type: str
    tags: List[str] = Field(default_factory=list)
    created_at: str
    s3_key: str
    download_url: Optional[str] = None
