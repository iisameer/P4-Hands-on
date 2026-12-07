import pytest

from app.db import database
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService


def sample_device():
    return DeviceCreate(device_id="RTR-101", name="Branch Router", device_type="router",
                        ip_address="192.168.10.1", status="online")


def test_persistence_summary_and_business_errors(session_factory):
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(sample_device())
        with pytest.raises(DeviceAlreadyExistsError):
            service.register(sample_device())
        with pytest.raises(DeviceNotFoundError):
            service.get("missing")
        session.commit()

    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        service = DeviceService(repository)
        assert service.get("RTR-101").status == "online"
        service.update_status("RTR-101", "offline")
        service.update_status("RTR-101", "offline")
        assert service.get_device_summary().model_dump() == {
            "total_devices": 1, "online_count": 0, "offline_count": 1, "device_types": ["router"]
        }
        session.commit()

    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.get("RTR-101").status == "offline"
        alerts = service.repository.list_alerts()
        assert len(alerts) == 1 and alerts[0].device_id == "RTR-101"
        assert alerts[0].timestamp.utcoffset().total_seconds() == 0


def test_unit_of_work_rolls_back_status_and_alert(session_factory, monkeypatch):
    with session_factory() as session:
        DeviceService(SQLAlchemyDeviceRepository(session)).register(sample_device())
        session.commit()

    monkeypatch.setattr(database, "SessionLocal", session_factory)
    unit_of_work = database.get_session()
    session = next(unit_of_work)
    service = DeviceService(SQLAlchemyDeviceRepository(session))
    service.update_status("RTR-101", "offline")
    assert len(service.repository.list_alerts()) == 1
    with pytest.raises(RuntimeError, match="injected failure"):
        unit_of_work.throw(RuntimeError("injected failure"))

    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.get("RTR-101").status == "online"
        assert service.repository.list_alerts() == []