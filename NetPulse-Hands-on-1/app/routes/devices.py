from fastapi import APIRouter, HTTPException, status

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService

router = APIRouter()
repository = InMemoryDeviceRepository()
service = DeviceService(repository)


@router.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED,
             responses={409: {"description": "Device ID already exists"}}, tags=["Devices"])
def register_device(device: DeviceCreate):
    try:
        return service.register(device)
    except DeviceAlreadyExistsError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.get("/devices", response_model=list[DeviceResponse], tags=["Devices"])
def list_devices():
    return service.list()


@router.get("/devices/{device_id}", response_model=DeviceResponse,
            responses={404: {"description": "Device not found"}}, tags=["Devices"])
def get_device(device_id: str):
    try:
        return service.get(device_id)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.patch("/devices/{device_id}/status", response_model=DeviceResponse,
              responses={404: {"description": "Device not found"}}, tags=["Devices"])
def update_device_status(device_id: str, update: StatusUpdate):
    try:
        return service.update_status(device_id, update.status)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/alerts", response_model=list[AlertResponse], tags=["Alerts"])
def list_alerts():
    return repository.list_alerts()


@router.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}