from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
async def health():
    return {"status": "ok"}

@router.get("/readiness")
async def readiness():
    return {"status": "ready"}

@router.get("/version")
async def version():
    return {"version": "1.0.0", "name": "AtmoSense AI"}
