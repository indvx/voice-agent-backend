import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from pipecat.runner.utils import parse_telephony_websocket

from core.database import get_db
from enumeration.calls import CallStatus
from services.call_service import CallService
from voice.pipeline import run_voice_pipeline
from sqlalchemy.orm import Session
import typing as t

load_dotenv()

app = FastAPI()
logger = logging.getLogger(__name__)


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

        call_status = CallStatus.COMPLETED
        try:
            await run_voice_pipeline(
                websocket=websocket,
                call_data=call_data,
                customer=customer,
            )
        except Exception:
            call_status = CallStatus.FAILED
            raise

    except WebSocketDisconnect:
        logger.info("call disconnected: %s", call_sid)

    except Exception:
        logger.exception("Error while processing call: %s", call_sid)

    finally:
        if call_sid:
            try:
                call_service.handle_call_end(call_sid, status=call_status)
            except Exception:
                logger.exception("Failed to finalize call record for sid=%s", call_sid)
