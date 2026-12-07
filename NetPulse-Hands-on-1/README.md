# NetPulse: Hands-on 1

A small, single-process FastAPI device-monitoring exercise. It does not ping devices or use a database. Devices and alerts are stored in memory and disappear when the server restarts.

## Setup and run

From this directory, create and select the virtual environment in VS Code, then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for Swagger UI or http://127.0.0.1:8000/openapi.json for the generated API contract. FastAPI generates OpenAPI from the routes, response codes, and Pydantic models. Run tests with `python -m pytest -q`.

## Swagger walkthrough and expected output

1. In `POST /devices`, select **Try it out**, execute the example below, and expect **201**.

```json
{
  "device_id": "RTR-101",
  "name": "Branch Router",
  "device_type": "router",
  "ip_address": "192.168.10.1",
  "status": "online"
}
```

2. In `PATCH /devices/{device_id}/status`, enter `RTR-101` and execute `{"status": "offline"}` twice. Each response is **200** and reports `offline`.
3. Execute `GET /alerts`. Expect exactly one alert, with a UTC timestamp:

```json
[
  {
    "device_id": "RTR-101",
    "message": "Device RTR-101 went offline.",
    "timestamp": "2026-01-01T12:00:00Z"
  }
]
```

The timestamp is illustrative; the actual value is the current UTC time. Initial offline registration and repeated offline updates do not create alerts. A later online-to-offline transition creates another alert. Re-registering the same ID returns **409**, an unknown ID returns **404**, and invalid input returns **422**. `GET /health` returns `{"status":"ok"}`. Restart for a clean walkthrough.

## Architecture

- **Routes** define HTTP endpoints, validation and response models, and translate service errors to HTTP responses.
- **Service** enforces uniqueness, finds devices, and detects online-to-offline transitions without HTTP or storage details.
- **Repository** owns the in-memory device dictionary and alert list, returning copies to callers.
- **Events** create timestamped offline alerts and save them through the repository.

These modules run together as one deployable modular monolith. A future database repository can implement the same methods and be supplied to the service without changing its business rules. The in-memory implementation is for this exercise, not production or multi-worker deployment.

Submission screenshots are in the `screenshots` folder.