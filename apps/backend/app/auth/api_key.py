"""API key validation dependency for device authentication."""
import bcrypt
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.models.device_token import DeviceToken

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(
    api_key: str = Security(api_key_header),
    db: AsyncSession = Depends(get_db),
) -> str:
    """
    Verify an incoming device API key against the device_token table.
    Returns the station_id associated with the valid token.
    Raises 401 if missing, invalid or inactive.
    """
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header",
        )

    # Fetch all active tokens (small table — indexing handles scale)
    result = await db.execute(
        select(DeviceToken).where(DeviceToken.is_active == True)  # noqa: E712
    )
    tokens = result.scalars().all()

    # bcrypt comparison — constant-time safe
    for token_row in tokens:
        if token_row.token_hash is not None and bcrypt.checkpw(
            api_key.encode(), token_row.token_hash.encode()
        ):
            return token_row.station_id

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or inactive API key",
    )

