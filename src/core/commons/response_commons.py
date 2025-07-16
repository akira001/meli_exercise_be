from typing import Optional, TypeVar, Generic, List

from pydantic import BaseModel, Field
from pydantic.generics import GenericModel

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

class PaginatedResponse(BaseModel):
    message: Message
    page: int = 1
    size: int = 20
    total: int = 0
    data: List[T] = Field(default_factory=list)
