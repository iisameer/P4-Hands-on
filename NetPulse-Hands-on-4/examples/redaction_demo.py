import structlog

from app.logging_config import configure_logging


def main():
    configure_logging()
    structlog.get_logger("netpulse").info("redaction_demo", token="DEMO-DO-NOT-USE",
                                         device_id="RTR-TEST")


if __name__ == "__main__":
    main()