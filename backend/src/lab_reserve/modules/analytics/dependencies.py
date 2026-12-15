from lab_reserve.core.database import SessionDep
from lab_reserve.modules.analytics.service import AnalyticsService


def get_analytics_service(session: SessionDep) -> AnalyticsService:
    return AnalyticsService(session)
