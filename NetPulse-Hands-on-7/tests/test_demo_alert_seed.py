import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy import select

from app.db.models import AlertRow, DeviceRow
from app.repositories.analytics_repository import AnalyticsRepository
from scripts.seed_demo_alerts import DEMO_MESSAGES, backup_database, cleanup_demo_alerts, seed_demo_alerts


def test_seed_is_repeatable_and_cleanup_preserves_real_data(session_factory):
    with session_factory() as session:
        session.add_all([
            DeviceRow(device_id="RTR-106", name="Router", device_type="router", ip_address="10.0.0.1", status="online"),
            DeviceRow(device_id="SW-102", name="Switch", device_type="switch", ip_address="10.0.0.2", status="offline"),
            DeviceRow(device_id="SRV-1", name="Server", device_type="server", ip_address="10.0.0.3", status="online"),
            AlertRow(device_id="RTR-106", message="Real alert", timestamp=datetime.now(timezone.utc)),
        ])
        session.commit()
        inserted, skipped, alerts = seed_demo_alerts(session)
        assert (inserted, skipped) == (4, 0)
        first_ids = [alert.id for alert in alerts]
        session.commit()
        inserted, skipped, alerts = seed_demo_alerts(session)
        assert (inserted, skipped) == (0, 4) and [alert.id for alert in alerts] == first_ids
        assert len(session.scalars(select(AlertRow)).all()) == 5
        analytics = AnalyticsRepository(session).get_device_analytics()
        assert [(device.device_id, device.alert_count) for device in analytics.repeated_alert_devices] == [("RTR-106", 3)]
        assert {alert.device_id for alert in analytics.latest_alerts} == {"RTR-106", "SW-102", "SRV-1"}
        assert cleanup_demo_alerts(session) == 4
        session.commit()
        assert [alert.message for alert in session.scalars(select(AlertRow)).all()] == ["Real alert"]
        assert len(session.scalars(select(DeviceRow)).all()) == 3
        assert len(DEMO_MESSAGES) == 4


def test_seed_requires_a_device(session_factory):
    with session_factory() as session:
        with pytest.raises(ValueError, match="at least one device"):
            seed_demo_alerts(session)


def test_backup_contains_existing_records(session_factory, tmp_path):
    with session_factory() as session:
        session.add(DeviceRow(device_id="KEEP", name="Keep", device_type="router",
                              ip_address="10.0.0.1", status="online"))
        session.commit()
    path = Path(session_factory.kw["bind"].url.database)
    backup = backup_database(path, tmp_path / "backups")
    with sqlite3.connect(backup) as database:
        assert database.execute("SELECT device_id FROM devices").fetchall() == [("KEEP",)]
        assert database.execute("PRAGMA integrity_check").fetchone()[0] == "ok"