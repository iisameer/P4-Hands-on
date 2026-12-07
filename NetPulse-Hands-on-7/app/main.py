from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from app.db.database import init_db
from app.logging_config import configure_logging, safe_device_id
from app.request_tracing import trace_request
from app.routes.analytics import router as analytics_router
from app.routes.devices import router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

@asynccontextmanager
async def lifespan(app: FastAPI):
	configure_logging()
	init_db()
	yield


app = FastAPI(title="NetPulse", description="SQLite-backed device monitoring API",
			  version="4.0.0", lifespan=lifespan)
app.middleware("http")(trace_request)
logger = structlog.get_logger("netpulse")


@app.exception_handler(DeviceAlreadyExistsError)
async def device_exists_handler(request: Request, error: DeviceAlreadyExistsError):
	logger.warning("device_error", error_type=type(error).__name__, device_id=safe_device_id(error.device_id))
	return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request: Request, error: DeviceNotFoundError):
	logger.warning("device_error", error_type=type(error).__name__, device_id=safe_device_id(error.device_id))
	return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, error: Exception):
	return PlainTextResponse("Internal Server Error", status_code=500,
							 headers={"X-Request-ID": request.state.request_id})


app.include_router(router)
app.include_router(analytics_router)