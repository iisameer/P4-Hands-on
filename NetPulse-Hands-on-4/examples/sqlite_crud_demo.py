from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow


def main():
    with TemporaryDirectory() as directory:
        engine = create_engine(f"sqlite:///{Path(directory) / 'crud-demo.db'}")
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            device = DeviceRow(device_id="DEMO-1", name="Demo Router", device_type="router",
                               ip_address="192.168.10.5", status="online")
            session.add(device)
            session.commit()
            print(f"Create: added {device.device_id}")
            device = session.scalar(select(DeviceRow).where(DeviceRow.device_id == "DEMO-1"))
            print(f"Read: {device.device_id} is {device.status}")
            device.status = "offline"
            session.commit()
            print(f"Update: {device.device_id} is {device.status}")
            session.delete(device)
            session.commit()
            print(f"Delete: DEMO-1 removed: {session.get(DeviceRow, 'DEMO-1') is None}")
        engine.dispose()


if __name__ == "__main__":
    main()