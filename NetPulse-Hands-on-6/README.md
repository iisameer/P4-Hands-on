# NetPulse: Hands-on 6

This continues Hands-on 5 in a separate folder. Its SQLite database is a snapshot of the previous project, so changes here do not affect earlier projects. The React dashboard registers devices and searches the real FastAPI inventory.

## Backend

Use Python 3.11 or newer. From this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --reload --port 8005
```

Swagger UI: http://127.0.0.1:8005/docs. The port differs from the handout because earlier projects use ports 8000 to 8004. SQLite data persists across restarts. The local `netpulse.db` and `.env` files are ignored by Git and should not be submitted.

`POST /devices` requires a nonblank `device_id`, nonblank `name`, `device_type` (`router`, `switch` or `server`) and a valid IPv4 `ip_address`. `status` is optional and defaults to `online`. A successful registration returns **201**, a duplicate ID returns **409**, and invalid fields return **422**. Existing request-ID logging, alerts, summary and probe remain available.

```json
{"device_id":"RTR-106","name":"Chennai-Edge-Router","device_type":"router","ip_address":"192.168.80.10"}
```

Use a new ID if `RTR-106` already exists. This project snapshot contains the prior 18 devices plus a Swagger verification device and the Chennai device, so the dashboard shows **20 total, 14 online and 6 offline**. Counts vary with existing data.

## Dashboard

In a second terminal, from this folder:

```bash
cd frontend
npm install
npm run build
npm run dev -- --host 127.0.0.1 --port 5174
```

Open http://127.0.0.1:5174/. Vite proxies `/devices` to the backend on port 8005. Keep both servers running.

Select **Add device**, enter the required fields and submit. The form validates required values and IPv4 format, shows duplicate or network errors, and refreshes the inventory and summary on success. Use a fresh ID for each registration.

Search and the status/type selectors send parameters to `GET /devices`. They can be combined; **Clear filters** restores the full list. Summary cards always use the full inventory, not the filtered rows. No pagination or status-editing controls are added in this lab.

Example backend queries:

```text
GET /devices?search=Chennai
GET /devices?status=offline
GET /devices?device_type=router
GET /devices?status=online&device_type=router
GET /devices?search=NoSuchDevice
```

The list remains sorted by ID and retains the Hands-on 5 limit/offset behavior. Screenshots and actual test/build output are in `screenshots/`.