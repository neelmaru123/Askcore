"""Global concurrency limiter & backpressure manager for LLM executions."""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional

from engine.shared.config import get_settings
from engine.shared.exceptions.exceptions import ServiceUnavailableException

logger = logging.getLogger(__name__)

settings = get_settings()

_MAX_CONCURRENT: int = int(getattr(settings, "MAX_CONCURRENT_LLM_REQUESTS", 150))
_MAX_QUEUE_WAIT_SECONDS: float = float(getattr(settings, "MAX_LLM_QUEUE_WAIT_SECONDS", 10.0))

_llm_semaphore: Optional[asyncio.Semaphore] = None


def get_llm_semaphore() -> asyncio.Semaphore:
    global _llm_semaphore
    if _llm_semaphore is None:
        _llm_semaphore = asyncio.Semaphore(_MAX_CONCURRENT)
        logger.info(f"Initialized global LLM concurrency semaphore (limit={_MAX_CONCURRENT})")
    return _llm_semaphore


@asynccontextmanager
async def acquire_llm_slot():
    """
    Async context manager enforcing concurrency backpressure for LLM invocations.
    Prevents thread/API starvation when thousands of concurrent users attempt chat turns.
    """
    semaphore = get_llm_semaphore()
    try:
        # Attempt to acquire slot with timeout to avoid infinite queue buildup under extreme load
        await asyncio.wait_for(semaphore.acquire(), timeout=_MAX_QUEUE_WAIT_SECONDS)
    except asyncio.TimeoutError:
        logger.warning(
            f"LLM concurrency limit reached ({_MAX_CONCURRENT} active slots). "
            f"Request timed out waiting for available slot."
        )
        raise ServiceUnavailableException(
            message="Server is currently experiencing high load. Please retry in a few seconds.",
            details={"max_concurrent": _MAX_CONCURRENT, "wait_timeout": _MAX_QUEUE_WAIT_SECONDS},
        )
    
    try:
        yield
    finally:
        semaphore.release()
