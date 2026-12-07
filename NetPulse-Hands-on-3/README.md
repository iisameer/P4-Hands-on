# NetPulse: Hands-on 3

This continues Hands-on 2 in a separate folder. Devices and alerts are stored in SQLite through SQLAlchemy while the existing API, service rules, summary and simulated probe remain in place.

## Setup and run

Use Python 3.11 or newer. From this folder, create and select the virtual environment in VS Code:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8002
```

Open http://127.0.0.1:8002/docs for Swagger UI or http://127.0.0.1:8002/openapi.json for the API contract. Port 8002 allows the earlier projects to continue running on ports 8000 and 8001.

On startup the app creates `netpulse.db` in the current working directory. Run the server from this project directory to use the intended file. Devices and alerts persist across restarts. The database is ignored by Git and should not be submitted. This lab uses `create_all`, not migrations, and is not production-ready.

Run the isolated tests and the temporary-database CRUD demo:

```bash
python -m pytest -q
python -m examples.sqlite_crud_demo
python -m examples.async_probe_demo
```

The CRUD demo creates, reads, updates and deletes a sample device in a temporary database; it never touches the live database and does not add a public DELETE endpoint.

## Swagger walkthrough and expected output

Starting with an empty lab database, create both devices using `POST /devices`; each returns **201**:

```json
{"device_id":"RTR-101","name":"Branch Router","device_type":"router","ip_address":"192.168.10.1","status":"online"}
```

```json
{"device_id":"SW-102","name":"Floor Switch","device_type":"switch","ip_address":"192.168.10.2","status":"online"}
```

`GET /devices/summary` returns:

```json
{"total_devices":2,"online_count":2,"offline_count":0,"device_types":["router","switch"]}
```

PATCH `RTR-101` twice via `PATCH /devices/{device_id}/status` with `{"status":"offline"}`. `GET /alerts` contains exactly one alert:

```json
[{"device_id":"RTR-101","message":"Device RTR-101 went offline.","timestamp":"2026-01-01T12:00:00Z"}]
```

The timestamp is illustrative; the actual value is the current UTC time. `GET /devices/RTR-101/probe` returns `{"device_id":"RTR-101","reachable":true,"simulated":true}` without changing the saved status or alerts. Restart Uvicorn and use `GET /devices` and `GET /alerts` to verify both devices and the alert are still present. Repeated walkthroughs should use new IDs; duplicate IDs return **409**, missing IDs **404**, and invalid input **422**.

## Transactions and runtime

Each request gets a SQLAlchemy session. Its function-scoped dependency commits before the response is sent, rolls back on errors and always closes the session. A status change and its offline alert are staged in the same transaction. Tests use temporary SQLite files and never the live database.

Uvicorn is an ASGI server and FastAPI is the ASGI application. ASGI supports asynchronous endpoints such as the simulated probe, while the older WSGI interface is synchronous. The probe runs its synchronous database lookup in a thread pool before awaiting the simulation, so the lookup does not block the event loop.

Screenshots and command output are in `screenshots/`.