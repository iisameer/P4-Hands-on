import pytest
from fastapi.testclient import TestClient

from app.config import DEFAULT_PAGE_SIZE
from app.db.database import get_session
from app.db.models import DeviceRow
from app.main import app
from app.models import DeviceResponse
from app.repositories.device_repository import InMemoryDeviceRepository


@pytest.fixture
def client(session_factory, monkeypatch):
    with session_factory() as session:
        for index in reversed(range(15)):
            session.add(DeviceRow(device_id=f"DEV-{index:02}", name=f"Cisco Device {index}" if index % 2 == 0
                                  else f"Device {index}", device_type="router" if index % 3 == 0 else "switch",
                                  ip_address=f"192.168.10.{index + 1}",
                                  status="offline" if index % 2 == 0 else "online"))
        session.commit()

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


def test_filters_sorting_and_pagination(client):
    response = client.get("/devices", headers={"X-Request-ID": "query-test"})
    assert response.status_code == 200 and response.headers["X-Request-ID"] == "query-test"
    devices = response.json()
    assert len(devices) == 15
    assert [device["device_id"] for device in devices] == sorted(device["device_id"] for device in devices)
    assert all(device["status"] == "offline" for device in client.get("/devices?status=offline").json())
    assert len(client.get("/devices?device_type=router").json()) == 5
    assert len(client.get("/devices?search=cIsCo").json()) == 8
    assert client.get("/devices?search=%25").json() == []
    assert len(client.get("/devices?status=offline&device_type=router").json()) == 3
    assert [device["device_id"] for device in client.get("/devices?limit=5&offset=5").json()] == [
        f"DEV-{index:02}" for index in range(5, 10)
    ]
    assert len(client.get("/devices?offset=0").json()) == DEFAULT_PAGE_SIZE
    assert len(client.get("/devices?limit=3").json()) == 3


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1", "status=broken", "device_type=pc"])
def test_invalid_query_parameters_return_422(client, query):
    assert client.get(f"/devices?{query}").status_code == 422


def test_in_memory_repository_applies_the_same_queries():
    repository = InMemoryDeviceRepository()
    for index in reversed(range(12)):
        repository.add_device(DeviceResponse(device_id=f"DEV-{index:02}", name=f"Router {index}",
                                             device_type="router", ip_address=f"192.168.10.{index + 1}",
                                             status="offline" if index % 2 == 0 else "online"))
    assert len(repository.list_devices()) == 12
    assert len(repository.list_devices(offset=0)) == DEFAULT_PAGE_SIZE
    assert [device.device_id for device in repository.list_devices(status="offline", limit=2, offset=1)] == [
        "DEV-02", "DEV-04"
    ]
    assert [device.device_id for device in repository.list_devices(search="router 11")] == ["DEV-11"]


@pytest.mark.parametrize("field,value", [
    ("device_id", "  "),
    ("name", "  "),
    ("device_type", "desktop"),
    ("ip_address", "999.1.1.1"),
])
def test_registration_rejects_invalid_fields(client, field, value):
    payload = {"device_id": "RTR-106", "name": "Chennai-Edge-Router",
               "device_type": "router", "ip_address": "192.168.80.10"}
    payload[field] = value
    assert client.post("/devices", json=payload).status_code == 422