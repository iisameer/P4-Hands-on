# NetPulse: Hands-on 4

This continues Hands-on 3 in a separate folder. The SQLite database is a snapshot of the earlier project; changes in this folder do not affect that project. Devices and alerts persist across restarts. Do not submit `netpulse.db` or place real credentials in screenshots.

## Run

Use Python 3.11 or newer. From this folder, create and select the virtual environment in VS Code:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8003 --no-access-log
```

Open http://127.0.0.1:8003/docs for Swagger UI and http://127.0.0.1:8003/openapi.json for the API contract. Port 8003 allows the earlier projects to continue running. Run `python -m pytest -q` for isolated tests and `python -m examples.redaction_demo` to see a fake token masked.

## Trace a device

Create a fresh device with `POST /devices` in Swagger. The provided database snapshot contains earlier devices, so use an unused ID such as:

```json
{"device_id":"RTR-401","name":"Branch Router","device_type":"router","ip_address":"192.168.10.41","status":"online"}
```

Send the offline update with a custom request ID (Swagger may not provide an arbitrary header field):

```bash
curl -i -X PATCH 'http://127.0.0.1:8003/devices/RTR-401/status' \
  -H 'Content-Type: application/json' -H 'X-Request-ID: lab-trace-401' \
  -d '{"status":"offline"}'
```

Expect HTTP 200 and `X-Request-ID: lab-trace-401`. Search the console for that ID: `device_status_changed`, `offline_alert_created`, and `request_completed` share it. The completion record includes the route template, method, status code and duration in milliseconds. `GET /alerts` contains one new alert for the router; repeating the offline update creates no second alert. The summary and simulated probe still work. Duplicate IDs return 409, missing IDs return 404, and invalid input returns 422.

## Log safety and runtime

Each application event is one JSON object with `event`, `level`, `timestamp`, and, for HTTP requests, `request_id`. A request ID identifies one HTTP request; `device_id` identifies a device across requests. INFO records ordinary operations, WARNING records handled 404/409 domain errors, and ERROR records unexpected failures with a sanitized stack trace. Business events describe work staged in the transaction; successful completion confirms the request committed.

Request bodies, query strings, credentials and raw exception messages are not included in application events. A last-resort processor masks exact top-level field names `password`, `token`, `api_key`, `authorization` and `secret` case-insensitively. It does not recursively inspect nested data or redact arbitrary strings: never log whole bodies, personal data or secrets. The ASGI server may emit its own error output, so secrets must not be put into exception messages either.

The existing function-scoped SQLAlchemy session commits before the response, rolls back on error, and persists the status change and alert together. Uvicorn is the ASGI server and FastAPI is the ASGI application; ASGI supports async operations, unlike synchronous WSGI. The simulated probe runs its synchronous SQLite lookup in a thread pool before awaiting the simulation.

Screenshots and captured output are in `screenshots/`.