from app.core.config import Settings
from app.di import AppContainer
from app.infrastructure.db.bootstrap import attach_database
from app.infrastructure.observability.metrics import Metrics
from app.infrastructure.rate_limit import BotSessionRateLimiter, RequestRateLimiter
from app.infrastructure.telegram_links import TelegramIdentity
from app.modules.auth.bootstrap import attach_auth
from app.modules.media.bootstrap import attach_media
from app.modules.notifications.bootstrap import attach_notifications
from app.modules.rooms.bootstrap import attach_rooms
from app.modules.wishlists.bootstrap import attach_wishlists


def create_container(settings: Settings) -> AppContainer:
    container = AppContainer()
    metrics = Metrics()
    container.share(Settings, settings)
    container.share(Metrics, metrics)
    container.share(RequestRateLimiter, RequestRateLimiter())
    container.share(BotSessionRateLimiter, BotSessionRateLimiter(capacity=16384))
    container.share(TelegramIdentity, TelegramIdentity(settings))
    attach_database(container, settings, metrics)
    attach_auth(container, settings)
    attach_rooms(container, settings)
    attach_media(container, settings, metrics)
    attach_notifications(container, settings)
    attach_wishlists(container)
    return container
