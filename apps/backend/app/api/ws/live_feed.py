from fastapi import APIRouter, WebSocket

router = APIRouter()

@router.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json({"type": "connection", "status": "connected"})
    await websocket.close()
