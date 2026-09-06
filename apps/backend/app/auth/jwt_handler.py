"""JWT creation and decoding utilities."""

from datetime import datetime, timedelta
from typing import Any, Dict, Optional, cast

from jose import jwt

from app.config import settings


def create_access_token(
    data: Dict[str, Any], expires_delta: Optional[timedelta] = None
) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_TTL_MINUTES)
    )
    to_encode.update({"exp": expire})
    return str(jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM))


def decode_access_token(token: str) -> Dict[str, Any]:
    return cast(
        Dict[str, Any],
        jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]),
    )
