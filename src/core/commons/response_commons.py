from typing import Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Message(BaseModel):
    description: Optional[str] = None
    code: Optional[int] = None
    details: Optional[str] = None


class CommonResponse(BaseModel):
    message: Message
    data: T
    totalPages: Optional[int] = None
    success: bool
