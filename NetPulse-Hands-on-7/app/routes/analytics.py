from typing import Annotated

from fastapi import APIRouter, Depends

from app.db.dependencies import get_analytics_service
from app.models import DeviceAnalytics
from app.services.analytics_service import AnalyticsService

router = APIRouter(tags=["Analytics"])


@router.get("/analytics/devices", response_model=DeviceAnalytics)
def get_device_analytics(service: Annotated[AnalyticsService, Depends(get_analytics_service)]):
    return service.get_devices()