import logging

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.enumeration.calls import TelephonyProvider
from app.helpers.webhook import extract_webhook_params, finalize_call_from_params

router = APIRouter(
    prefix="/webhooks/call",
    tags=["Webhooks"],
)

logger = logging.getLogger(__name__)


@router.get("/status/{provider:str}")
async def handle_call_status_webhook(
    provider: TelephonyProvider,
    request: Request,
    db: Session = Depends(get_db),
):
    logger.info("Received GET call-status webhook from provider: %s", provider.value)
    return finalize_call_from_params(provider, request.query_params, db)


@router.post("/status/{provider:str}")
async def handle_call_status_post_webhook(
    provider: TelephonyProvider,
    request: Request,
    db: Session = Depends(get_db),
):
    logger.info("Received POST call-status webhook from provider: %s", provider.value)
    params = await extract_webhook_params(request)
    return finalize_call_from_params(provider, params, db)
