import json
from typing import Any, Dict, List
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self.user_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, user_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self.user_connections.setdefault(user_id, []).append(websocket)

    def disconnect(self, user_id: int, websocket: WebSocket) -> None:
        conns = self.user_connections.get(user_id, [])
        if websocket in conns:
            conns.remove(websocket)
        if not conns and user_id in self.user_connections:
            del self.user_connections[user_id]

    async def send_to_user(self, user_id: int, payload: Dict[str, Any]) -> None:
        conns = list(self.user_connections.get(user_id, []))
        dead: List[WebSocket] = []
        text = json.dumps(payload)
        for ws in conns:
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(user_id, ws)

    async def broadcast_all(self, payload: Dict[str, Any]) -> None:
        text = json.dumps(payload)
        for user_id, conns in list(self.user_connections.items()):
            for ws in list(conns):
                try:
                    await ws.send_text(text)
                except Exception:
                    self.disconnect(user_id, ws)


ws_manager = ConnectionManager()
