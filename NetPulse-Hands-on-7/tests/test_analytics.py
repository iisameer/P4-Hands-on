from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.db.database import get_session
from app.db.models import AlertRow, DeviceRow
from app.main import app
from app.repositories.analytics_repository import AnalyticsRepository


@pytest.fixture
def client(session_factory, monkeypatch):
    def override_session():
        session = session_factory()
        try:
            yield session
            session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()

    monkeypatch.setattr("app.main.init_db", lambda: None)
    monkeypatch.setitem(app.dependency_overrides, get_session, override_session)
    with TestClient(app) as test_client:
        yield test_client


def test_empty_analytics(client):
    response = client.get("/analytics/devices", headers={"X-Request-ID": "analytics-empty"})
    assert response.status_code == 200 and response.headers["X-Request-ID"] == "analytics-empty"
    assert response.json() == {"total_devices": 0, "online_count": 0, "offline_count": 0,
                               "devices_by_type": [], "total_alerts": 0, "alerts_per_device": [],
                               "repeated_alert_devices": [], "latest_alerts": []}


def test_grouped_join_having_and_latest_alerts(session_factory, client):
    timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
    with session_factory() as session:
        session.add_all([
            DeviceRow(device_id="A", name="Router A", device_type="router", ip_address="10.0.0.1", status="online"),
            DeviceRow(device_id="B", name="Router B", device_type="router", ip_address="10.0.0.2", status="offline"),
            DeviceRow(device_id="C", name="Switch C", device_type="switch", ip_address="10.0.0.3", status="online"),
        ])
        session.add_all([
            AlertRow(device_id="A", message="first", timestamp=timestamp),
            AlertRow(device_id="A", message="latest tie", timestamp=timestamp),
            AlertRow(device_id="B", message="only", timestamp=timestamp),
            AlertRow(device_id="missing", message="orphan", timestamp=timestamp),
        ])
        session.commit()
        result = AnalyticsRepository(session).get_device_analytics()

    assert (result.total_devices, result.online_count, result.offline_count, result.total_alerts) == (3, 2, 1, 4)
    assert [item.model_dump() for item in result.devices_by_type] == [
        {"device_type": "router", "total": 2, "online": 1, "offline": 1},
        {"device_type": "switch", "total": 1, "online": 1, "offline": 0},
    ]
    assert [(item.device_id, item.alert_count) for item in result.alerts_per_device] == [("A", 2), ("B", 1), ("C", 0)]
    assert [(item.device_id, item.alert_count) for item in result.repeated_alert_devices] == [("A", 2)]
    latest = {item.device_id: item for item in result.latest_alerts}
    assert latest["A"].message == "latest tie" and latest["A"].timestamp.utcoffset().total_seconds() == 0
    assert latest["missing"].name is None and latest["B"].message == "only"
    response = client.get("/analytics/devices")
    assert response.status_code == 200 and response.json() == result.model_dump(mode="json")