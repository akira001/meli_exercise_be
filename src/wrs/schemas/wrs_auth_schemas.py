from typing import Optional

from src.core.commons.camel_case_model import CamelCaseModel


class WRSTokenResponse(CamelCaseModel):
    accessToken: str
    refreshToken: Optional[str]


class WRSTokenData(CamelCaseModel):
    clientSecret: str
    iat: int
    exp: int
