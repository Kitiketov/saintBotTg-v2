from app.core.config import Settings
from app.di import AppContainer
from app.infrastructure.db.bootstrap import attach_database
from app.infrastructure.observability.metrics import Metrics
from app.modules.auth.bootstrap import attach_auth


def create_container(settings: Settings) -> AppContainer:
    container = AppContainer()
    metrics = Metrics()
    container.share(Settings, settings)
    container.share(Metrics, metrics)
    attach_database(container, settings, metrics)
    attach_auth(container, settings)
    return container
