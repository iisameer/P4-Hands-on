from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.db.database import init_db
from app.routes.devices import router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

@asynccontextmanager
async def lifespan(app: FastAPI):
	init_db()
	yield


app = FastAPI(title="NetPulse", description="SQLite-backed device monitoring API",
			  version="3.0.0", lifespan=lifespan)


@app.exception_handler(DeviceAlreadyExistsError)
async def device_exists_handler(request: Request, error: DeviceAlreadyExistsError):
	return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request: Request, error: DeviceNotFoundError):
	return JSONResponse(status_code=404, content={"detail": str(error)})


app.include_router(router)