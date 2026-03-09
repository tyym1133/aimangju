from manju.api.dashboard import router as dashboard_router
from manju.api.hotspots import router as hotspots_router
from manju.api.projects import router as projects_router
from manju.api.review import router as review_router
from manju.api.publish import router as publish_router
from manju.api.settings import router as settings_router

__all__ = ["dashboard_router", "hotspots_router", "projects_router", "review_router", "publish_router", "settings_router"]
