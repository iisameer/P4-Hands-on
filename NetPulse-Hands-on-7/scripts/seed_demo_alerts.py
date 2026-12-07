import argparse
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal, engine
from app.db.models import AlertRow, DeviceRow

DEMO_MESSAGES = (
    "[DEMO H7] Simulated link interruption",
    "[DEMO H7] Simulated link recovery check",
    "[DEMO H7] Simulated latency warning",
    "[DEMO H7] Simulated heartbeat warning",
)


def backup_database(database_path: Path, backup_dir: Path) -> Path:
    if not database_path.is_file():
        raise FileNotFoundError(f"Database not found: {database_path}")
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = backup_dir / f"netpulse-before-demo-{stamp}.db"
    with closing(sqlite3.connect(f"{database_path.resolve().as_uri()}?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(backup)) as target:
            source.backup(target)
    return backup


def seed_demo_alerts(session: Session) -> tuple[int, int, list[AlertRow]]:
    devices = session.scalars(select(DeviceRow).order_by(DeviceRow.device_id)).all()
    if not devices:
        raise ValueError("Register at least one device before seeding demo alerts.")
    ordered = sorted(devices, key=lambda device: (
        0 if device.device_id == "RTR-106" else 1 if device.device_id == "SW-102" else 2,
        device.device_id,
    ))
    primary = ordered[0].device_id
    second = ordered[1].device_id if len(ordered) > 1 else primary
    third = ordered[2].device_id if len(ordered) > 2 else primary
    targets = (primary, primary, second, third)
    inserted = 0
    alerts = []
    now = datetime.now(timezone.utc)
    for index, (device_id, message) in enumerate(zip(targets, DEMO_MESSAGES)):
        alert = session.scalar(select(AlertRow).where(AlertRow.message == message))
        if alert is None:
            alert = AlertRow(device_id=device_id, message=message, timestamp=now - timedelta(minutes=index))
            session.add(alert)
            session.flush()
            inserted += 1
        alerts.append(alert)
    return inserted, len(DEMO_MESSAGES) - inserted, alerts


def cleanup_demo_alerts(session: Session) -> int:
    result = session.execute(delete(AlertRow).where(AlertRow.message.in_(DEMO_MESSAGES)))
    return result.rowcount


def main():
    parser = argparse.ArgumentParser(description="Back up SQLite and manage Hands-on 7 demo alerts.")
    parser.add_argument("--cleanup", action="store_true", help="Remove only the marked demo alerts")
    args = parser.parse_args()
    database_path = Path(engine.url.database or "")
    backup = backup_database(database_path, Path("backups"))
    print(f"Backup: {backup}")
    with SessionLocal.begin() as session:
        if args.cleanup:
            print(f"Removed demo alerts: {cleanup_demo_alerts(session)}")
        else:
            inserted, skipped, alerts = seed_demo_alerts(session)
            print(f"Inserted: {inserted}; skipped: {skipped}")
            for alert in alerts:
                print(f"Demo alert ID: {alert.id}; device: {alert.device_id}; message: {alert.message}")


if __name__ == "__main__":
    main()