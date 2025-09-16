from typing import List, Optional, TypeVar

from pydantic import BaseModel, Field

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


class PaginatedAnyResponse(BaseModel):
    message: Message
    page: int = 1
    size: int = 20
    total: int = 0
    data: T = Field(default_factory=list)
