import asyncio
import json

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.db import database
from app.main import app
from app.db.database import get_session
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


def request(method, path, payload=None, captured_messages=None):
    async def run():
        body = json.dumps(payload).encode() if payload is not None else b""
        scope = {
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "method": method, "scheme": "http", "path": path, "raw_path": path.encode(),
            "query_string": b"", "headers": [(b"content-type", b"application/json")],
            "server": ("testserver", 80), "client": ("testclient", 1234), "root_path": "",
        }
        messages = captured_messages if captured_messages is not None else []
        received = False

        async def receive():
            nonlocal received
            if not received:
                received = True
                return {"type": "http.request", "body": body, "more_body": False}
            await asyncio.Event().wait()

        async def send(message):
            messages.append(message)

        await app(scope, receive, send)
        status = next(message["status"] for message in messages if message["type"] == "http.response.start")
        response_body = b"".join(message.get("body", b"") for message in messages
                                 if message["type"] == "http.response.body")
        return status, json.loads(response_body)

    return asyncio.run(run())


def test_api_walkthrough(session_factory, monkeypatch):
    def get_test_session():
        session = session_factory()
        try:
            yield session
            session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()

    monkeypatch.setitem(app.dependency_overrides, get_session, get_test_session)
    router = {"device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
              "ip_address": "192.168.10.1", "status": "online"}
    switch = {"device_id": "SW-102", "name": "Floor Switch", "device_type": "switch",
              "ip_address": "192.168.10.2", "status": "online"}

    assert request("GET", "/health") == (200, {"status": "ok"})
    assert request("POST", "/devices", router)[0] == 201
    assert request("POST", "/devices", switch)[0] == 201
    assert request("POST", "/devices", router)[0] == 409
    assert len(request("GET", "/devices")[1]) == 2
    assert request("GET", "/devices/RTR-101")[0] == 200
    assert request("GET", "/devices/missing")[0] == 404
    assert request("GET", "/devices/missing/probe")[0] == 404
    assert request("PATCH", "/devices/missing/status", {"status": "offline"})[0] == 404
    assert request("PATCH", "/devices/RTR-101/status", {"status": "invalid"})[0] == 422
    assert request("GET", "/devices/summary") == (200, {
        "total_devices": 2, "online_count": 2, "offline_count": 0,
        "device_types": ["router", "switch"]
    })
    for _ in range(2):
        status, device = request("PATCH", "/devices/RTR-101/status", {"status": "offline"})
        assert status == 200 and device["status"] == "offline"
    alerts = request("GET", "/alerts")[1]
    assert len(alerts) == 1
    assert request("GET", "/devices/RTR-101/probe") == (200, {
        "device_id": "RTR-101", "reachable": True, "simulated": True
    })
    assert request("GET", "/devices/RTR-101")[1]["status"] == "offline"
    assert request("GET", "/alerts")[1] == alerts
    assert request("GET", "/devices/summary")[1]["offline_count"] == 1
    assert len(request("GET", "/openapi.json")[1]["paths"]) == 8


def test_failed_commit_does_not_send_success(session_factory, monkeypatch):
    class FailingSession(Session):
        def commit(self):
            self.flush()
            raise RuntimeError("commit failed")

    failing_factory = sessionmaker(bind=session_factory.kw["bind"], class_=FailingSession)
    monkeypatch.setattr(database, "SessionLocal", failing_factory)
    messages = []
    payload = {"device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
               "ip_address": "192.168.10.1", "status": "online"}
    with pytest.raises(RuntimeError, match="commit failed"):
        request("POST", "/devices", payload, messages)
    assert not any(message.get("status") == 201 for message in messages)
    with session_factory() as session:
        assert SQLAlchemyDeviceRepository(session).get_device("RTR-101") is None