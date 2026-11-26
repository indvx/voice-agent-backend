from fastapi import APIRouter
from app.api.v1.webhook.call_webhook import router as call_webhook_router

router = APIRouter()

router.include_router(call_webhook_router)
