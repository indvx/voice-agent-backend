import os
import logging

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from pipecat.runner.utils import parse_telephony_websocket

from voice.pipeline import run_voice_pipeline

load_dotenv()

app = FastAPI()
logger = logging.getLogger(__name__)


@app.get("/")
async def home():
    return {"message": "AI Voice Agent API is running"}


@app.websocket("/ws")
async def exotel_websocket(websocket: WebSocket):
    await websocket.accept()

    try:
        transport_type, call_data = await parse_telephony_websocket(websocket)

        if transport_type != "exotel":
            logger.warning("Unsupported transport: %s", transport_type)
            await websocket.close(code=1003)
            return

        logger.info("Incoming Exotel call: %s", call_data["call_id"])

        await run_voice_pipeline(
            websocket=websocket,
            call_data=call_data,
        )

    except WebSocketDisconnect:
        logger.info("Exotel call disconnected")

    except Exception:
        logger.exception("Error while processing Exotel call")