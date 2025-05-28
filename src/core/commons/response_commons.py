from typing import TypeVar, Optional

from pydantic import BaseModel

T = TypeVar('T')

class Message(BaseModel):
    description: str
    code: Optional[int] = None
    details: Optional[str] = None

class CommonResponse(BaseModel):
    message: Message
    data: T
    totalPages: Optional[int] = None
    success: bool
