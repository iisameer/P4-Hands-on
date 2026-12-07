# NetPulse: Hands-on 7

This continues Hands-on 6 in a separate folder. Its SQLite database is a snapshot of the previous project, so changes here do not affect earlier projects. The React dashboard reads device and alert analytics from FastAPI.

## Run

Use Python 3.11 or newer. From this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --reload --port 8006
```

Swagger UI: http://127.0.0.1:8006/docs. In a second terminal:

```bash
cd frontend
npm install
npm run build
npm run dev -- --host 127.0.0.1 --port 5175
```

Dashboard: http://127.0.0.1:5175/. Vite proxies `/devices` and `/analytics` to port 8006. The ports differ from the handout because earlier projects use ports 8000 to 8005 and 5173 to 5174. Keep both servers running.

## Analytics output

`GET /analytics/devices` is read-only. It returns device totals, online/offline counts by type, total alerts, alert counts for every device, repeated-alert devices and up to ten latest alerts (the most recent per device). Devices with no alerts have an alert count of zero. The schema does not enforce a foreign key: total alerts include orphan records, and a latest orphan alert has a null name. The repeated-alert list includes only alerts joined to an existing device.

The current copied database contains **20 devices, 14 online, 6 offline, 6 alerts and one repeated-alert device** (`RTR-106`, two alerts). Two alerts existed before this lab; four are marked demo alerts. Counts depend on the database contents.

- `COUNT` and `GROUP BY` calculate totals by device type/status and alert counts per device.
- A `LEFT OUTER JOIN` keeps devices with zero alerts; an `INNER JOIN` associates existing devices with their alerts.
- `HAVING COUNT(...) > 1` identifies repeated-alert devices. A window subquery selects the latest alert per device, using alert ID to break timestamp ties.
- SQLite `EXPLAIN QUERY PLAN` showed an alerts scan, a primary-key lookup on devices, and temporary B-trees for grouping/sorting. No index was added for this small dataset; benchmark representative data before adding one. The captured plan is in `screenshots/query-plan-output.txt`.

The existing Add Device form, search, filters, full-inventory summary and request tracing remain available. No pagination or status-editing UI was added.

## Demo alerts and backups

The seed script backs up the current database before every write, then inserts only four clearly marked `[DEMO H7]` alerts referencing existing devices. It does not change devices or existing alerts. Repeating the command skips the same four alerts:

```bash
python scripts/seed_demo_alerts.py
python scripts/seed_demo_alerts.py
```

The first pre-seed backup for this copy is `backups/netpulse-before-demo-20261207T052657989922Z.db`. Both the database and backups are ignored by Git and must not be submitted. To remove only this script's exact marked demo messages, run:

```bash
python scripts/seed_demo_alerts.py --cleanup
```

Cleanup also makes a backup before writing. It leaves all device rows and other alerts untouched. The seed requires at least one existing device.

The `screenshots/` folder contains the Swagger response, dashboard, repeat-seed proof, test and build outputs, and database verification. `NetPulse_HandsOn07_Source.zip` contains source files only; local databases, backups, dependencies, build output and secrets are excluded.