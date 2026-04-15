from __future__ import annotations

import asyncio
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Any, Callable, TypeVar

T = TypeVar("T")

_MAX_WORKERS = max(4, int(os.getenv("BLOCKING_IO_MAX_WORKERS", "16")))
_LLM_MAX_CONCURRENCY = max(1, int(os.getenv("LLM_MAX_CONCURRENCY", os.getenv("FOLLOWUP_LLM_MAX_CONCURRENCY", "4"))))
_executor = ThreadPoolExecutor(max_workers=_MAX_WORKERS, thread_name_prefix="blocking-io")
_llm_semaphore = threading.BoundedSemaphore(_LLM_MAX_CONCURRENCY)


async def run_blocking_io(func: Callable[..., T], /, *args: Any, **kwargs: Any) -> T:
    """Run blocking external I/O on a bounded executor from async endpoints."""
    loop = asyncio.get_running_loop()
    call = partial(func, *args, **kwargs)
    return await loop.run_in_executor(_executor, call)


def run_guarded_llm_call(func: Callable[..., T], /, *args: Any, **kwargs: Any) -> T:
    """Run a synchronous LLM SDK call under the process-wide LLM concurrency cap."""
    with _llm_semaphore:
        return func(*args, **kwargs)
