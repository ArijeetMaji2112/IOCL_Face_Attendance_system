from typing import Optional
from pydantic import BaseModel

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    sub: Optional[str] = None
    type: str = "user" # user or device

class DeviceLogin(BaseModel):
    device_id: str
    secret_key: str
