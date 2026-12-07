import json
import re
from concurrent.futures import ThreadPoolExecutor

import pytest
import structlog
from fastapi.testclient import TestClient

from app.db.database import get_session
from app.main import app
from app.services.device_service import DeviceService


@pytest.fixture
def client(session_factory, monkeypatch):
    def override_get_session():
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
    monkeypatch.setitem(app.dependency_overrides, get_session, override_get_session)
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def json_events(output):
    events = []
    for line in output.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def test_request_id_validation_and_context_cleanup(client, capfd):
    generated = client.get("/health")
    assert re.fullmatch(r"[0-9a-f]{32}", generated.headers["X-Request-ID"])
    supplied = client.get("/health?token=hidden", headers={"X-Request-ID": "lab-trace-101"})
    assert supplied.headers["X-Request-ID"] == "lab-trace-101"
    invalid = client.get("/health", headers={"X-Request-ID": "unsafe!value"})
    assert re.fullmatch(r"[0-9a-f]{32}", invalid.headers["X-Request-ID"])
    assert invalid.headers["X-Request-ID"] != "unsafe!value"
    events = json_events(capfd.readouterr().out)
    completed = [event for event in events if event.get("event") == "request_completed"]
    assert [event["request_id"] for event in completed] == [
        generated.headers["X-Request-ID"], "lab-trace-101", invalid.headers["X-Request-ID"]
    ]
    assert all(event["path"] == "/health" for event in completed)
    assert all(event["level"] == "info" and "timestamp" in event and "duration_ms" in event
               for event in completed)
    assert "unsafe!value" not in json.dumps(events) and "hidden" not in json.dumps(events)


def test_concurrent_requests_keep_distinct_ids(client, capfd):
    request_ids = ["concurrent-one", "concurrent-two"]
    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(lambda value: client.get("/health", headers={"X-Request-ID": value}),
                                      request_ids))
    assert [response.headers["X-Request-ID"] for response in responses] == request_ids
    completed = [event for event in json_events(capfd.readouterr().out)
                 if event.get("event") == "request_completed"]
    assert sorted(event["request_id"] for event in completed) == sorted(request_ids)


def test_correlated_offline_transition_and_domain_errors(client, capfd):
    payload = {"device_id": "RTR-401", "name": "Branch Router", "device_type": "router",
               "ip_address": "192.168.10.41", "status": "online"}
    assert client.post("/devices", json=payload, headers={"X-Request-ID": "registration-401"}).status_code == 201
    assert client.post("/devices", json=payload).status_code == 409
    assert client.get("/devices/unknown-404", headers={"X-Request-ID": "lab-trace-301"}).status_code == 404
    response = client.patch("/devices/RTR-401/status", json={"status": "offline"},
                            headers={"X-Request-ID": "lab-trace-401"})
    assert response.status_code == 200 and response.headers["X-Request-ID"] == "lab-trace-401"
    assert client.patch("/devices/RTR-401/status", json={"status": "offline"}).status_code == 200
    assert len(client.get("/alerts").json()) == 1
    events = json_events(capfd.readouterr().out)
    registration = [event for event in events if event.get("request_id") == "registration-401"]
    assert {"device_registration_requested", "device_registered", "request_completed"} <= {
        event["event"] for event in registration
    }
    trace = [event for event in events if event.get("request_id") == "lab-trace-401"]
    assert {"device_status_changed", "offline_alert_created", "request_completed"} == {
        event["event"] for event in trace
    }
    assert all(event["level"] == "info" and "timestamp" in event for event in trace)
    assert len([event for event in events if event.get("event") == "offline_alert_created"]) == 1
    errors = [event for event in events if event.get("event") == "device_error"]
    assert len(errors) == 2 and all(event["level"] == "warning" for event in errors)
    assert any(event.get("request_id") == "lab-trace-301" and event["device_id"] == "unknown-404"
               for event in errors)
    assert any(event.get("request_id") == "lab-trace-301" and event.get("status_code") == 404
               for event in events if event.get("event") == "request_completed")


def test_rendered_json_redacts_fake_token(client, capfd):
    structlog.get_logger("netpulse").info("redaction_demo", token="DEMO-DO-NOT-USE",
                                        Authorization="fake-secret", device_id="RTR-TEST")
    output = capfd.readouterr().out
    event = next(event for event in json_events(output) if event.get("event") == "redaction_demo")
    assert event["token"] == "***" and event["Authorization"] == "***"
    assert event["device_id"] == "RTR-TEST" and "DEMO-DO-NOT-USE" not in output


def test_unexpected_error_is_safe_and_traced(client, capfd, monkeypatch):
    def fail(self, device_id):
        raise RuntimeError("DEMO-SECRET-DO-NOT-LOG")

    monkeypatch.setattr(DeviceService, "get", fail)
    response = client.get("/devices/RTR-401", headers={"X-Request-ID": "lab-error-401"})
    assert response.status_code == 500 and response.headers["X-Request-ID"] == "lab-error-401"
    output = capfd.readouterr().out
    events = json_events(output)
    failures = [event for event in events if event.get("event") == "request_failed"]
    assert len(failures) == 1 and failures[0]["level"] == "error"
    assert failures[0]["request_id"] == "lab-error-401" and failures[0]["stack_trace"]
    assert "DEMO-SECRET-DO-NOT-LOG" not in output
    assert len([event for event in events if event.get("event") == "request_completed"
                and event.get("status_code") == 500]) == 1