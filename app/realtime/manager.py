"""In-process WebSocket connection manager (FRONTEND.md §4).

Two channel kinds:

* per-deal rooms keyed by ``room_code`` — receive ``deal.updated`` and
  ``message.created`` events;
* a single expert-dashboard channel — receives ``deal.created`` and ``deal.updated``.

This is single-process pub/sub (sufficient for the MVP). For horizontal scaling,
swap the in-memory sets for a Redis pub/sub backend behind the same interface.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._deal_rooms: dict[str, set[WebSocket]] = defaultdict(set)
        self._expert_clients: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect_deal(self, room_code: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._deal_rooms[room_code].add(websocket)

    async def connect_expert(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._expert_clients.add(websocket)

    async def disconnect_deal(self, room_code: str, websocket: WebSocket) -> None:
        async with self._lock:
            self._deal_rooms.get(room_code, set()).discard(websocket)

    async def disconnect_expert(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._expert_clients.discard(websocket)

    async def broadcast_deal(self, room_code: str, payload: dict[str, Any]) -> None:
        async with self._lock:
            targets = list(self._deal_rooms.get(room_code, set()))
        await self._send_all(targets, payload)

    async def broadcast_expert(self, payload: dict[str, Any]) -> None:
        async with self._lock:
            targets = list(self._expert_clients)
        await self._send_all(targets, payload)

    async def _send_all(self, targets: list[WebSocket], payload: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_json(payload)
            except Exception:  # noqa: BLE001 — drop broken sockets, keep broadcasting
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._expert_clients.discard(ws)
                    for room in self._deal_rooms.values():
                        room.discard(ws)


# Module-level singleton shared by routes and event helpers.
manager = ConnectionManager()
