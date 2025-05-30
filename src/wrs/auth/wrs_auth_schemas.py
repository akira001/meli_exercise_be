from typing import Optional

from pydantic import BaseModel


class WRSTokenResponse(BaseModel):
    accessToken: str
    refreshToken: Optional[str]

class WRSTokenData(BaseModel):
    clientSecret: str
    iat: int
    exp: int
