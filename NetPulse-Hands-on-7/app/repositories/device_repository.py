from app.config import DEFAULT_PAGE_SIZE
from app.models import AlertResponse, DeviceResponse, DeviceStatus, DeviceType


class InMemoryDeviceRepository:
    def __init__(self):
        self._devices: dict[str, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        self._devices[device.device_id] = device.model_copy(deep=True)
        return device.model_copy(deep=True)

    def list_devices(self, status: DeviceStatus | None = None, device_type: DeviceType | None = None,
                     search: str | None = None, limit: int | None = None,
                     offset: int | None = None) -> list[DeviceResponse]:
        devices = sorted(self._devices.values(), key=lambda device: device.device_id)
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [device for device in devices if device.device_type == device_type]
        if search:
            needle = search.casefold()
            devices = [device for device in devices if any(needle in value.casefold() for value in
                       (device.device_id, device.name, str(device.ip_address)))]
        start = offset or 0
        page_size = limit if limit is not None else (DEFAULT_PAGE_SIZE if offset is not None else None)
        devices = devices[start:start + page_size] if page_size is not None else devices[start:]
        return [device.model_copy(deep=True) for device in devices]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return device.model_copy(deep=True) if device else None

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        device = self._devices[device_id].model_copy(update={"status": status})
        self._devices[device_id] = device
        return device.model_copy(deep=True)

    def save_alert(self, alert: AlertResponse) -> None:
        self._alerts.append(alert.model_copy(deep=True))

    def list_alerts(self) -> list[AlertResponse]:
        return [alert.model_copy(deep=True) for alert in self._alerts]