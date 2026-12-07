import time
import traceback
import uuid

import structlog
from fastapi import Request

from app.logging_config import SAFE_IDENTIFIER

logger = structlog.get_logger("netpulse")


async def trace_request(request: Request, call_next):
    structlog.contextvars.clear_contextvars()
    supplied_id = request.headers.get("X-Request-ID", "")
    request_id = supplied_id if SAFE_IDENTIFIER.fullmatch(supplied_id) else uuid.uuid4().hex
    request.state.request_id = request_id
    structlog.contextvars.bind_contextvars(request_id=request_id)
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception as error:
        frames = traceback.extract_tb(error.__traceback__)
        logger.error("request_failed", error_type=type(error).__name__,
                     stack_trace=[{"file": frame.filename, "line": frame.lineno, "function": frame.name}
                                  for frame in frames])
        raise
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        logger.info("request_completed", method=request.method, path=path,
                    status_code=status_code, duration_ms=round((time.perf_counter() - started) * 1000, 3))
        structlog.contextvars.clear_contextvars()