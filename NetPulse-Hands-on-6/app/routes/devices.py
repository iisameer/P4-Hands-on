from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query, status
from starlette.concurrency import run_in_threadpool

from app.db.dependencies import get_service
from app.logging_config import safe_device_id
from app.models import (AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus, DeviceSummary,
                        DeviceType, ProbeResponse, StatusUpdate)
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter()
ServiceDependency = Annotated[DeviceService, Depends(get_service)]
logger = structlog.get_logger("netpulse")


@router.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED,
             responses={409: {"description": "Device ID already exists"}}, tags=["Devices"])
def register_device(device: DeviceCreate, service: ServiceDependency):
    logger.info("device_registration_requested", device_id=safe_device_id(device.device_id))
    return service.register(device)


@router.get("/devices", response_model=list[DeviceResponse], tags=["Devices"])
def list_devices(service: ServiceDependency, status: DeviceStatus | None = None,
                 device_type: DeviceType | None = None, search: str | None = None,
                 limit: Annotated[int | None, Query(ge=1, le=100)] = None,
                 offset: Annotated[int | None, Query(ge=0)] = None):
    return service.list(status=status, device_type=device_type, search=search, limit=limit, offset=offset)


@router.get("/devices/summary", response_model=DeviceSummary, tags=["Devices"])
def get_device_summary(service: ServiceDependency):
    return service.get_device_summary()


@router.get("/devices/{device_id}", response_model=DeviceResponse,
            responses={404: {"description": "Device not found"}}, tags=["Devices"])
def get_device(device_id: str, service: ServiceDependency):
    return service.get(device_id)


@router.patch("/devices/{device_id}/status", response_model=DeviceResponse,
              responses={404: {"description": "Device not found"}}, tags=["Devices"])
def update_device_status(device_id: str, update: StatusUpdate, service: ServiceDependency):
    return service.update_status(device_id, update.status)


@router.get("/devices/{device_id}/probe", response_model=ProbeResponse,
            responses={404: {"description": "Device not found"}}, tags=["Devices"])
async def probe_device(device_id: str, service: ServiceDependency):
    await run_in_threadpool(service.get, device_id)
    return await simulate_device_probe(device_id)


@router.get("/alerts", response_model=list[AlertResponse], tags=["Alerts"])
def list_alerts(service: ServiceDependency):
    return service.repository.list_alerts()


@router.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}