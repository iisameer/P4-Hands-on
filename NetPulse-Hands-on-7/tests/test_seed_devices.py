from sqlalchemy import select

from app.db.models import DeviceRow
from scripts.seed_devices import DEMO_DEVICES, seed_devices


def test_seed_is_idempotent_and_preserves_existing_devices(session_factory):
    with session_factory() as session:
        session.add(DeviceRow(device_id="original", name="Original", device_type="server",
                              ip_address="10.0.0.1", status="online"))
        session.commit()
        assert seed_devices(session) == (15, 0)
        session.commit()
        assert seed_devices(session) == (0, 15)
        session.commit()
        rows = session.scalars(select(DeviceRow)).all()
        assert len(rows) == 16
        assert session.get(DeviceRow, "original").name == "Original"
        assert {(row.name, row.device_type, row.ip_address, row.status) for row in rows
                if row.device_id != "original"} == set(DEMO_DEVICES)


def test_seed_does_not_overwrite_existing_name_or_ip(session_factory):
    with session_factory() as session:
        session.add(DeviceRow(device_id="existing", name="Unrelated Device", device_type="server",
                              ip_address="192.168.60.11", status="offline"))
        session.commit()
        assert seed_devices(session) == (14, 1)
        session.commit()
        existing = session.get(DeviceRow, "existing")
        assert (existing.name, existing.device_type, existing.status) == ("Unrelated Device", "server", "offline")