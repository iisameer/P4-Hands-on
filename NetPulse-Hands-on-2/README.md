# NetPulse: Hands-on 2

This continues Hands-on 1 in a separate folder. It adds a repository protocol, device summaries, centralized business errors, and a simulated asynchronous probe. It does not contact devices or use a database.

## Setup and run

Python 3.11 or later is required. From this folder, create and select the virtual environment in VS Code:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

Open http://127.0.0.1:8001/docs for Swagger UI and http://127.0.0.1:8001/openapi.json for its generated contract. Port 8001 keeps this project separate from Hands-on 1 on port 8000. Run `python -m pytest -q` for the tests and `python -m examples.async_probe_demo` for the async demonstration.

**In-memory reset:** Devices and alerts are stored only in the application process. Restarting the server clears both lists; reloads also restart the process. This is a learning exercise, not production or multi-worker storage.

## Swagger walkthrough and expected output

1. Execute `POST /devices` for each example below. Each returns **201**.

```json
{"device_id":"RTR-101","name":"Branch Router","device_type":"router","ip_address":"192.168.10.1","status":"online"}
```

```json
{"device_id":"SW-102","name":"Floor Switch","device_type":"switch","ip_address":"192.168.10.2","status":"online"}
```

2. Execute `GET /devices/summary`. With both devices online, expect:

```json
{"total_devices":2,"online_count":2,"offline_count":0,"device_types":["router","switch"]}
```

3. Execute `PATCH /devices/{device_id}/status` twice with `RTR-101` and `{"status":"offline"}`. The summary now has one online and one offline device. `GET /alerts` contains exactly one alert:

```json
[{"device_id":"RTR-101","message":"Device RTR-101 went offline.","timestamp":"2026-01-01T12:00:00Z"}]
```

The timestamp above is illustrative; the actual value is the current UTC time.

4. Execute `GET /devices/{device_id}/probe` for `RTR-101`. The simulated response is:

```json
{"device_id":"RTR-101","reachable":true,"simulated":true}
```

The probe does not change the stored offline status or create alerts. A duplicate ID returns **409**, an unknown ID **404**, and invalid input **422**. `GET /health` returns `{"status":"ok"}`.

## Architecture and async output

Routes use one shared in-memory repository and service. The service uses the `DeviceRepository` protocol, computes summary counts and detects offline transitions; events save alerts through that protocol. FastAPI exception handlers translate domain errors to HTTP responses. The probe waits for 0.2 seconds using `asyncio.sleep`; it is a simulation, not a network request.

The demo prints three results for each method. Sequential waiting takes about 0.6 seconds and concurrent waiting about 0.2 seconds; actual timings vary. Screenshots and captured command output are in `screenshots/`.