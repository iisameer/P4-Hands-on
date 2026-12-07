# NetPulse: Hands-on 5

This continues Hands-on 4 in a separate folder. Its SQLite database is a snapshot of the previous project, so changes here do not affect earlier projects. A React dashboard fetches the real device inventory from FastAPI; no sample data is hardcoded in the frontend.

## Backend

Use Python 3.11 or newer. From this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/seed_devices.py
python scripts/seed_devices.py
python -m pytest -q
python -m uvicorn app.main:app --reload --port 8004
```

Swagger UI: http://127.0.0.1:8004/docs. The port is different from the handout because the earlier projects use ports 8000 to 8003. The first seed run inserts the 15 demo devices; subsequent runs skip them. It checks IDs, names and IP addresses and never overwrites existing records. An existing collision is skipped. Seeded IDs are stable strings, and existing IDs are unchanged.

This project's snapshot contained three devices before seeding, so the populated dashboard shows **18 total, 12 online and 6 offline**. Other databases may have different totals. SQLite persists across restarts. The local `netpulse.db` and `.env` files are ignored by Git and should not be submitted.

## API queries

`GET /devices` returns all matching devices as a JSON list sorted by ID. Optional parameters can be combined:

- `status=online` or `status=offline`
- `device_type=router`, `switch` or `server`
- `search=Cisco` searches names, IDs and IP addresses case-insensitively
- `limit=5&offset=5` returns at most five records from position five

With neither limit nor offset, all matches are returned. Offset without a limit uses `DEFAULT_PAGE_SIZE` (10). Limits must be 1 to 100 and offset must be nonnegative; invalid values return HTTP 422. Existing request-ID logging, alerts, summary and probe remain available.

## Dashboard

In a second terminal, from this folder:

```bash
cd frontend
npm install
npm run build
npm run dev -- --host 127.0.0.1 --port 5173
```

Open http://127.0.0.1:5173/. Vite proxies `/devices` to the backend on port 8004. Keep both servers running. The cards and table update from the API on load or refresh; loading, empty and error states are shown when appropriate. Search and filter controls are deliberately not included in this lab.

The React and TypeScript frontend was added because the Hands-on 4 project did not contain a frontend. Screenshots and actual seed, pytest and build output are in `screenshots/`.