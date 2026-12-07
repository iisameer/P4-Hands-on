import structlog

from app.events import create_offline_alert
from app.logging_config import safe_device_id
from app.models import DeviceCreate, DeviceResponse, DeviceStatus, DeviceSummary, DeviceType
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger("netpulse")


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str):
        self.device_id = device_id
        super().__init__(f"Device {device_id} already exists")


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str):
        self.device_id = device_id
        super().__init__(f"Device {device_id} not found")


class DeviceService:
    def __init__(self, repository: DeviceRepository):
        self.repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        registered = self.repository.add_device(DeviceResponse(**device.model_dump()))
        logger.info("device_registered", device_id=safe_device_id(device.device_id))
        return registered

    def list(self, status: DeviceStatus | None = None, device_type: DeviceType | None = None,
             search: str | None = None, limit: int | None = None,
             offset: int | None = None) -> list[DeviceResponse]:
        return self.repository.list_devices(status=status, device_type=device_type, search=search,
                                            limit=limit, offset=offset)

    def get_device_summary(self) -> DeviceSummary:
        devices = self.repository.list_devices()
        counts = {"online": 0, "offline": 0}
        for device in devices:
            counts[device.status] += 1
        return DeviceSummary(
            total_devices=len(devices),
            online_count=counts["online"],
            offline_count=counts["offline"],
            device_types=sorted({device.device_type for device in devices}),
        )

    def get(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        previous = self.get(device_id)
        device = self.repository.update_status(device_id, status)
        if previous.status != status:
            logger.info("device_status_changed", device_id=safe_device_id(device_id),
                        previous_status=previous.status, status=status)
        if previous.status == "online" and status == "offline":
            create_offline_alert(self.repository, device_id)
        return device