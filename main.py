import logging
from contextlib import asynccontextmanager
from pathlib import Path
import uuid

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, status
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastmcp.utilities.lifespan import combine_lifespans
from pipecat.runner.utils import parse_telephony_websocket
from sqlalchemy.exc import DataError, IntegrityError

from app.core.database import get_db_session
from app.enumeration.calls import CallStatus, TelephonyProvider
from app.services.call_service import CallService
from app.core.exceptions import (
    ExternalTelephonyError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from app.api.v1.customers import router as customers_router
from app.api.v1.calls import router as calls_router
from app.api.v1.webhook_routes import router as webhook_router
from app.voice.bot import VoiceBot
from app.tools.mcp_server import mcp, register_crm_tools

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)

# Expose CRM tools over HTTP at /mcp for the voice pipeline
mcp_app = mcp.http_app(path="/")
FAVICON_PATH = Path(__file__).resolve().parent / "app" / "static" / "brand" / "favicon.ico"

@asynccontextmanager
async def register_tools_lifespan(app: FastAPI):
    logger.info("Starting voice agent API...")
    await register_crm_tools(app)
    yield
    logger.info("Shutting down voice agent API...")


app = FastAPI(
    docs_url=None,
    openapi_url="/openapi.json",
    title="VoxFlow - AI Voice Agent",
    description="VoxFlow is a modular FastAPI backend for real-time AI-powered phone conversations. It supports inbound and outbound Exotel calls, configurable speech-to-text (STT), large language model (LLM), and text-to-speech (TTS) providers, and MCP-powered CRM operations for retrieving and updating customer and call data. Pipecat orchestrates the streaming voice pipeline, while PostgreSQL stores customer and call records.",
    version="1.0",
    lifespan=combine_lifespans(
        register_tools_lifespan,
        mcp_app.lifespan,
    )
)

# Enable CORS for frontend clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Map domain and database exceptions to clean HTTP responses
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    logger.warning("Handled ValueError: %s", str(exc))
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


@app.exception_handler(ResourceConflictError)
async def resource_conflict_error_handler(request: Request, exc: ResourceConflictError):
    logger.warning("Resource conflict: %s", str(exc))
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": str(exc)},
    )


@app.exception_handler(ResourceNotFoundError)
async def resource_not_found_error_handler(request: Request, exc: ResourceNotFoundError):
    logger.warning("Resource not found: %s", str(exc))
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)},
    )


@app.exception_handler(ExternalTelephonyError)
async def external_telephony_error_handler(request: Request, exc: ExternalTelephonyError):
    logger.error("Telephony provider error: %s", str(exc))
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={"detail": str(exc)},
    )


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    logger.warning("Database integrity violation: %s", getattr(exc, "orig", str(exc)))
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": "Database integrity constraint violation (e.g. duplicate key or invalid foreign key)"},
    )


@app.exception_handler(DataError)
async def data_error_handler(request: Request, exc: DataError):
    logger.warning("Database data format error: %s", getattr(exc, "orig", str(exc)))
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Invalid parameter format or database value out of range"},
    )

@app.api_route("/favicon.ico", methods=["GET", "HEAD"], include_in_schema=False)
async def favicon():
    if not FAVICON_PATH.is_file():
        raise ResourceNotFoundError("Favicon asset not found")
    return FileResponse(FAVICON_PATH)

@app.get("/docs", include_in_schema=False)
async def custom_swagger_docs(request: Request):
    root_path = request.scope.get("root_path", "").rstrip("/")
    return get_swagger_ui_html(
        openapi_url=f"{root_path}{app.openapi_url}",
        title="VoxFlow API Documentation",
        swagger_favicon_url=f"{root_path}/favicon.ico",
    )

app.include_router(customers_router, prefix="/api/v1")
app.include_router(calls_router, prefix="/api/v1")
app.include_router(webhook_router, prefix="/api/v1")


@app.get("/")
async def home():
    return {"message": "AI Voice Agent API is running"}


@app.get("/health")
async def health():
    return {"status": "ok"}


app.mount("/mcp", mcp_app)


@app.websocket("/ws/{transport:str}")
async def websocket_endpoint(
    websocket: WebSocket,
    transport: TelephonyProvider = TelephonyProvider.EXOTEL,
):
    await websocket.accept()
    call_sid = None
    call_status = CallStatus.FAILED
    pipeline_started = False
    bot = None

    try:
        if transport == TelephonyProvider.LOCAL:
            transport_type = TelephonyProvider.LOCAL.value
            call_sid = f"local_{uuid.uuid4().hex[:12]}"
            params = websocket.query_params
            call_data = {
                "call_id": call_sid,
                "from": (params.get("phone") or "").strip(),
                "to": "voxflow-local-ui",
                "name": (params.get("name") or "").strip(),
                "direction": (params.get("direction") or "inbound").strip().lower(),
                "purpose": (params.get("purpose") or "").strip() or None,
            }
        else:
            transport_type, call_data = await parse_telephony_websocket(websocket)
            if transport_type != transport.value:
                logger.warning("Unsupported transport: %s", transport_type)
                await websocket.close(code=1003)
                return
            call_sid = call_data.get("call_id") or call_data.get("call_sid")

        with get_db_session() as db:
            customer, call = CallService(db).handle_call_start(
                call_data,
                telephony=TelephonyProvider(transport_type),
            )

        bot = VoiceBot(
            websocket=websocket,
            call_data=call_data,
            customer=customer,
            call=call,
            transport_type=transport_type,
        )

        logger.info("Starting voice bot for call: %s", call_sid)
        pipeline_started = True
        await bot.run()
        logger.info("Voice bot finished for call: %s", call_sid)

        call_status = CallStatus.COMPLETED

    except WebSocketDisconnect:
        if pipeline_started:
            call_status = CallStatus.COMPLETED
        logger.info("WebSocket disconnected: %s", call_sid)

    except Exception:
        logger.exception("Error while processing call: %s", call_sid)

    finally:
        if call_sid:
            logger.info("Finalizing call record: %s (status: %s)", call_sid, call_status)
            try:
                transcript = list(bot.transcript_entries) if bot and bot.transcript_entries else None
                recording_url = bot.recording_url if bot else None
                with get_db_session() as db:
                    call_service = CallService(db)
                    existing = call_service.get_by_sid(call_sid)
                    # Only finalize here if the provider's status webhook hasn't already ended the call
                    if existing and existing.call_status not in (
                        CallStatus.FAILED,
                        CallStatus.BUSY,
                        CallStatus.NOT_ANSWERED,
                    ):
                        call_service.handle_call_end(
                            call_sid=call_sid,
                            status=None if existing.call_status == CallStatus.COMPLETED else call_status,
                            recording_url=recording_url,
                            transcript=transcript,
                        )
            except Exception:
                logger.exception("Failed to finalize call record: %s", call_sid)
