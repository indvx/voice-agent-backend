import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from pipecat.runner.utils import parse_telephony_websocket

from core.database import get_db
from enumeration.calls import CallStatus
from services.call_service import CallService
from sqlalchemy.orm import Session
import typing as t
from voice.bot import VoiceBot
from api.v1.customers import router as customers_router
from api.v1.calls import router as calls_router

load_dotenv()

app = FastAPI()
logger = logging.getLogger(__name__)

app.include_router(customers_router, prefix="/api/v1")
app.include_router(calls_router, prefix="/api/v1")

@app.get("/")
async def home():
    return {"message": "AI Voice Agent API is running"}


@app.websocket("/ws")
async def websocket(
    websocket: WebSocket,
    db: Session = Depends(get_db)
):
    await websocket.accept()
    call_sid = None
    call_status = CallStatus.FAILED
    call_service = CallService(db)

    try:
        transport_type, call_data = await parse_telephony_websocket(websocket)

        if transport_type != "exotel":
            logger.warning("Unsupported transport: %s", transport_type)
            await websocket.close(code=1003)
            return

        call_sid = call_data.get("call_id") or call_data.get("call_sid")
        logger.info("Incoming call: %s", call_sid)

        customer, call = call_service.handle_call_start(call_data)
        
        bot = VoiceBot(websocket=websocket, call_data=call_data, customer=customer)
        
        logger.info("Before starting voice bot")
        await bot.run()
        logger.info("Voice bot finished")
        
        call_status = CallStatus.COMPLETED

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected: %s", call_sid)
        call_status = CallStatus.COMPLETED

    except Exception:
        logger.exception("Error while processing call: %s", call_sid)
        call_status = CallStatus.FAILED

    finally:
        logger.info("Starting call finalization: %s", call_sid)
        if call_sid:
            try:
                call = call_service.handle_call_end(call_sid, status=call_status)
                if call:
                    logger.info("Call finalized successfully: %s", call_sid)
                else:
                    logger.warning("Call record not found for SID: %s", call_sid)
            except Exception:
                logger.exception("Failed to finalize call: %s", call_sid)