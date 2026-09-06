from typing import Any, Dict, List

from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def get_observations() -> List[Dict[str, Any]]:
    return []
