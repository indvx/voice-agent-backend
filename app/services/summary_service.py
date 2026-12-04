import logging
from typing import Optional

from pipecat.processors.aggregators.llm_context import LLMContext

from app.core.config import settings
from app.database.models.calls import Calls
from app.integrations.llm.base import BaseLLM
from app.services.utility_service import UtilityService
from app.voice.prompts import CALL_SUMMARY_PROMPT

logger = logging.getLogger(__name__)


class CallSummaryService:
    def __init__(self):
        self.utility_service = UtilityService()

    async def generate_summary(self, call: Calls) -> Optional[str]:
        transcript_text = self.utility_service.format_transcript(call.transcript)
        customer_name = call.customer.name if call.customer and call.customer.name else "Unknown"
        prompt = CALL_SUMMARY_PROMPT.format(
            call_direction=call.call_direction.value if call.call_direction else "unknown",
            customer_name=customer_name,
            call_purpose=call.purpose or "Not recorded",
            transcript_text=transcript_text,
        )

        llm_service = None
        try:
            llm_service = BaseLLM().create_service()
            context = LLMContext([{"role": "user", "content": prompt}])
            content = await llm_service.run_inference(
                context=context,
                max_tokens=300,
                system_instruction="You summarize CRM phone call transcripts accurately and concisely.",
            )
            return (content or "").strip() or None
        except Exception:
            logger.exception("Failed generating summary for call %s", call.id)
            return None
        finally:
            if llm_service is not None:
                client = getattr(llm_service, "_client", None)
                if client is not None:
                    await client.close()
                await llm_service.cleanup()
