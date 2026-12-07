from datetime import datetime
from ipaddress import IPv4Address
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class DeviceCreate(BaseModel):
    device_id: RequiredText
    name: RequiredText
    device_type: DeviceType
    ip_address: IPv4Address
    status: DeviceStatus = "online"

    model_config = ConfigDict(json_schema_extra={"example": {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }})


class DeviceResponse(DeviceCreate):
    pass


class StatusUpdate(BaseModel):
    status: DeviceStatus

    model_config = ConfigDict(json_schema_extra={"example": {"status": "offline"}})


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]


class ProbeResponse(BaseModel):
    device_id: str
    reachable: bool
    simulated: bool


class DeviceTypeAnalytics(BaseModel):
    device_type: str
    total: int
    online: int
    offline: int


class DeviceAlertCount(BaseModel):
    device_id: str
    name: str
    alert_count: int


class LatestAlert(BaseModel):
    alert_id: int
    device_id: str
    name: str | None
    message: str
    timestamp: datetime


class DeviceAnalytics(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    devices_by_type: list[DeviceTypeAnalytics]
    total_alerts: int
    alerts_per_device: list[DeviceAlertCount]
    repeated_alert_devices: list[DeviceAlertCount]
    latest_alerts: list[LatestAlert]