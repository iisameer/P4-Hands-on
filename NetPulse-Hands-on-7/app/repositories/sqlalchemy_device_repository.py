from datetime import timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.config import DEFAULT_PAGE_SIZE
from app.models import AlertResponse, DeviceResponse, DeviceStatus, DeviceType


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session):
        self.session = session

    @staticmethod
    def _device(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse(device_id=row.device_id, name=row.name, device_type=row.device_type,
                              ip_address=row.ip_address, status=row.status)

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        self.session.add(DeviceRow(device_id=device.device_id, name=device.name,
                                   device_type=device.device_type, ip_address=str(device.ip_address),
                                   status=device.status))
        return device.model_copy(deep=True)

    def list_devices(self, status: DeviceStatus | None = None, device_type: DeviceType | None = None,
                     search: str | None = None, limit: int | None = None,
                     offset: int | None = None) -> list[DeviceResponse]:
        query = select(DeviceRow).order_by(DeviceRow.device_id)
        if status is not None:
            query = query.where(DeviceRow.status == status)
        if device_type is not None:
            query = query.where(DeviceRow.device_type == device_type)
        if search:
            query = query.where(or_(DeviceRow.name.icontains(search, autoescape=True),
                                    DeviceRow.device_id.icontains(search, autoescape=True),
                                    DeviceRow.ip_address.icontains(search, autoescape=True)))
        if offset is not None:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)
        elif offset is not None:
            query = query.limit(DEFAULT_PAGE_SIZE)
        rows = self.session.scalars(query).all()
        return [self._device(row) for row in rows]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self.session.scalar(select(DeviceRow).where(DeviceRow.device_id == device_id))
        return self._device(row) if row is not None else None

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        row = self.session.scalar(select(DeviceRow).where(DeviceRow.device_id == device_id))
        if row is None:
            raise KeyError(device_id)
        row.status = status
        return self._device(row)

    def save_alert(self, alert: AlertResponse) -> None:
        self.session.add(AlertRow(device_id=alert.device_id, message=alert.message,
                                  timestamp=alert.timestamp))

    def list_alerts(self) -> list[AlertResponse]:
        rows = self.session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        return [AlertResponse(device_id=row.device_id, message=row.message,
                              timestamp=row.timestamp.replace(tzinfo=timezone.utc)
                              if row.timestamp.tzinfo is None else row.timestamp)
                for row in rows]