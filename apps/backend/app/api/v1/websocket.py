"""WebSocket Connection Manager and Endpoint for real-time telemetry streaming.

Manages active client connections, enforces per-IP limits, handles heartbeat pings,
and broadcasts live OBSERVATION_PROCESSED events to connected UI dashboards.
"""

import logging
from typing import Any, Dict, List, Optional

import jwt
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status

from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


class ConnectionManager:
    """Manages active WebSocket connections across client subscribers."""

    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []
        self._ip_counts: Dict[str, int] = {}

    async def connect(self, websocket: WebSocket, client_ip: str) -> bool:
        """Accepts incoming WebSocket connection if IP limit is not exceeded."""
        current_count = self._ip_counts.get(client_ip, 0)
        if current_count >= settings.WS_MAX_CONNECTIONS_PER_IP:
            logger.warning("Rejected WebSocket connection from %s: IP limit reached", client_ip)
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return False

        await websocket.accept()
        self.active_connections.append(websocket)
        self._ip_counts[client_ip] = current_count + 1
        logger.info(
            "WebSocket connected from %s (active total=%d)", client_ip, len(self.active_connections)
        )
        return True

    def disconnect(self, websocket: WebSocket, client_ip: str) -> None:
        """Removes WebSocket connection on disconnect."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if client_ip in self._ip_counts:
            self._ip_counts[client_ip] = max(0, self._ip_counts[client_ip] - 1)
        logger.info(
            "WebSocket disconnected from %s (active total=%d)",
            client_ip,
            len(self.active_connections),
        )

    async def broadcast(self, message: Dict[str, Any]) -> None:
        """Broadcasts JSON payload to all connected clients."""
        if not self.active_connections:
            return

        disconnected = []
        for ws in self.active_connections:
            try:
                await ws.send_json(message)
            except Exception:
                disconnected.append(ws)

        for ws in disconnected:
            if ws in self.active_connections:
                self.active_connections.remove(ws)


ws_manager = ConnectionManager()


@router.websocket("/live")
async def websocket_live_endpoint(
    websocket: WebSocket, token: Optional[str] = Query(None)
) -> None:
    """Real-time WebSocket endpoint streaming live QC observation events."""
    client_ip = websocket.client.host if websocket.client else "127.0.0.1"

    # Authenticate JWT token before establishing connection
    if not token:
        logger.warning("Rejected WebSocket connection from %s: Missing token", client_ip)
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        if not payload.get("sub"):
            raise ValueError("Invalid subject in token")
    except Exception as exc:
        logger.warning("Rejected WebSocket connection from %s: Invalid token (%s)", client_ip, exc)
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    connected = await ws_manager.connect(websocket, client_ip)
    if not connected:
        return

    try:
        while True:
            # Receive client ping or heartbeat
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, client_ip)
    except Exception as exc:
        logger.error("WebSocket endpoint error: %s", exc)
        ws_manager.disconnect(websocket, client_ip)
