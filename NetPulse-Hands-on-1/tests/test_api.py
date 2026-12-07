from fastapi.testclient import TestClient

from app.main import app
from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes import devices
from app.services.device_service import DeviceService


def test_api_walkthrough(monkeypatch):
    repository = InMemoryDeviceRepository()
    monkeypatch.setattr(devices, "repository", repository)
    monkeypatch.setattr(devices, "service", DeviceService(repository))
    client = TestClient(app)
    payload = {"device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
               "ip_address": "192.168.10.1", "status": "online"}

    assert client.get("/health").json() == {"status": "ok"}
    assert client.post("/devices", json=payload).status_code == 201
    assert client.post("/devices", json=payload).status_code == 409
    assert client.get("/devices").json()[0]["device_id"] == "RTR-101"
    assert client.get("/devices/RTR-101").status_code == 200
    assert client.get("/devices/missing").status_code == 404
    assert client.patch("/devices/missing/status", json={"status": "offline"}).status_code == 404
    assert client.patch("/devices/RTR-101/status", json={"status": "invalid"}).status_code == 422
    for _ in range(2):
        response = client.patch("/devices/RTR-101/status", json={"status": "offline"})
        assert response.status_code == 200
        assert response.json()["status"] == "offline"
    assert len(client.get("/alerts").json()) == 1
    assert len(client.get("/openapi.json").json()["paths"]) == 5