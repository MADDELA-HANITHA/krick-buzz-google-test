import asyncio
import json
from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class WebSocketManager:
    """Manages match-specific WebSocket rooms and reliable sequence-ordered broadcasting."""

    def __init__(self) -> None:
        self._rooms: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, match_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._rooms[match_id].add(websocket)

    async def disconnect(self, match_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            room = self._rooms.get(match_id)
            if room and websocket in room:
                room.discard(websocket)
                if not room:
                    self._rooms.pop(match_id, None)

    async def send_personal(self, websocket: WebSocket, payload: dict[str, Any]) -> None:
        await websocket.send_text(json.dumps(payload, default=str))

    async def broadcast(self, match_id: str, payload: dict[str, Any]) -> None:
        async with self._lock:
            targets = list(self._rooms.get(match_id, set()))
        if not targets:
            return
        message = json.dumps(payload, default=str)
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                room = self._rooms.get(match_id)
                if room:
                    for ws in dead:
                        room.discard(ws)

    def total_connections(self) -> int:
        return sum(len(room) for room in self._rooms.values())

    def match_connections(self, match_id: str) -> int:
        return len(self._rooms.get(match_id, set()))


ws_manager = WebSocketManager()
