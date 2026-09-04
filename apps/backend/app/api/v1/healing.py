from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def get_healing_records():
    return []
