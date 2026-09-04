from fastapi import APIRouter

router = APIRouter()

@router.post("/")
async def ingest_observation():
    return {"status": "accepted"}
