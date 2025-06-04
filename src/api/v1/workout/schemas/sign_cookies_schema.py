from typing import List, Optional
from pydantic import BaseModel


class CloudFrontSignedUrl(BaseModel):
    cloudFrontPolicy: str
    cloudFrontSignature: str
    cloudFrontKeyPairId: str