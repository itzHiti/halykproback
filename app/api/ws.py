"""WebSocket realtime channels (FRONTEND.md §4).

Clients connect and only *receive* events; any inbound frames are ignored (used to
keep the socket open / detect disconnects). Payloads carry the full row:

    {"type": "deal.updated",    "data": {<full deal>}}
    {"type": "message.created", "data": {<full message>}}
    {"type": "deal.created",    "data": {<full deal>}}
"""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.realtime import manager

router = APIRouter(tags=["Realtime"])


@router.websocket("/ws/deals/{room_code}")
async def deal_channel(websocket: WebSocket, room_code: str) -> None:
    await manager.connect_deal(room_code, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect_deal(room_code, websocket)


@router.websocket("/ws/expert/deals")
async def expert_channel(websocket: WebSocket) -> None:
    await manager.connect_expert(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect_expert(websocket)
