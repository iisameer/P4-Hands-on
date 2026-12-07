# NetPulse: Hands-on 8

An independent Django implementation of the NetPulse scenario. It does not import the earlier FastAPI/React source or database. Django uses its own SQLite database, ORM, Admin and server-rendered templates.

## Setup and run

Use Python 3.11 or newer. From this folder on Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_devices
python manage.py runserver 127.0.0.1:8085
```

On Windows PowerShell, activate the environment with `.\.venv\Scripts\Activate.ps1` after creating it. The project is configured for local development; set a unique `DJANGO_SECRET_KEY` and review Django deployment settings before any production use.

- Overview: http://127.0.0.1:8085/
- Inventory: http://127.0.0.1:8085/devices/
- Django Admin: http://127.0.0.1:8085/admin/
- Swagger UI for HTML routes: http://127.0.0.1:8085/swagger/

Swagger documents the existing server-rendered GET pages and returns HTML, not a JSON REST API. It uses Swagger UI assets from a CDN, so the documentation page needs network access. The dashboard and Admin do not require those assets.

## Admin and seed data

Create your own Admin account **interactively** from the project root:

```bash
python manage.py createsuperuser
```

Enter the credentials directly in your terminal and keep the password private. No live Admin account or password is preconfigured. The dashboard's **Add device** link opens the authenticated Django Admin add form; unauthenticated users are redirected to login. Admin supports add, change, delete, ID/name/IP search, and type/status filters.

Run the seed command twice to verify it is repeatable:

```bash
python manage.py seed_devices
python manage.py seed_devices
```

On a fresh database the first run creates 15 devices and the second creates zero. The dashboard then shows **15 total, 11 online, 4 offline and 5 locations**. Existing IDs and unrelated learner records are never overwritten; totals vary when extra records exist.

The Admin screenshots named `09-admin-test-*` through `12-admin-test-*` were captured using a temporary in-memory test database and a test-only user with no usable password. They do not represent a preconfigured live account. Other screenshots show the independent seeded database.

## Django flow and verification

The MTV request flow is: browser -> URL -> view -> model/ORM -> SQLite -> template -> browser. The inventory GET form searches device name, ID, IP or location and combines type and status filters; it does not change records.

Example ORM queries in `python manage.py shell`:

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status='online')
Device.objects.filter(device_type='router')
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='Chennai')
```

The ORM translates these queries into SQL and returns model objects or counts. Validate the project with:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test
```

Screenshots and captured seed, ORM and test output are in `screenshots/`. Keep `db.sqlite3`, `.venv` and `.env` files local; they are ignored by Git.