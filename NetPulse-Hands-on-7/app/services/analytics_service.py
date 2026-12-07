from app.models import DeviceAnalytics
from app.repositories.analytics_repository import AnalyticsRepository


class AnalyticsService:
    def __init__(self, repository: AnalyticsRepository):
        self.repository = repository

    def get_devices(self) -> DeviceAnalytics:
        return self.repository.get_device_analytics()