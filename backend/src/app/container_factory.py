from app.core.config import Settings
from app.di import AppContainer
from app.infrastructure.db.bootstrap import attach_database
from app.infrastructure.observability.metrics import Metrics
from app.infrastructure.rate_limit import RequestRateLimiter
from app.modules.auth.bootstrap import attach_auth
from app.modules.rooms.bootstrap import attach_rooms


def create_container(settings: Settings) -> AppContainer:
    container = AppContainer()
    metrics = Metrics()
    container.share(Settings, settings)
    container.share(Metrics, metrics)
    container.share(RequestRateLimiter, RequestRateLimiter())
    attach_database(container, settings, metrics)
    attach_auth(container, settings)
    attach_rooms(container, settings)
    return container
