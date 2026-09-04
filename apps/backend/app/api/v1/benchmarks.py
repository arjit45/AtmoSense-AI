from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def get_benchmark_results():
    return []

@router.post("/trigger")
async def trigger_benchmark():
    return {"status": "triggered"}
